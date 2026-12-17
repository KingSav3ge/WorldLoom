"""Plain words for the first Rise (profile `rise-words-1`, data/wording.json).

Opt-in through the setup choice `wording_profile`; the profile is copied into the save as
`wording_rules`. A game started without it, and every receipt already stored, keeps its earlier
text: the words here are only used when a new result is written, or an attempt is refused, in a
game that chose them.

Words only. Nothing here decides an outcome, moves anything or takes any time: each function turns
a result the engine has already decided into a sentence. The wording is Claude's, kept in the data
file for the user's review.
"""
import copy
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'wording.json'
PROFILE = 'rise-words-1'
_cache = None


def data():
    global _cache
    if _cache is None:
        _cache = json.loads(DATA.read_text(encoding='utf-8'))
    return _cache


def profiles():
    return set(data()['profiles'])


def rules(profile=PROFILE):
    found = copy.deepcopy(data()['profiles'][profile])
    check_rules(found)
    return found


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def check_rules(rules):
    assert _text(rules['id']) and _text(rules['source_ref'])
    assert '{reason}' in rules['refusal']['with_reason'] and _text(rules['refusal']['without_reason'])
    spans = rules['spans']
    assert all(len(spans[unit]) == 2 and all(_text(w) for w in spans[unit]) for unit in ('hour', 'minute'))
    assert _text(spans['under_a_minute'])
    wait = rules['wait']
    assert _text(wait['full_hour']) and _text(wait['stopped_at_once']) and '{time}' in wait['clock']
    assert '{span}' in wait['stopped_early_one'] and '{span}' in wait['stopped_early_many']
    work = rules['work']
    assert set(work['status']) == {'active', 'paused', 'held', 'complete'}
    assert all('{name}' in line and '{kind}' in line for line in work['status'].values())
    assert all(_text(kind) for kind in work['kinds'].values())
    assert all('{people}' in line and '{places}' in line for line in rules['camp'].values())
    assert _text(rules['speech']['you']) and '{name}' in rules['speech']['other']
    assert all(_text(line) for line in rules['actions'].values())


def of(s):
    """The wording this game was started with, or None for a game without the choice."""
    found = s.get('wording_rules') if isinstance(s, dict) else None
    return found if isinstance(found, dict) else None


def validate(s):
    if of(s) is not None:
        check_rules(s['wording_rules'])


def span(rules, seconds):
    """A length of time in hours and minutes ("1 hour 35 minutes"). Whole minutes, rounded down;
    under a minute says so. Never a count of seconds."""
    words = rules['spans']
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    parts = [f'{n} {words[unit][0 if n == 1 else 1]}' for n, unit in ((hours, 'hour'), (minutes, 'minute')) if n]
    return ' '.join(parts) if parts else words['under_a_minute']


def waited(rules, seconds, asked, time=None):
    """The sentence for letting time pass: `seconds` went by of the `asked`; `time` is the clock's
    'HH:MM' afterwards in a game with a clock."""
    wait = rules['wait']
    if seconds == asked == 3600:
        text = wait['full_hour']
    elif seconds < 60:
        text = wait['stopped_at_once'] if seconds == 0 else wait['stopped_early_one'].format(span=span(rules, seconds))
    else:
        one = (seconds // 3600, seconds % 3600 // 60) in ((1, 0), (0, 1))
        text = wait['stopped_early_one' if one else 'stopped_early_many'].format(span=span(rules, seconds))
    text = text[0].upper() + text[1:]
    return text + ' ' + wait['clock'].format(time=time) if time else text


def work_line(rules, name, kind, status, worked, duration):
    kinds = rules['work']['kinds']
    return rules['work']['status'][status].format(name=name, kind=kinds.get(kind, kind),
                                                  left=span(rules, max(0, duration - worked)))


def camp_line(rules, people, places):
    short = max(0, people - places)
    return rules['camp']['some_unsheltered' if short else 'all_sheltered'].format(people=people, places=places, short=short)


def refusal(rules, reason):
    """The message for a refused attempt: the reason the character could know (a sentence from the
    reasons data set), or the plain line for a cause they could not know."""
    if reason:
        return rules['refusal']['with_reason'].format(reason=reason)
    return rules['refusal']['without_reason']


def speaker_line(rules, s, speaker, reader):
    if speaker == reader:
        return rules['speech']['you']
    name = s.get('actors', {}).get(speaker, {}).get('name') or speaker
    return rules['speech']['other'].format(name=name)


def actions(s, listed):
    """The listed actions (id, title, description) with this game's own descriptions where it has them."""
    found = of(s)
    if found is None:
        return list(listed)
    return [(key, title, found['actions'].get(key, description)) for key, title, description in listed]
