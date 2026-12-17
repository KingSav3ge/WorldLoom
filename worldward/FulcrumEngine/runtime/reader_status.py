"""Reader status (`fulcrum-reader-status-1`): is the AI on, why, how much is left, who read the last line.

Batch 5 task S, 17 December 2026. A view for the apps, for any kind of game. It decides nothing, changes
nothing, sends nothing and never looks inside a key: it only reports whether one is present.

A game is always fully playable with the AI off. The player's words are then read by the engine's own
rule-based reader (freetext.parse) and every listed action works exactly as before; the AI never decided an
outcome, so nothing in the world depends on it. tests/test_ai_off.py holds the engine to that.

The engine knows no account. An app that counts an account's monthly turns hands the count in as `turns`,
and the engine reports it and words the notices. When the player is told (data/reader_status.json,
'notices') is the designer's choice of 17 December 2026; the sentences are a draft for him to edit.
"""
from functools import lru_cache
import json
from pathlib import Path

import claude_reader

SCHEMA = 'fulcrum-reader-status-1'
DATA = Path(__file__).resolve().parents[1] / 'data' / 'reader_status.json'


@lru_cache(maxsize=1)
def data():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    n = d['notices']
    assert d['schema'] == 'fulcrum-reader-status-data-1' and type(n['tell_when_out']) is bool
    assert all(type(t) is int and t > 0 for t in n['warn_at_turns_left'])
    assert {'ready', 'reader_off', 'turns_spent', 'model_not_reviewed', 'credential_unavailable',
            'budget_spent'} <= set(d['ai_reasons']) and {'read', 'other'} <= set(d['line_reasons'])
    return d


def _turns(turns):
    if turns is None:
        return None
    if not isinstance(turns, dict) or type(turns.get('left')) is not int or turns['left'] < 0:
        raise ValueError('turns must be None or {"left": a whole number of 0 or more, ...}')
    allowance, renews = turns.get('allowance'), turns.get('renews')
    if allowance is not None and (type(allowance) is not int or allowance < 0):
        raise ValueError('turns["allowance"] must be a whole number of 0 or more, or None')
    if renews is not None and not (isinstance(renews, str) and renews.strip() and len(renews) <= 60):
        raise ValueError('turns["renews"] must be a short text for the player, or None')
    return {'left': turns['left'], 'allowance': allowance, 'renews': renews.strip() if renews else None}


def _last(last):
    if last is None:
        return None
    if isinstance(last, claude_reader.Reading):
        last = last.public()
    if not isinstance(last, dict) or last.get('source') not in ('claude', 'rules') or not isinstance(last.get('reason'), str):
        raise ValueError('last must be None, a Reading, or its public form')
    texts = data()['line_reasons']
    model = last.get('model')
    return {'reader': last['source'], 'reason': last['reason'],
            'reason_text': texts.get(last['reason'], texts['other']),
            'model': model if isinstance(model, str) and last['source'] == 'claude' else None}


def _notice(turns, reason, limited):
    n = data()['notices']
    if turns is None:
        return {'key': 'device-out', 'level': 'out', 'text': n['device_out']} if reason == 'budget_spent' and limited else None
    renews = turns['renews']
    if turns['left'] == 0:
        if not n['tell_when_out']:
            return None
        return {'key': 'out', 'level': 'out',
                'text': n['out_renews'].format(renews=renews) if renews else n['out']}
    at = min((t for t in n['warn_at_turns_left'] if turns['left'] <= t), default=None)
    if at is None:
        return None
    text = n['low_renews'] if renews else n['low']
    return {'key': f'low-{at}', 'level': 'low', 'text': text.format(left=turns['left'], renews=renews)}


def status(*, enabled=True, budget=None, model=None, credential_reader=None, turns=None, last=None,
           app_reader=False):
    """The reader status before the player's next line.

    enabled            False when the app has no AI reader set up, or the player switched it off.
    budget             the device's claude_reader.ReaderBudget, or None when there is none.
    model              the model the reader would use (default: the reader's own default).
    credential_reader  as for claude_reader.read; only whether a key is present is used.
    turns              None, or what the app counted for the account: {'left': n, 'allowance': n or None,
                       'renews': a short text such as '1 January' or None}.
    last               None, or the Reading (or its public form) of the last line read.
    app_reader         True when the app sends the player's words to its own AI service and not through
                       the engine's reader (the web app today). Then only `enabled` and `turns` decide,
                       and `model` is reported as the app gave it (or None).

    The reasons are checked in the order claude_reader.read checks them, so `ai: 'on'` means the next line
    will be sent to the AI reader, and `ai: 'off'` means the engine's own reader will read it. Pass
    `enabled=(status['ai'] == 'on')` to read_words so that spent turns are never sent."""
    d = data()
    turns = _turns(turns)
    if app_reader is not True:
        model = model or claude_reader.data()['default_model']
    requests = None
    if app_reader is not True and isinstance(budget, claude_reader.ReaderBudget):
        used = min(budget.used(), budget.budget)
        requests = {'limit': budget.budget, 'used': used, 'left': budget.budget - used}
    if enabled is not True:
        reason = 'reader_off'
    elif turns is not None and turns['left'] == 0:
        reason = 'turns_spent'
    elif app_reader is True:
        reason = 'ready'
    elif model not in claude_reader.data()['models']:
        reason = 'model_not_reviewed'
    elif not claude_reader.credential_present(credential_reader):
        reason = 'credential_unavailable'
    elif requests is None or requests['left'] == 0:
        reason = 'budget_spent'
    else:
        reason = 'ready'
    on = reason == 'ready'
    return {'schema': SCHEMA, 'ai': 'on' if on else 'off', 'reason': reason,
            'reason_text': d['ai_reasons'][reason], 'next_reader': 'claude' if on else 'rules',
            'model': model if isinstance(model, str) else None, 'requests': requests, 'turns': turns,
            'last_line': _last(last), 'playable': True, 'play_text': d['play_text']['on' if on else 'off'],
            'notice': _notice(turns, reason, requests is not None)}
