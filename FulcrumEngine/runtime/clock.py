"""The engine's one 24-hour clock: the hour and minute of the day, read from a game's own seconds.

Schema `fulcrum-clock-1`, documented in docs/engine/RISE_WORLD_API.md ("The 24-hour clock").

Every game already counts seconds. This module turns that count into a time of day, the same way
for every kind of game, and decides nothing: it never moves time and never changes an outcome.

- The living world (people.py worlds, `rise_world`) counts from midnight of day 0, as it always
  has: `of_world(w)`.
- The first Rise (settlement_runtime) counts elapsed seconds from the game's start. It has a time
  of day only when the game was started with a clock profile (`clock-1`), which records the hour
  the game opens at in the save: `of_settlement(s)`. A game started without one keeps its meaning:
  it has elapsed seconds and no time of day, and `of_settlement` returns None.

Numbers are in data/clock.json. How long a conversation takes (2 seconds a word, which is 30 words a minute) and the four
parts of the day are Ian's rules of 13 December 2026, as is the hour the first Rise opens at
(06:00, dawn). The living world starts at midnight, as it always has.
"""
import copy
import json
from pathlib import Path

SCHEMA = 'fulcrum-clock-1'
PROFILE = 'clock-1'
DAY, HOUR, MINUTE = 86400, 3600, 60
DATA = Path(__file__).resolve().parents[1] / 'data' / 'clock.json'


def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def profiles():
    return data()['profiles']


def rules(profile=PROFILE):
    """The rules a new game records in its save when it is started with this clock profile."""
    rules = copy.deepcopy(profiles()[profile])
    check_rules(rules)
    return rules


def check_rules(rules):
    start = rules['start_second_of_day']
    assert type(start) is int and 0 <= start < DAY, 'the start time must be a second of the day'
    talk = rules['conversation']
    assert type(talk['seconds_per_word']) is int and talk['seconds_per_word'] >= 0, 'talk is counted in whole seconds'
    hours = [part['from_hour'] for part in rules['day_parts']]
    assert all(type(h) is int and 0 <= h < 24 for h in hours) and hours == sorted(set(hours)), 'day parts are listed by hour'
    assert all(isinstance(part['name'], str) and part['name'] for part in rules['day_parts'])


def part_of_day(hour, day_parts):
    """The named part of the day this hour falls in, or None when the rules name none."""
    if not day_parts:
        return None
    current = day_parts[-1]  # before the first listed hour, the last part is still running (night past midnight)
    for part in day_parts:
        if part['from_hour'] <= hour:
            current = part
    return current['name']


def stamp(seconds, start_second_of_day=0, day_parts=None):
    """The time of day at a game's `seconds`: day (0 is the first day), hour, minute, second, 'HH:MM' and
    'HH:MM:SS'. The clock counts whole seconds, so something shorter than a minute is timed exactly."""
    if type(seconds) is not int or seconds < 0:
        return None
    total = seconds + start_second_of_day
    of_day = total % DAY
    hour, minute = of_day // HOUR, of_day % HOUR // MINUTE
    second = of_day % MINUTE
    return {'day': total // DAY, 'hour': hour, 'minute': minute, 'second': second,
            'text': f'{hour:02d}:{minute:02d}', 'text_seconds': f'{hour:02d}:{minute:02d}:{second:02d}',
            'part': part_of_day(hour, day_parts)}


def reading(seconds, start_second_of_day=0, day_parts=None, profile=None):
    """A full clock reading for a view: the stamp, with the schema, the game's own seconds and the profile."""
    found = stamp(seconds, start_second_of_day, day_parts)
    if found is None:
        return None
    return {'schema': SCHEMA, 'profile': profile, 'elapsed_seconds': seconds,
            'second_of_day': (seconds + start_second_of_day) % DAY, **found}


# ---------------------------------------------------------------- the living world (people.py worlds)

def _living():
    found = data()
    return found['living_world']['start_second_of_day'], found['day_parts']


def of_world(w):
    """The clock of a living settlement: its seconds counted from midnight of day 0."""
    return reading(w['seconds'], *_living(), profile='living-world')


def world_stamp(seconds):
    """The time of day of something recorded in a living settlement at `seconds`."""
    return stamp(seconds, *_living())


# ---------------------------------------------------------------- the first Rise (settlement_runtime)

def settlement_rules(s):
    """The clock rules this game was started with, or None for a game without a clock."""
    found = s.get('day_clock') if isinstance(s, dict) else None
    return found if isinstance(found, dict) else None


def of_settlement(s):
    """The clock of a first-Rise game, or None when the game was started without a clock profile."""
    found = settlement_rules(s)
    if not found or not isinstance(s.get('elapsed_time'), dict):
        return None
    return reading(s['elapsed_time']['seconds'], found['start_second_of_day'], found['day_parts'], found['id'])


def settlement_stamp(s, seconds):
    """The time of day of something that happened at `seconds` in a first-Rise game (None without a clock)."""
    found = settlement_rules(s)
    if not found:
        return None
    return stamp(seconds, found['start_second_of_day'], found['day_parts'])


def words_in(text):
    return len(text.split())


def conversation_seconds(s, words):
    """How long saying `words` takes under the game's clock rules (0 in a game without a clock).

    Rule clock-1 (the user, 13 December 2026): talk is counted by the second, 2 seconds for every word
    (30 words a minute), with no rounding and no minimum.
    """
    found = settlement_rules(s)
    if not found:
        return 0
    return words_in(words) * found['conversation']['seconds_per_word']


def seconds_at_sequence(s, sequence):
    """The elapsed seconds a first-Rise game stood at when the event numbered `sequence` happened.

    For records that were not stamped (every conversation in a game without a clock). Time in the
    first Rise moves only inside the founder's actions, and each of those leaves a receipt with the
    seconds it ended at, so the newest receipt before the event gives the answer exactly. A stamped
    conversation gives its own time, and the time it ended counts for whatever came after it.
    """
    if type(sequence) is not int or not isinstance(s.get('elapsed_time'), dict) or 'settlement_receipts' not in s:
        return None
    found = 0
    for records in s['settlement_receipts'].values():
        for record in records.values():
            if record['recorded_at'] < sequence:
                found = max(found, record['elapsed_seconds'])
    for result in (s.get('communication_results') or {}).values():
        if type(result.get('elapsed_seconds')) is not int:
            continue
        if result['at'] == sequence:
            return result['elapsed_seconds']
        if result['at'] < sequence:
            found = max(found, result['elapsed_seconds'] + result['duration_seconds'])
    return found


def conversation_time(s, result):
    """(seconds a conversation began at, seconds it took) for one communication result.

    Stamped results carry both; an unstamped one in a first-Rise game is placed by its order
    (see seconds_at_sequence) and took no time, as the rule then was.
    """
    if type(result.get('elapsed_seconds')) is int:
        return result['elapsed_seconds'], result.get('duration_seconds', 0)
    if 'settlement_model' in s:
        return seconds_at_sequence(s, result.get('at')), 0
    return None, None


def validate(s):
    found = settlement_rules(s)
    if 'day_clock' in s:
        assert found and 'settlement_model' in s and s['elapsed_time']['axis'] == 'settlement-seconds'
        check_rules(found)
    for result in (s.get('communication_results') or {}).values():
        if 'elapsed_seconds' in result:
            assert found and type(result['elapsed_seconds']) is int and type(result['duration_seconds']) is int
            assert 0 <= result['elapsed_seconds'] <= result['elapsed_seconds'] + result['duration_seconds'] <= s['elapsed_time']['seconds']
