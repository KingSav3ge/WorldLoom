"""Claude as the interpreter for free text (reader profile claude-reader-1, PROVISIONAL).

The player's words are an attempt. This module asks Claude to turn them into a
`fulcrum-interpretation-1` reading (docs/engine/FREE_TEXT_ENGINE_DESIGN.md) and then
checks every field of the reply itself. It never reviews, resolves or records
anything: `freetext.review` and `freetext.resolve` do that, exactly as they do for
the rule-based parser's reading. If the reader is switched off, out of budget, slow,
refused or wrong in shape, `read` says so and the caller uses `freetext.parse`.

What the model is told is only what the character can perceive: who is present, what
the household could use as a weapon, and the verbs the engine knows. Numbers and the
instruction text are in data/claude_reader.json. One request per reading, no retries.
"""
from dataclasses import dataclass, field
import json
import os
from functools import lru_cache
from pathlib import Path
import re
import socket
import urllib.error
import urllib.request

import contests
import freetext
from claude_proposals import API_VERSION, CREDENTIAL, ENDPOINT, _http_post
from openai_proposals import HTTPReply

DATA = Path(__file__).resolve().parents[1] / 'data' / 'claude_reader.json'
_PROJECT = re.compile(r'[a-z][a-z0-9_ :-]{0,59}')


@lru_cache(maxsize=1)
def data():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    assert d['schema_version'] == 1 and d['default_model'] in d['models']
    assert d['max_output_tokens'] >= 1024 and 0 < d['timeout_seconds'] <= 300
    return d


@dataclass(frozen=True)
class Reading:
    """interpretation is None when the rule-based parser must read the words instead."""
    interpretation: dict | None
    source: str                    # 'claude' or 'rules'
    reason: str                    # 'read', or why Claude's reading was not used
    model: str | None = None
    usage: dict = field(default_factory=dict)
    request_id: str | None = None
    dropped: tuple = ()            # what the engine removed from the reply, for diagnostics

    def public(self):
        return {'source': self.source, 'reason': self.reason, 'model': self.model}


class ReaderBudget:
    """A hard ceiling on requests, kept in one small file. Every send is counted before it
    leaves, so a failed or timed-out request (which may still be billed) is never free."""
    def __init__(self, path, budget_requests):
        assert type(budget_requests) is int and budget_requests >= 0
        self.path, self.budget = Path(path), budget_requests

    def used(self):
        try:
            value = json.loads(self.path.read_text(encoding='utf-8'))['requests']
            return value if type(value) is int and value >= 0 else self.budget
        except FileNotFoundError:
            return 0
        except (OSError, ValueError, KeyError, TypeError):
            return self.budget  # an unreadable count is treated as spent, never as zero

    def reserve(self):
        used = self.used()
        if used >= self.budget:
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix('.tmp')
        temp.write_text(json.dumps({'requests': used + 1, 'budget': self.budget}), encoding='utf-8')
        os.replace(temp, self.path)
        return True


# ---------------------------------------------------------------- what the model is shown

def _verbs(w):
    verbs = {v: {'needs_target': spec['needs_target']} for v, spec in freetext.data()['verbs'].items() if v != 'note'}
    if freetext.everyday_on(w):
        import everyday
        for v in everyday.verbs():
            verbs.setdefault(v, {'needs_target': False})
    return verbs


def model_input(w, actor, text):
    """Only what the character can perceive, plus the engine's word lists."""
    d = data()
    here = freetext.present(w, actor)[:d['max_people_listed']]
    out = {'text': text, 'character': w['people'][actor]['name'],
           'people_here': [{'id': q, 'name': w['people'][q]['name']} for q in here],
           'instruments': [i for i in contests.data()['weapons'] if i not in ('note', 'none')],
           'verbs': _verbs(w)}
    if freetext.everyday_on(w):
        import everyday
        import materials
        out['gather_what'] = list(everyday.data()['gather']['kinds'])
        out['forage_areas'] = list(everyday.data()['gather']['forage_areas'])
        out['trade_materials'] = sorted(m for m in materials.data()['materials'] if m != 'money')
    return out


def _schema(verbs):
    text = {'type': 'string'}
    action = {'verb': {'type': 'string', 'enum': sorted(verbs)}, 'target': text, 'instrument': text,
              'intent': {'type': 'string', 'enum': data()['intents'] + ['none']}, 'sneak': {'type': 'boolean'},
              'confidence': {'type': 'integer'}, 'what': text, 'area': text, 'project': text,
              'quantity': {'type': 'integer'}, 'all': {'type': 'boolean'}, 'hours': {'type': 'integer'},
              'until': text}
    def obj(props):
        return {'type': 'object', 'properties': props, 'required': list(props), 'additionalProperties': False}
    return obj({'speech': {'type': 'array', 'items': obj({'words': text, 'to': text})},
                'actions': {'type': 'array', 'items': obj(action)},
                'hopes': {'type': 'array', 'items': text},
                'unrecognised': {'type': 'array', 'items': text}})


def payload(w, actor, text, model):
    d = data()
    shown = model_input(w, actor, text)
    return {'model': model, 'max_tokens': d['max_output_tokens'], 'system': '\n'.join(d['instructions']),
            'messages': [{'role': 'user', 'content': json.dumps(shown, ensure_ascii=False, sort_keys=True)}],
            'output_config': {'effort': d['effort'],
                              'format': {'type': 'json_schema', 'schema': _schema(shown['verbs'])}}}


# ---------------------------------------------------------------- checking the reply

def _squash(value):
    return re.sub(r'\s+', ' ', value).strip().lower()


def _quoted(value, text):
    """The model may only repeat the player's own words, never add any."""
    value = value.strip().strip('"“”').strip() if isinstance(value, str) else ''
    return value if value and len(value) <= len(text) and _squash(value) in _squash(text) else None


def clean(w, actor, text, reply):
    """A safe fulcrum-interpretation-1 reading from the model's reply, and what was dropped.
    Raises ValueError when the reply is not the agreed shape at all."""
    d = data()
    if not isinstance(reply, dict) or set(reply) != {'speech', 'actions', 'hopes', 'unrecognised'} or not all(
            isinstance(reply[k], list) for k in reply):
        raise ValueError('shape')
    here = set(freetext.present(w, actor))
    verbs = _verbs(w)
    weapons = {i for i in contests.data()['weapons'] if i not in ('note', 'none')}
    daily = freetext.everyday_on(w)
    if daily:
        import everyday
        import materials
        E = everyday.data()
    dropped, speech, actions = [], [], []
    for s in reply['speech']:
        words = _quoted(s.get('words'), text) if isinstance(s, dict) else None
        if words is None:
            dropped.append('speech not in the text')
            continue
        to = s.get('to')
        speech.append({'words': words, 'to': to if to in here else None})
    for a in reply['actions'][:d['max_actions']]:
        if not isinstance(a, dict) or a.get('verb') not in verbs:
            dropped.append('unknown verb')
            continue
        verb = a['verb']
        confidence = a.get('confidence')
        confidence = min(100, max(0, confidence)) if type(confidence) is int else 0
        target = a.get('target') if a.get('target') in here else None
        if a.get('target') and target is None:
            dropped.append('target not present')
        out = {'verb': verb, 'target': target,
               'instrument': a.get('instrument') if a.get('instrument') in weapons else None,
               'intent': a.get('intent') if a.get('intent') in d['intents'] else 'hurt',
               'sneak': a.get('sneak') is True, 'confidence': confidence}
        if daily and verb in everyday.verbs():
            if verb == 'gather':
                out['what'] = a.get('what') if a.get('what') in E['gather']['kinds'] else None
                if out['what'] == 'forage' and a.get('area') in E['gather']['forage_areas']:
                    out['area'] = a['area']
            elif verb == 'build':
                project = a.get('project').strip().lower() if isinstance(a.get('project'), str) else ''
                out['project'] = project if _PROJECT.fullmatch(project) else None
            elif verb in ('buy', 'sell'):
                what = a.get('what')
                out['what'] = what if what in materials.data()['materials'] and what != 'money' else None
                if type(a.get('quantity')) is int and 0 < a['quantity'] <= 10**9:
                    out['quantity'] = a['quantity']
                if verb == 'sell' and a.get('all') is True:
                    out['all'] = True
                if out['what'] is None or ('quantity' not in out and 'all' not in out):
                    out['confidence'] = min(out['confidence'], 40)  # as the rule-based parser does
            if type(a.get('hours')) is int and 0 < a['hours'] <= E['hours']['most_hours']:
                out['hours'] = a['hours']
            elif a.get('until') == 'done':
                out['until'] = 'done'
            elif isinstance(a.get('until'), str) and a['until'].isdigit() and int(a['until']) <= 23:
                out['until'] = int(a['until'])
        actions.append(out)
    if len(reply['actions']) > d['max_actions']:
        dropped.append('too many actions')
    hopes = [h for h in (_quoted(h, text) for h in reply['hopes']) if h]
    interp = {'schema': freetext.data()['interpretation_schema'], 'actor': actor, 'text': text,
              'speech': speech, 'actions': actions, 'hopes': hopes}
    if daily:
        interp['unrecognised'] = [u for u in (_quoted(u, text) for u in reply['unrecognised']) if u]
    return interp, tuple(dropped)


# ---------------------------------------------------------------- one request

def _rules(reason, **more):
    return Reading(None, 'rules', reason, **more)


def _key(credential_reader=None):
    """The key as the request would carry it, or None when there is no usable one."""
    key = (credential_reader or (lambda: os.environ.get(CREDENTIAL)))()
    ok = isinstance(key, str) and key.strip() and len(key) <= 4096 and '\r' not in key and '\n' not in key
    return key if ok else None


def credential_present(credential_reader=None):
    """Whether a usable key is present. The key itself is never returned, stored or shown."""
    try:
        return _key(credential_reader) is not None
    except Exception:
        return False


def read(w, actor, text, *, budget, model=None, http_post=None, credential_reader=None, enabled=True):
    """Ask Claude once for a reading of `text`. Never raises and never changes the world."""
    d = data()
    model = model or d['default_model']
    usage, request_id = {}, None
    try:
        if enabled is not True:
            return _rules('reader_off')
        if model not in d['models']:
            return _rules('model_not_reviewed')
        if not isinstance(text, str) or not text.strip() or len(text) > d['max_text_chars']:
            return _rules('text_out_of_bounds')
        if actor not in w['people'] or not w['people'][actor]['alive'] or not freetext.enabled(w):
            return _rules('not_playable')
        key = _key(credential_reader)
        if key is None:
            return _rules('credential_unavailable')
        body = json.dumps(payload(w, actor, text, model), ensure_ascii=False).encode()
        if not isinstance(budget, ReaderBudget) or not budget.reserve():
            return _rules('budget_spent', model=model)
        request = urllib.request.Request(ENDPOINT, data=body, method='POST',
            headers={'x-api-key': key.strip(), 'anthropic-version': API_VERSION,
                     'Content-Type': 'application/json', 'Accept': 'application/json'})
        response = (http_post or _http_post)(request, timeout=d['timeout_seconds'])
        if not isinstance(response, HTTPReply):
            return _rules('malformed_output', model=model)
        request_id = response.request_id
        if response.status != 200:
            code = ('provider_denied' if response.status in (401, 403) else
                    'rate_limited' if response.status == 429 else
                    'provider_unavailable' if response.status >= 500 else 'provider_error')
            return _rules(code, model=model, request_id=request_id)
        if not isinstance(response.body, bytes) or len(response.body) > d['max_response_bytes']:
            return _rules('output_limit', model=model, request_id=request_id)
        reply = json.loads(response.body)
        raw = reply.get('usage') if isinstance(reply.get('usage'), dict) else {}
        usage = {k: raw[k] for k in ('input_tokens', 'output_tokens') if type(raw.get(k)) is int and raw[k] >= 0}
        more = {'model': model, 'usage': usage, 'request_id': request_id}
        if reply.get('model') != model:
            return _rules('route_mismatch', **more)
        stop = reply.get('stop_reason')
        if stop != 'end_turn':
            return _rules('provider_refusal' if stop == 'refusal' else
                          'incomplete_output' if stop == 'max_tokens' else 'provider_error', **more)
        texts = [b['text'] for b in reply.get('content', []) if isinstance(b, dict) and b.get('type') == 'text'
                 and isinstance(b.get('text'), str)]
        if len(texts) != 1:
            return _rules('malformed_output', **more)
        interp, dropped = clean(w, actor, text, json.loads(texts[0]))
        if not interp['actions'] and not interp['speech'] and not interp.get('unrecognised'):
            return _rules('empty_reading', dropped=dropped, **more)
        return Reading(interp, 'claude', 'read', dropped=dropped, **more)
    except (TimeoutError, socket.timeout):
        return _rules('transport_timeout', model=model, usage=usage, request_id=request_id)
    except urllib.error.URLError as error:
        return _rules('transport_timeout' if isinstance(error.reason, TimeoutError) else 'transport_error',
                      model=model, usage=usage, request_id=request_id)
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        return _rules('malformed_output', model=model, usage=usage, request_id=request_id)
    except Exception:
        return _rules('transport_error', model=model, usage=usage, request_id=request_id)
