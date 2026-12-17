"""Prewritten replies: the people of the first Rise show they heard what the player said.

The user's rule, 15 December 2026: "For now, the prewritten responses will speak for Oren and Elin".
Profile `rise-replies-1` (data/replies.json), opt-in through the setup choice `reply_profile`; the
rules are copied into the save as `reply_rules`. A game started without it is unchanged: nobody
answers, as before.

A reply is words only. Under `rise-replies-1` it is one of the person's prewritten lines, picked by
one replayable draw (chance.py) from the game, the moment and the request, so the same request
always gives the same line. Under `rise-replies-2` (the user, 15 December 2026: "A + B + C") that
line is followed by the person's prewritten line on the first topic spotted in the player's words,
and by one pointer to what the person can do for the player now. Spotting a topic only chooses
which prewritten line is shown: the player's words are never turned into an action. A reply decides
nothing, moves nothing and takes no time: what Elin or Oren agree to is still decided only by their
own actions.
"""
import copy
import json
import re
from pathlib import Path

import chance
from irgs_reference import digest

DATA = Path(__file__).resolve().parents[1] / 'data' / 'replies.json'
PROFILE = 'rise-replies-1'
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


def check_rules(rules):
    assert isinstance(rules['id'], str) and rules['id'] and rules['source_ref']
    assert isinstance(rules['lines'], dict) and rules['lines']
    for speaker, lines in rules['lines'].items():
        assert isinstance(speaker, str) and lines
        for line in lines:
            assert isinstance(line['text'], str) and line['text'].strip()
            assert type(line['weight']) is int and line['weight'] > 0
    if 'topics' in rules:
        assert set(rules['topic_order']) == set(rules['topics']) and len(rules['topic_order']) == len(rules['topics'])
        assert all(words and all(w == w.lower() and w.isalpha() for w in words) for words in rules['topics'].values())
        for speaker, lines in rules['topic_lines'].items():
            assert speaker in rules['lines'] and set(lines) <= set(rules['topics'])
            assert all(isinstance(t, str) and t.strip() for t in lines.values())
    for speaker, lines in rules.get('pointers', {}).items():
        assert speaker in rules['lines'] and all(isinstance(t, str) and t.strip() for t in lines.values())


def topic_of(rules, words):
    """The first topic, in the rules' order, with one of its words among what was said (whole words,
    letters only, any case). None when no topic is spotted or the rules have no topics."""
    said = set(re.findall(r'[a-z]+', words.lower()))
    for topic in rules.get('topic_order', []):
        if said & set(rules['topics'][topic]):
            return topic
    return None


def pointer_for(s, recipient):
    """Which pointer, if any, the person spoken to gives: what they can do for the founder now, read
    from that person's own records and the founder's own household. It promises nothing."""
    from settlement_runtime import household_of
    home = household_of(s, 'founder')
    if recipient == 'elin':
        grant = s['grants'].get('founding')
        if grant is None:
            return 'ask_grant'
        if grant['status'] == 'offered':
            return 'accept_grant'
        if any(o['debtor'] == home and o['status'] == 'open' for o in s.get('relief_obligations', {}).values()):
            return 'owed_upkeep'
        if 'relief_obligations' in s:
            found = [a for a in s['provision']['assessments'].values() if a['household'] == home]
            latest = max(found, key=lambda a: a['at']) if found else None
            relieved = {o['shortfall'] for o in s['relief_obligations'].values() if o['debtor'] == home}
            if latest and latest['deficit'] > 0 and f"{latest['at']}:{home}" not in relieved:
                return 'ask_relief'
        return None
    if recipient == 'oren':
        deals = sorted(s.get('oren_deals', {}).values(), key=lambda d: d['offered_at'])
        if deals and deals[-1]['status'] == 'offered':
            return 'hear_offer'
        if deals and deals[-1]['status'] in ('open', 'lapsed'):
            return 'owed_work'
        if 'camp' in s['settlements'] and 'oren-move' not in s['migrations']:
            return 'ask_move'
    return None


def reply(s, at, request_id, recipient, words=''):
    """The prewritten reply `recipient` gives, or None when the game has no reply rules or the person
    has no lines. One draw per request picks the line that shows they heard; a topic line and a
    pointer follow where the rules have them. Nothing is changed here."""
    found = s.get('reply_rules')
    if not found or recipient not in found['lines']:
        return None
    lines = found['lines'][recipient]
    seed = digest([s['campaign_id'], at, s['elapsed_time']['seconds']])
    value = chance.draw(seed, request_id, 'reply:' + recipient)
    index = chance.pick([(i, line['weight']) for i, line in enumerate(lines)], value)
    answer = {'speaker': recipient, 'text': lines[index]['text'], 'line': index, 'draw': value, 'profile': found['id']}
    if 'topics' not in found and 'pointers' not in found:
        return answer  # rise-replies-1: the one line
    parts = [{'kind': 'heard', 'text': lines[index]['text']}]
    topic = topic_of(found, words)
    if topic and topic in found.get('topic_lines', {}).get(recipient, {}):
        parts.append({'kind': 'topic', 'topic': topic, 'text': found['topic_lines'][recipient][topic]})
    pointer = pointer_for(s, recipient) if recipient in found.get('pointers', {}) else None
    if pointer:
        parts.append({'kind': 'pointer', 'pointer': pointer, 'text': found['pointers'][recipient][pointer]})
    answer.update(text=' '.join(part['text'] for part in parts), parts=parts)
    return answer


def validate(s):
    if 'reply_rules' in s:
        assert 'settlement_model' in s, 'prewritten replies belong to the first Rise'
        check_rules(s['reply_rules'])
    for result in (s.get('communication_results') or {}).values():
        if 'reply' in result:
            assert 'reply_rules' in s and result['status'] == 'testimony_received'
            said, rules = result['reply'], s['reply_rules']
            heard = rules['lines'][said['speaker']][said['line']]['text']
            if 'parts' not in said:
                assert heard == said['text']
                continue
            assert said['parts'][0] == {'kind': 'heard', 'text': heard}
            assert said['text'] == ' '.join(part['text'] for part in said['parts'])
            for part in said['parts'][1:]:
                if part['kind'] == 'topic':
                    assert rules['topic_lines'][said['speaker']][part['topic']] == part['text']
                else:
                    assert part['kind'] == 'pointer' and rules['pointers'][said['speaker']][part['pointer']] == part['text']
