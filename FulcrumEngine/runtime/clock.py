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
- A dated start such as 1415 (the Core's authored scenes) counts elapsed seconds the same way. It has a
  time of day only when it was started with a dated-start clock profile (`clock-2`), recorded in the
  save like the first Rise's. `of_game(s)` reads either kind of game; `of_settlement` is the same reading.

Numbers are in data/clock.json. How long a conversation takes (2 seconds a word, which is 30 words a minute) and the four
parts of the day are Ian's rules of 13 December 2026, as is the hour the first Rise opens at
(06:00, dawn). The living world starts at midnight, as it always has. In dated starts (`clock-2`) speech
keeps the Rise pace and other actions take time by size: minor 2, standard 4, major 6 seconds, with travel
and work at their real length (Ian, 14 December 2026). Which size each action is, and the hour a dated
start opens at, are Claude's until Ian reviews them (see the notes in data/clock.json).
"""
import copy
import json
import re
from pathlib import Path

SCHEMA = 'fulcrum-clock-1'
PROFILE = 'clock-1'
DATED_PROFILE = 'clock-2'
FIRST_RISE, DATED_START = 'first-rise', 'dated-start'
DAY, HOUR, MINUTE = 86400, 3600, 60
DATA = Path(__file__).resolve().parents[1] / 'data' / 'clock.json'


def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def profiles():
    return data()['profiles']


def applies_to(profile):
    """The kind of game a profile is for. A profile that does not say (clock-1) is for the first Rise."""
    return profiles()[profile].get('applies_to', FIRST_RISE)


def profiles_for(kind):
    return [key for key in profiles() if applies_to(key) == kind]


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
    if 'action_sizes' in rules:
        sizes = rules['action_sizes']
        assert sizes and all(type(v) is int and v > 0 for v in sizes.values()), 'action sizes are whole seconds'
        assert all(how in sizes or how in ('speech', 'real') for how in rules['action_kinds'].values())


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

def sized_seconds(rules, action):
    """How long one authored scene action takes under a dated-start clock profile.

    The action's kind picks how: a size name gives that size's seconds; 'speech' counts the words of the
    action's own text at the conversation pace; 'real' (travel and work) keeps the authored length, and
    so does a kind the profile does not list.
    """
    how = rules['action_kinds'].get(action['kind'], 'real')
    if how == 'real':
        return action['duration_seconds']
    if how == 'speech':
        return words_in(action['text']) * rules['conversation']['seconds_per_word']
    return rules['action_sizes'][how]


def sized_actions(rules, actions):
    """A scene's authored actions with each length set by the clock profile, for a new game's save.

    Where a length changes, the action's own wording that names the old number of seconds is brought
    into line, so the game never says one length and takes another. Nothing else is touched.
    """
    result = copy.deepcopy(actions)
    for action in result.values():
        old, new = action['duration_seconds'], sized_seconds(rules, action)
        assert type(new) is int and new > 0, 'an action takes at least one second'
        if new == old:
            continue
        action['duration_seconds'] = new
        said = re.compile(r'\b%d (authored )?seconds\b' % old)
        for key, value in action.items():
            if isinstance(value, str):
                action[key] = said.sub('%d seconds' % new, value)
    return result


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


of_game = of_settlement  # the same reading, by the name that fits a dated start


def settlement_stamp(s, seconds):
    """The time of day of something that happened at `seconds` in a first-Rise game (None without a clock)."""
    found = settlement_rules(s)
    if not found:
        return None
    return stamp(seconds, found['start_second_of_day'], found['day_parts'])


game_stamp = settlement_stamp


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
    if type(sequence) is not int or not isinstance(s.get('elapsed_time'), dict):
        return None
    if 'settlement_receipts' not in s and not (settlement_rules(s) and 'scene_rules' in s):
        return None
    found = 0
    for records in s.get('settlement_receipts', {}).values():
        for record in records.values():
            if record['recorded_at'] < sequence:
                found = max(found, record['elapsed_seconds'])
    if 'settlement_receipts' not in s:
        # A dated start with a clock: time moves only inside the character's scene actions, timed looks
        # and speech. Each leaves a record of the seconds it ended at; an action's own records (what was
        # seen on arriving) carry its sequence and so are placed at the time it ended.
        for record in s.get('scene_action_results', {}).values():
            if record['receipt']['at'] <= sequence:
                found = max(found, record['outcome']['elapsed_total'])
        for record in s.get('process_phase_receipts', {}).values():
            if record['at'] <= sequence:
                found = max(found, record['elapsed_total'])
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
    if 'settlement_model' in s or (settlement_rules(s) and 'scene_rules' in s):
        return seconds_at_sequence(s, result.get('at')), 0
    return None, None


def validate(s):
    found = settlement_rules(s)
    if 'day_clock' in s:
        assert found and type(s['elapsed_time']['seconds']) is int
        if found.get('applies_to', FIRST_RISE) == DATED_START:
            assert 'settlement_model' not in s and s['elapsed_time']['axis'] == s['scene_rules']['elapsed_axis']
        else:
            assert 'settlement_model' in s and s['elapsed_time']['axis'] == 'settlement-seconds'
        check_rules(found)
    for result in (s.get('communication_results') or {}).values():
        if 'elapsed_seconds' in result:
            assert found and type(result['elapsed_seconds']) is int and type(result['duration_seconds']) is int
            assert 0 <= result['elapsed_seconds'] <= result['elapsed_seconds'] + result['duration_seconds'] <= s['elapsed_time']['seconds']
