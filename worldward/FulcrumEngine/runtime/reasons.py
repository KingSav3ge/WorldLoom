"""Why did that happen? The engine's recorded reason for each result a player sees, in one shape.

Schema `fulcrum-reasons-1`, documented in docs/engine/APP_CONTRACT.md ("Reasons") and
docs/engine/RISE_WORLD_API.md ("Why did that happen?").

These are views only. They read the game, change nothing and decide nothing: every reason was
recorded by the engine when it decided the result, from the same values it decided on. They show
only what the player's character could know: their own choices, the campaign's rules they live
under, what they could see, and what another character told them. Another character's private
stores and unspoken reasons are never recorded here, so they cannot leak: where a character kept
their reasons to themselves, the reason says so.

Three sources give the same entry shape:

- `settlement_reasons(state, actor)`: the first Rise (Steward Elin, Oren, the clearing): every
  receipt and every conversation.
- `refusal(error)`: an attempt the first Rise refused (nothing is saved for those).
- `world_reasons(game)`: Rise on the living duchy (`rise_world`): every command and every attempt
  within it.

An entry always says plainly whether a reason was recorded (`recorded`). A result from a save made
before reasons were kept has `recorded: False` and a note, never an invented reason.

What a player is told about chance is the user's rule of 14 December 2026, words only
(data/reasons.json, `chance.shown`). The
exact odds and draw stay in the engine's own records whatever is shown.
"""
import copy
import json
from functools import lru_cache
from pathlib import Path

import clock

SCHEMA = 'fulcrum-reasons-1'
DATA = Path(__file__).resolve().parents[1] / 'data' / 'reasons.json'
DECIDED = ('you', 'rule', 'character')
SHOWN = ('words', 'quarters', 'numbers', 'none')


@lru_cache(maxsize=1)
def data():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    assert d['id'] == SCHEMA and d['chance']['shown'] in d['chance']['shown_options']
    assert tuple(d['chance']['shown_options']) == SHOWN
    for group in ('settlement', 'conversation'):
        for code, entry in d[group].items():
            if code == 'note':
                continue
            assert entry['decided'] in DECIDED and entry['lines'], code
    return d


def chance_shown():
    """Which form of the chance line players get: words, quarters, numbers or none (the user's rule)."""
    return data()['chance']['shown']


# ---------------------------------------------------------------- the one entry shape

def _entry(result_id, kind, text, *, at_seconds=None, at_clock=None, recorded=False, decided=None, by=None,
           by_name=None, because=(), chance=None, rule=None, note=None):
    return {'result_id': result_id, 'kind': kind, 'result_text': text, 'at_seconds': at_seconds, 'clock': at_clock,
            'recorded': recorded,
            'decided_by': {'kind': decided, 'id': by, 'name': by_name} if recorded else None,
            'because': list(because), 'chance': chance if recorded else None, 'rule': rule,
            'note': note if recorded else (note or data()['none_recorded'])}


def _lines(entry, facts):
    out = []
    for line in entry['lines']:
        if isinstance(line, dict):
            if 'when' in line and not facts.get(line['when']):
                continue
            if 'unless' in line and facts.get(line['unless']):
                continue
            line = line['text']
        out.append(line.format(**facts))
    return out


def _chance(involved, **found):
    return {'involved': involved, 'shown': chance_shown(), 'text': None, 'band': None, 'chance_percent': None,
            'draw': None, 'mark': None, **found}


def _no_chance():
    if chance_shown() == 'none':  # the user's option 4: the player is not told whether luck was involved
        return _chance(None)
    return _chance(False, text=data()['chance']['no_chance'])


def chance_line(odds, draw, worked, shown=None):
    """What a player is told about one uncertain result. `odds` is the chance the attempt behind the
    draw had of working and `draw` the engine's draw (both hundredths of a percent); `worked` is
    whether it did. The line speaks of what happened, so its chance is `odds` when the attempt
    worked and the rest when it did not. Only the form the user chose leaves this function.

    words:    how likely what happened was, as a word (the risk bands of data/freetext.json).
    quarters: its chance to the nearest quarter.
    numbers:  its chance in 100, the draw, and the mark the draw had to fall under.
    none:     nothing, not even that chance was involved.
    """
    import chance as C
    import freetext
    shown = shown or chance_shown()
    assert shown in SHOWN and type(odds) is int and 0 <= odds <= C.SCALE and type(draw) is int and 0 <= draw < C.SCALE
    words = data()['chance']
    of_this = odds if worked else C.SCALE - odds
    band = words['band_words'][freetext._band(min(of_this, C.SCALE - 1))]
    if shown == 'none':
        return {**_chance(None), 'shown': shown}
    out = {**_chance(True), 'shown': shown}
    if shown == 'words':
        out.update(band=band, text=words['words'].format(band=band))
    elif shown == 'quarters':
        n = (of_this * 4 + C.SCALE // 2) // C.SCALE
        out.update(band=band, text=words['quarters'][{0: 'nil', 4: 'sure'}.get(n, 'some')].format(n=n))
    else:
        percent, drawn, mark = of_this * 100 // C.SCALE, draw * 100 // C.SCALE, odds * 100 // C.SCALE
        out.update(band=band, chance_percent=percent, draw=drawn, mark=mark,
                   text=words['numbers'].format(percent=percent, draw=drawn, mark=mark))
    return out


def _view(campaign, results, limit):
    return {'schema': SCHEMA, 'campaign': campaign, 'chance_shown': chance_shown(),
            'results_total': len(results), 'results': results[-limit:] if limit else results}


# ---------------------------------------------------------------- the first Rise (settlement_runtime)

def _settlement_rule(s, code):
    """The named rule profiles this game runs under (the player chose them at setup)."""
    model = s.get('settlement_model') or {}
    needs = s.get('needs_rules') if isinstance(s.get('needs_rules'), dict) else None
    return {'campaign': model.get('id'), 'needs_profile': needs.get('id') if needs else None}


def _receipt_entry(s, key, record):
    stamp = clock.settlement_stamp(s, record['elapsed_seconds'])
    why = record.get('why')
    known = data()['settlement']
    if not isinstance(why, dict) or why.get('code') not in known or why['code'] == 'note':
        return _entry(key, 'receipt', record['text'], at_seconds=record['elapsed_seconds'], at_clock=stamp)
    entry = known[why['code']]
    by = why.get('by')
    return _entry(key, 'receipt', record['text'], at_seconds=record['elapsed_seconds'], at_clock=stamp,
                  recorded=True, decided=entry['decided'], by=by,
                  by_name=s['actors'][by]['name'] if by in s.get('actors', {}) else None,
                  because=_lines(entry, why.get('facts', {})), chance=_no_chance(), rule=_settlement_rule(s, why['code']))


def _conversation_entry(s, actor, key, result):
    began, _ = clock.conversation_time(s, result)
    other = result['recipient'] if result['actor'] == actor else result['actor']
    name = s['actors'][other]['name'] if other in s.get('actors', {}) else other
    entry = data()['conversation'].get(result['status'])
    stamp = clock.settlement_stamp(s, began) if type(began) is int else None
    if entry is None:
        return _entry('conversation:' + key, 'conversation', result['utterance'], at_seconds=began, at_clock=stamp)
    # Who decided: speaking and offering are the speaker's own act; an answer to an offer is the answerer's.
    by = None if entry['decided'] != 'character' else result['actor']
    decided = 'you' if by == actor else entry['decided']
    return _entry('conversation:' + key, 'conversation', result['utterance'], at_seconds=began, at_clock=stamp,
                  recorded=True, decided=decided, by=None if decided == 'you' else by,
                  by_name=None if decided == 'you' or by is None else s['actors'][by]['name'],
                  because=_lines(entry, {'other': name}), chance=_no_chance(), rule=_settlement_rule(s, None))


def settlement_reasons(s, actor, limit=None):
    """Every result `actor` has seen in a first-Rise game, oldest first, each with its recorded reason.

    Receipts carry the reason recorded when the engine decided them. Conversations the actor took
    part in are explained from their recorded status. A receipt from before reasons were kept has
    `recorded: False`.
    """
    records = s.get('settlement_receipts', {}).get(actor, {})
    found = [((r['recorded_at'], r['elapsed_seconds'], 0, k), _receipt_entry(s, k, r)) for k, r in records.items()]
    for key, result in (s.get('communication_results') or {}).items():
        if actor not in (result['actor'], result['recipient']):
            continue
        began, _ = clock.conversation_time(s, result)
        found.append(((result['at'], began if type(began) is int else 0, 1, key), _conversation_entry(s, actor, key, result)))
    found.sort(key=lambda pair: pair[0])
    return _view('rise-settlement', [entry for _, entry in found], limit)


def settlement_reason(s, actor, result_id):
    """The reason for one result (a receipt id, or 'conversation:<request id>'), or None if the actor has no such result."""
    for entry in settlement_reasons(s, actor)['results']:
        if entry['result_id'] == result_id:
            return entry
    return None


def refusal(error):
    """Why the first Rise refused an attempt, as far as the character could know.

    `error` is the exception `settlement_runtime.execute` raised (or the engine check behind it).
    The refusal message shown to the player is unchanged; this is the answer to "why?". A cause
    that is not on the published list (it may concern someone else's stores or plans) is not told.
    """
    known = data()['refusals']
    cause = error
    seen = set()
    while cause is not None and id(cause) not in seen:
        seen.add(id(cause))
        text = known.get(str(cause)) if isinstance(cause, AssertionError) and str(cause) != 'note' else None
        if text:
            return _entry(None, 'refusal', str(error), recorded=True, decided='rule', because=[text], chance=_no_chance())
        cause = cause.__cause__ or cause.__context__
    return _entry(None, 'refusal', str(error), note=known['untold'])


# ---------------------------------------------------------------- Rise on the living duchy (rise_world)

def _world_name(game, w, pid):
    if pid == game['player']['pid'] or pid == game['player'].get('visitor_pid'):
        return 'you'
    return w['people'].get(pid, {}).get('name') or 'someone'


def _fact_line(game, w, fact):
    words = data()['world']['facts']
    template = words.get(fact.get('fact'))
    if template is None:
        return None
    if isinstance(template, dict):
        template = template['true' if fact.get(template['flag']) else 'false']
    names = {k: _world_name(game, w, fact[k]) for k in ('who', 'by', 'at') if isinstance(fact.get(k), str)}
    values = {'who': 'someone', 'by': 'someone', 'at': 'someone', 'severity': fact.get('severity'),
              'where': fact.get('where'), **names}
    line = template.format(**values)
    return line[0].upper() + line[1:]


# Whether the attempt behind an uncertain fact's draw worked (the draw fell under its odds), by the fact recorded.
_WORKED = {'unnoticed': True, 'noticed': False, 'wounded': True, 'missed': False, 'knocked_down': True,
           'held': True, 'resisted': False, 'backed_down': True, 'agreed': True, 'believed': True,
           'refused': False, 'saw_through': False, 'squared_up': False}
_WORKED_FLAG = {'stepped_in': ('stopped', True), 'fled': ('escaped', True), 'chased': ('caught', False)}


def _fact_chance(fact):
    if type(fact.get('odds')) is not int or type(fact.get('draw')) is not int:
        return None
    name = fact.get('fact')
    if name in _WORKED:
        worked = _WORKED[name]
    elif name in _WORKED_FLAG:
        flag, means_worked = _WORKED_FLAG[name]
        worked = bool(fact.get(flag)) == means_worked
    else:
        return None
    return chance_line(fact['odds'], fact['draw'], worked)


def _attempt_entries(game, w, receipt, at_seconds, stamp):
    words = data()['world']
    out = []
    rec = receipt['result']
    for n, a in enumerate(rec.get('attempts', [])):
        because, chances = [], []
        status = words['status'].get(a['status'])
        if status:
            because.append(status)
        if a.get('reason'):
            because.append(a['reason'])
        for fact in a.get('facts', []):
            line = _fact_line(game, w, fact)
            drawn = _fact_chance(fact)
            if drawn and drawn['text']:
                line = (line + ' ' if line else '') + drawn['text']
            if line:
                because.append(line)
            if fact.get('stopped_because'):
                because.append(f'You stopped: {fact["stopped_because"]}.')
            if drawn:
                chances.append(drawn)
        target = a.get('target')
        text = 'You tried to ' + a['verb'].replace('_', ' ') + (f' {_world_name(game, w, target)}' if target else '')
        # One attempt can hold several draws (was I noticed, did the blow land): the entry carries the
        # last, which settled the attempt itself, and each fact's own line says how its draw went.
        chance = chances[-1] if chances else _no_chance()
        out.append(_entry(f'{receipt["request_id"]}:attempt:{n}', 'attempt', text, at_seconds=at_seconds, at_clock=stamp,
                          recorded=bool(because), decided='rule', because=because, chance=chance,
                          rule={'campaign': game.get('profile'), 'freetext': rec.get('rules', {}).get('freetext'),
                                'contests': rec.get('rules', {}).get('contests')}))
    return out


def _command_entry(game, receipt):
    words = data()['world']['command']
    verb, result = receipt['verb'], receipt.get('result') or {}
    stamp = receipt.get('clock')
    at_seconds = stamp.get('elapsed_seconds') if isinstance(stamp, dict) else None
    text = verb + (': ' + str(receipt['args'].get('text') or receipt['args'].get('to') or '') if receipt.get('args') else '')
    text = text.rstrip(': ')
    rule = {'campaign': game.get('profile')}
    if 'result' not in receipt:
        # Rolled back. The engine's own note of what went wrong is a programmer's message, not
        # something the character could know, so it is not repeated here.
        return _entry(receipt['request_id'], 'command', text, at_seconds=at_seconds, at_clock=stamp, recorded=True,
                      decided='rule', because=[words['rolled_back']], chance=_no_chance(), rule=rule)
    because = []
    if not receipt['committed']:
        because.append(words['not_committed'])
        if isinstance(result.get('reason'), str):
            because.append(result['reason'])
        if isinstance(result.get('question'), str):
            because.append(result['question'])
    elif verb == 'wait':
        because.append(words['wait'])
        if result.get('interrupted_by'):
            because.append(words['wait_interrupted'])
    elif verb == 'go':
        moved = result.get('moved', True)
        because.append(words['go'] if moved else words['go_refused'])
        if not moved and isinstance(result.get('reason'), str):
            because.append(result['reason'][0].upper() + result['reason'][1:] + '.')
    elif verb == 'routine':
        because.append(words['routine_on'] if result.get('routine') else words['routine_off'])
    elif verb == 'ask_help':
        asked = result.get('asked', True)
        because.append(words['ask_help'] if asked else words['ask_help_refused'])
        if isinstance(result.get('reason'), str):
            because.append(result['reason'][0].upper() + result['reason'][1:] + '.')
    elif verb == 'act':
        because.append('Your words were read as attempts; each attempt has its own reason below.'
                       if result.get('attempts') else 'Your words were heard. Saying something settles nothing by itself.')
    return _entry(receipt['request_id'], 'command', text, at_seconds=at_seconds, at_clock=stamp, recorded=bool(because),
                  decided='rule', because=because, chance=_no_chance(), rule=rule)


def world_reasons(game, limit=None):
    """Every command played in a living-duchy game, in order, each with its reason, followed by the
    attempts within it. Only what the player's own character did, saw or was told is used: the
    receipts the game already gave them."""
    w = game['rw']['places'][game['player']['at']]['world']
    results = []
    order = [entry['request_id'] for entry in game.get('log', [])]
    order += sorted(k for k in game.get('receipts', {}) if k not in set(order))  # refused commands are not in the log
    for request_id in order:
        receipt = game['receipts'].get(request_id)
        if receipt is None:
            continue
        entry = _command_entry(game, receipt)
        results.append(entry)
        if receipt['verb'] == 'act' and receipt.get('committed') and isinstance(receipt.get('result'), dict):
            results.extend(_attempt_entries(game, w, receipt, entry['at_seconds'], entry['clock']))
    return _view('rise-world', copy.deepcopy(results), limit)
