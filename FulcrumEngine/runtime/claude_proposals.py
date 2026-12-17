"""Disabled-by-default direct Claude Messages transport; never an action executor.

Contract reviewed 2026-12-16; sources and limits are recorded in
docs/engine/CLAUDE_ADAPTER_REVIEW.md. Same task, schema, broker, ledger and
validation as openai_proposals: Claude only proposes one listed action for the
player's own words. No SDK, implicit retries, fallback, tools, conversation
state or credentials in model input. Tests inject synthetic HTTP.
"""
import json
import math
import os
import socket
import urllib.error
import urllib.request

from irgs_reference import canon
from openai_proposals import HTTPReply, INSTRUCTIONS, _NoRedirect, _identifier
from solo_provider import (CapabilityUnavailable, Route, SCHEMA_VERSION, TASK,
                           TransportReply, nonempty, require)

ADAPTER_VERSION = 'claude-messages-local-1'
REVIEW_DATE = '2026-12-16'
# Reviewed model IDs; a route must name one of them exactly.
CHECKED_MODELS = ('claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5')
ENDPOINT = 'https://api.anthropic.com/v1/messages'
API_VERSION = '2026-10-21'
HOST = 'api.anthropic.com'
CREDENTIAL = 'ANTHROPIC_API_KEY'
MAX_RESPONSE_BYTES = 262144
# These models always think before answering and thinking counts as output, so
# the output ceiling must leave room for it; 'low' keeps a one-choice task brief.
EFFORT = 'low'
MIN_OUTPUT_TOKENS = 1024


def _http_post(request, *, timeout):
    """Exactly one fixed-host HTTPS POST; preserve platform TLS/proxy defaults."""
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            return HTTPReply(response.status, response.read(MAX_RESPONSE_BYTES + 1),
                             _identifier(response.headers.get('request-id')))
    except urllib.error.HTTPError as error:
        # Error bodies may echo credentials or submitted data. Never read/log them.
        try:
            return HTTPReply(error.code, b'', _identifier(error.headers.get('request-id')))
        finally:
            error.close()


def _usage(value):
    if value is None:
        return {}
    require(isinstance(value, dict), 'malformed_output')
    result = {}
    for key, target in (('input_tokens', 'input_tokens'), ('output_tokens', 'output_tokens'),
                        ('cache_read_input_tokens', 'cached_input_tokens'),
                        ('cache_creation_input_tokens', 'cache_creation_input_tokens')):
        if value.get(key) is not None:
            require(type(value[key]) is int and value[key] >= 0, 'malformed_output')
            result[target] = value[key]
    return result


def _payload(model_input, route, max_output_tokens):
    require(isinstance(model_input, dict) and set(model_input) ==
            {'actor_id', 'intention', 'context', 'allowed_actions', 'source_refs'}, 'invalid_request')
    require(nonempty(model_input['intention'], 4096), 'invalid_request')
    for key in ('allowed_actions', 'source_refs'):
        values = model_input[key]
        require(isinstance(values, list) and 1 <= len(values) <= 128 and
                all(nonempty(value) for value in values), 'invalid_request')
    # The Engine re-validates the reply (verbatim intention, listed action, known
    # references), so the schema only has to keep the reply in shape.
    schema = {'type': 'object', 'properties': {
        'intention': {'type': 'string', 'enum': [model_input['intention']]},
        'action_id': {'type': 'string', 'enum': model_input['allowed_actions']},
        'source_refs': {'type': 'array', 'items': {'type': 'string', 'enum': model_input['source_refs']},
                        'minItems': 1}},
        'required': ['intention', 'action_id', 'source_refs'], 'additionalProperties': False}
    return {'model': route.model, 'max_tokens': max_output_tokens, 'system': INSTRUCTIONS,
            'messages': [{'role': 'user', 'content': canon(model_input)}],
            'output_config': {'effort': EFFORT, 'format': {'type': 'json_schema', 'schema': schema}}}


class ClaudeProposalTransport:
    def __init__(self, *, enabled=False, http_post=None, credential_reader=None):
        self.enabled = enabled
        self.http_post = http_post or _http_post
        self.credential_reader = credential_reader or (lambda: os.environ.get(CREDENTIAL))

    def __call__(self, model_input, route: Route, *, timeout, max_output_tokens):
        identity, usage, request_id, response_id = {}, {}, None, None
        try:
            require(self.enabled is True, 'provider_disabled')
            require(route.enabled and route.lifecycle == 'qualified' and nonempty(route.approval_ref)
                    and nonempty(route.policy_ref) and nonempty(route.price_revision)
                    and SCHEMA_VERSION in route.tested_capabilities and TASK in route.workloads,
                    'route_unqualified')
            require(route.developer == 'Anthropic' and route.gateway == 'direct' and
                    route.host == HOST and route.model in CHECKED_MODELS and
                    route.model_version == route.model and route.adapter_version == ADAPTER_VERSION,
                    'route_unqualified')
            require(type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 300,
                    'limit_exceeded')
            require(type(max_output_tokens) is int and MIN_OUTPUT_TOKENS <= max_output_tokens <=
                    min(4096, route.max_output_tokens), 'limit_exceeded')
            payload = canon(_payload(model_input, route, max_output_tokens)).encode()
            # The ceiling also covers instructions/schema overhead, not just context.
            require(len(payload) <= min(65536, route.max_input_bytes), 'limit_exceeded')
            key = self.credential_reader()
            require(isinstance(key, str) and bool(key.strip()) and len(key) <= 4096 and
                    '\r' not in key and '\n' not in key, 'credential_unavailable')
            request = urllib.request.Request(ENDPOINT, data=payload, method='POST',
                headers={'x-api-key': key.strip(), 'anthropic-version': API_VERSION,
                         'Content-Type': 'application/json', 'Accept': 'application/json'})
            response = self.http_post(request, timeout=timeout)
            require(isinstance(response, HTTPReply), 'malformed_output')
            request_id = _identifier(response.request_id)
            if response.status != 200:
                code = ('provider_denied' if response.status in (401, 403) else
                        'rate_limited' if response.status == 429 else
                        'transport_timeout' if response.status in (408, 504) else
                        'provider_unavailable' if 500 <= response.status <= 599 else 'provider_error')
                raise CapabilityUnavailable(code)
            require(isinstance(response.body, bytes) and len(response.body) <= MAX_RESPONSE_BYTES,
                    'output_limit')
            def unique(pairs):
                result = {}
                for name, value in pairs:
                    require(name not in result, 'malformed_output')
                    result[name] = value
                return result
            data = json.loads(response.body, object_pairs_hook=unique)
            require(isinstance(data, dict), 'malformed_output')
            model = data.get('model')
            require(nonempty(model), 'malformed_output')
            # Only the model is provider-reported. The other fields identify this
            # fixed direct HTTPS endpoint, not an attested processing region.
            identity = {'developer': 'Anthropic', 'gateway': 'direct', 'host': HOST,
                        'model': model, 'model_version': model}
            response_id = _identifier(data.get('id'))
            require(response_id is not None, 'malformed_output')
            usage = _usage(data.get('usage'))
            # Read the stop reason before the content: a refusal or a cut-off reply
            # is never a proposal.
            stop = data.get('stop_reason')
            require(stop != 'refusal', 'provider_refusal')
            require(stop != 'max_tokens', 'incomplete_output')
            require(stop == 'end_turn' and data.get('type') == 'message' and
                    data.get('role') == 'assistant', 'provider_error')
            blocks = data.get('content')
            require(isinstance(blocks, list), 'malformed_output')
            texts = []
            for block in blocks:
                require(isinstance(block, dict), 'malformed_output')
                if block.get('type') in ('thinking', 'redacted_thinking'):
                    continue
                require(block.get('type') == 'text' and isinstance(block.get('text'), str),
                        'malformed_output')
                texts.append(block['text'])
            require(len(texts) == 1, 'malformed_output')
            return TransportReply(texts[0], canon(identity), canon(usage), request_id,
                                  provider_response_id=response_id)
        except CapabilityUnavailable as error:
            code = error.code
        except (TimeoutError, socket.timeout):
            code = 'transport_timeout'
        except urllib.error.URLError as error:
            code = 'transport_timeout' if isinstance(error.reason, TimeoutError) else 'transport_error'
        except (ValueError, TypeError, KeyError, UnicodeError):
            code = 'malformed_output'
        except Exception:
            code = 'transport_error'
        return TransportReply(reported_identity_json=canon(identity), usage_json=canon(usage),
                              provider_request_id=request_id, error=code,
                              provider_response_id=response_id)
