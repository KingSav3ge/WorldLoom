"""Synthetic HTTP contract checks for the Claude adapter, not live inference or quality measurements."""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
import urllib.error
import urllib.request

from irgs_reference import canon
from claude_proposals import (ADAPTER_VERSION, API_VERSION, CHECKED_MODELS, ClaudeProposalTransport,
    ENDPOINT, MAX_RESPONSE_BYTES, _http_post)
from openai_proposals import HTTPReply
from solo_actions import accept_proposal, prepare_request
from solo_provider import AttemptLedger, CapabilityBroker, SpecialistRegistry, WorldScope
from test_scene_actions import fixture
from test_solo_provider import AtomicTestHost, route

MODEL = 'claude-haiku-5-5'
SECRET = 'SYNTHETIC-SERVER-SECRET'


def direct_route(**changes):
    selected = route(developer='Anthropic', gateway='direct', host='api.anthropic.com', model=MODEL,
                     model_version=MODEL, adapter_version=ADAPTER_VERSION, max_output_tokens=2048)
    if 'model' in changes and 'model_version' not in changes:
        changes['model_version'] = changes['model']
    return replace(selected, **changes)


def response(proposal, **changes):
    data = {'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': MODEL,
        'stop_reason': 'end_turn',
        'usage': {'input_tokens': 50, 'output_tokens': 30, 'cache_read_input_tokens': 8},
        'content': [{'type': 'thinking', 'thinking': '', 'signature': 'synthetic'},
                    {'type': 'text', 'text': canon(proposal)}]}
    data.update(changes)
    return HTTPReply(200, canon(data).encode(), 'req_synthetic')


class ClaudeProposalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.world = fixture()
        self.host = AtomicTestHost(self.temp.name, self.world)
        self.request = prepare_request(self.world, request_id='http-1', actor_id='pc',
            intention='I take the passage.', branch_id='branch-1', restore_id='restore-1',
            allowed_routes=('offline',), classification='synthetic-approved',
            policy_ref='synthetic-transfer-approved-v1', config_version='config-v1',
            deadline=time.time()+20, max_output_tokens=2048)
        self.proposal = {'intention': self.request.intention, 'action_id': 'enter-passage',
                         'source_refs': [self.request.source_refs[0]]}
        self.ledger = AttemptLedger(Path(self.temp.name) / 'http.sqlite', budget_units=100, max_inflight=2)
        self.broker = CapabilityBroker(SpecialistRegistry([direct_route()]), self.ledger, enabled=True,
            scope_reader=lambda request: WorldScope(self.world.s['campaign_id'], 'branch-1', 'restore-1',
                                                    self.world.checksum()))

    def dispatch(self, reply=None, *, exception=None, key=SECRET, request=None):
        post = Mock(return_value=reply or response(self.proposal), side_effect=exception)
        transport = ClaudeProposalTransport(enabled=True, http_post=post, credential_reader=lambda: key)
        return self.broker.dispatch(request or self.request, 'offline', transport), post

    def test_success_sends_one_bounded_request_and_only_acceptance_changes_the_world(self):
        before = self.world.save()
        result, post = self.dispatch()
        self.assertEqual(result.status, 'proposal_ready')
        self.assertEqual(self.world.save(), before)
        self.assertEqual(post.call_count, 1)
        sent = post.call_args.args[0]
        self.assertEqual(sent.full_url, ENDPOINT)
        self.assertEqual(sent.get_method(), 'POST')
        self.assertEqual(sent.get_header('X-api-key'), SECRET)
        self.assertEqual(sent.get_header('Anthropic-version'), API_VERSION)
        self.assertIsNone(sent.get_header('Authorization'))
        payload = json.loads(sent.data)
        self.assertEqual(set(payload), {'model', 'max_tokens', 'system', 'messages', 'output_config'})
        self.assertEqual(payload['model'], MODEL)
        self.assertEqual(payload['max_tokens'], 2048)
        self.assertEqual(payload['output_config']['effort'], 'low')
        self.assertEqual(len(payload['messages']), 1)
        self.assertEqual(json.loads(payload['messages'][0]['content']), self.request.model_input())
        self.assertNotIn(SECRET, sent.data.decode())
        schema = payload['output_config']['format']['schema']
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(schema['properties']['intention']['enum'], [self.request.intention])
        public = accept_proposal(self.world, self.ledger, request_id=self.request.request_id,
            proposal_digest=result.proposal.proposal_digest, actor_id='pc', intention=self.request.intention,
            branch_id='branch-1', restore_id='restore-1', explicitly_accepted=True,
            persist=self.host.persist, clock=time.time)
        self.assertEqual(public['outcome']['summary'], 'Completed enter-passage.')
        row = self.ledger.lookup(self.request.request_id)
        self.assertEqual(row['provider_request_id'], 'req_synthetic')
        self.assertEqual(row['provider_response_id'], 'msg_synthetic')
        self.assertEqual(json.loads(row['usage']),
                         {'input_tokens': 50, 'output_tokens': 30, 'cached_input_tokens': 8})
        self.assertEqual(json.loads(row['route_config'])['adapter_version'], ADAPTER_VERSION)
        self.assertNotIn(SECRET, canon(row))

    def test_every_reviewed_model_is_accepted_by_name(self):
        for index, model in enumerate(CHECKED_MODELS):
            with self.subTest(model=model):
                post = Mock(return_value=response(self.proposal, model=model))
                reply = ClaudeProposalTransport(enabled=True, http_post=post, credential_reader=lambda: SECRET)(
                    self.request.model_input(), direct_route(model=model), timeout=2, max_output_tokens=2048)
                self.assertIsNone(reply.error)
                self.assertEqual(json.loads(post.call_args.args[0].data)['model'], model)

    def test_default_disabled_reads_no_key_and_sends_nothing(self):
        key, post = Mock(), Mock()
        reply = ClaudeProposalTransport(http_post=post, credential_reader=key)(
            self.request.model_input(), direct_route(), timeout=2, max_output_tokens=2048)
        self.assertEqual(reply.error, 'provider_disabled')
        key.assert_not_called()
        post.assert_not_called()

    def test_missing_or_header_injecting_key_sends_nothing(self):
        for index, key in enumerate((None, '', 'fake\r\nX-Other: injected')):
            with self.subTest(key=key):
                result, post = self.dispatch(key=key, request=replace(self.request, request_id='key-'+str(index)))
                self.assertEqual(result.code, 'credential_unavailable')
                post.assert_not_called()

    def test_unreviewed_route_or_too_small_output_room_never_reads_key(self):
        changes = ({'model': 'claude-opus-4-8'}, {'model': 'gpt-5.4-mini-2026-03-17'},
                   {'host': 'unapproved.example'}, {'gateway': 'alternate-gateway'},
                   {'developer': 'OpenAI'}, {'model_version': 'unknown'}, {'adapter_version': 'unreviewed-2'})
        for change in changes:
            with self.subTest(change=change):
                key, post = Mock(), Mock()
                reply = ClaudeProposalTransport(enabled=True, http_post=post, credential_reader=key)(
                    self.request.model_input(), direct_route(**change), timeout=2, max_output_tokens=2048)
                self.assertEqual(reply.error, 'route_unqualified')
                key.assert_not_called()
                post.assert_not_called()
        key, post = Mock(), Mock()
        reply = ClaudeProposalTransport(enabled=True, http_post=post, credential_reader=key)(
            self.request.model_input(), direct_route(), timeout=2, max_output_tokens=512)
        self.assertEqual(reply.error, 'limit_exceeded')
        key.assert_not_called()

    def test_http_failures_never_retry_or_change_the_world(self):
        statuses = {400: 'provider_error', 401: 'provider_denied', 403: 'provider_denied',
            404: 'provider_error', 429: 'rate_limited', 500: 'provider_unavailable',
            529: 'provider_unavailable', 504: 'transport_timeout', 307: 'provider_error'}
        before = self.world.save()
        for status, code in statuses.items():
            with self.subTest(status=status):
                request = replace(self.request, request_id='http-' + str(status))
                result, post = self.dispatch(HTTPReply(status, b'SECRET ERROR BODY'), request=request)
                self.assertEqual(result.code, code)
                self.assertEqual(post.call_count, 1)
                self.assertEqual(self.world.save(), before)
                row = self.ledger.lookup(request.request_id)
                self.assertEqual(row['reserved'], 10)
                self.assertNotIn('SECRET ERROR BODY', canon(row))

    def test_network_failure_is_recorded_and_not_redispatched(self):
        for index, error in enumerate((TimeoutError('private'), urllib.error.URLError(TimeoutError('private')),
                                       OSError('private'))):
            with self.subTest(error=type(error).__name__):
                request = replace(self.request, request_id='failure-' + str(index))
                result, post = self.dispatch(exception=error, request=request)
                self.assertEqual(result.code, 'transport_error' if index == 2 else 'transport_timeout')
                self.assertEqual(self.broker.dispatch(request, 'offline', lambda *a, **k: self.fail()), result)
                self.assertEqual(post.call_count, 1)

    def test_refusal_cut_off_or_tool_reply_never_becomes_a_proposal(self):
        cases = [('provider_refusal', response(self.proposal, stop_reason='refusal', content=[])),
                 ('incomplete_output', response(self.proposal, stop_reason='max_tokens')),
                 ('provider_error', response(self.proposal, stop_reason='tool_use')),
                 ('malformed_output', response(self.proposal, content=[{'type': 'tool_use', 'name': 'x'}])),
                 ('malformed_output', response(self.proposal, content=[])),
                 ('malformed_output', HTTPReply(200, b'not-json')),
                 ('malformed_output', HTTPReply(200, b'{"model":"x","model":"y"}')),
                 ('output_limit', HTTPReply(200, b'x' * (MAX_RESPONSE_BYTES + 1)))]
        for index, (code, reply) in enumerate(cases):
            with self.subTest(index=index, code=code):
                result, post = self.dispatch(reply, request=replace(self.request, request_id='bad-'+str(index)))
                self.assertEqual(result.code, code)
                self.assertIsNone(result.proposal)
                self.assertEqual(post.call_count, 1)

    def test_changed_actual_model_is_recorded_and_rejected(self):
        result, _ = self.dispatch(response(self.proposal, model='claude-other-1'))
        self.assertEqual(result.code, 'route_mismatch')
        row = self.ledger.lookup(self.request.request_id)
        self.assertEqual(json.loads(row['reported_identity'])['model'], 'claude-other-1')
        self.assertEqual(json.loads(row['requested_identity'])['model'], MODEL)

    def test_unlisted_action_from_the_model_is_rejected_by_the_engine(self):
        result, _ = self.dispatch(response(dict(self.proposal, action_id='win-the-game')))
        self.assertIsNone(result.proposal)
        self.assertNotEqual(result.status, 'proposal_ready')

    def test_usage_is_checked_and_absent_usage_stays_unknown(self):
        result, _ = self.dispatch(response(self.proposal, usage=None))
        self.assertEqual(result.status, 'proposal_ready')
        self.assertEqual(json.loads(self.ledger.lookup('http-1')['usage']), {})
        for index, (usage, code) in enumerate((({'input_tokens': -1}, 'malformed_output'),
                ({'output_tokens': True}, 'malformed_output'), ({'output_tokens': 9000}, 'output_limit'))):
            with self.subTest(usage=usage):
                result, _ = self.dispatch(response(self.proposal, usage=usage),
                    request=replace(self.request, request_id='usage-' + str(index)))
                self.assertEqual(result.code, code)

    def test_real_http_function_reads_bounded_success_and_no_error_body(self):
        request = urllib.request.Request(ENDPOINT, data=b'{}', method='POST')
        response_mock = Mock(status=200, headers={'request-id': 'req_test'})
        response_mock.read.return_value = b'{}'
        context = Mock()
        context.__enter__ = Mock(return_value=response_mock)
        context.__exit__ = Mock(return_value=False)
        opener = Mock()
        opener.open.return_value = context
        with patch('claude_proposals.urllib.request.build_opener', return_value=opener):
            self.assertEqual(_http_post(request, timeout=2), HTTPReply(200, b'{}', 'req_test'))
        response_mock.read.assert_called_once_with(MAX_RESPONSE_BYTES+1)
        error_stream = Mock(wraps=io.BytesIO(b'SECRET ERROR BODY'))
        opener.open.side_effect = urllib.error.HTTPError(ENDPOINT, 401, 'denied', {}, error_stream)
        with patch('claude_proposals.urllib.request.build_opener', return_value=opener):
            self.assertEqual(_http_post(request, timeout=2).status, 401)
        error_stream.read.assert_not_called()
        error_stream.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
