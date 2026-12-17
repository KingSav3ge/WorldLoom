"""The people a player's character knows: one field set for the app's People tab.

Schema `fulcrum-people-1`, documented in docs/engine/RISE_WORLD_API.md ("People view").
This is a view only. It reads the game and changes nothing, it decides nothing, and it shows only
what the character has themselves seen, been told, or agreed: never another person's private
records, never the campaign's template, never where someone is once they are out of sight.

`people(state, actor)` serves every campaign kept in the one Core state: the first Rise (Steward
Elin, Oren, the clearing) and the dated starts such as 1415. It is built from records the engine
already keeps:

- what the character received (`knowledge` and `evidence`): introductions and spoken words;
- in the first Rise, the character's own receipts, whose lines name who spoke or acted;
- the character's own household, its debts and deals, its grant, and offers made in conversation.

Words and deeds are kept apart: every entry in `known` says whether it is something the person
said (`kind: words`), something the character saw them do (`kind: deed`), or something a third
party or a record said about them (`kind: record`).

`relationship` is the person's standing with the character under the adopted rule rise-standing-1
(runtime/standing.py) in the first Rise with its needs rules. Elsewhere no relationship rule exists,
so it is None and `sections.relationship.available` is False. A campaign or an older save without a kind of record
gets that section marked unavailable with a plain reason, instead of a failure or an empty list
that looks like a fact.

`world_people(game)` gives the same field set for Rise on the living duchy (rise_world.py), built from
the facts the founder has received (`game['knowledge']`): see its own description below.
"""
import copy

import view_words
import clock as day_clock
from types import SimpleNamespace

SCHEMA = 'fulcrum-people-1'
SECTIONS = ('known', 'obligations', 'relationship')
KNOWN_LIMIT = 30  # how many `known` entries a person carries unless asked (a view size, not a game rule)

_NO_RELATIONSHIP = ('This campaign has no relationship rules. Nothing is hidden: the engine keeps no record here of '
                    'how people regard one another.')
_STANDING_NOTE = ('Standing runs from -100 to 100 and starts at 0. It changes only with recorded events, listed for '
                  'each person. It is shown to you and decides nothing.')
_NO_RECORDS = 'This game keeps no record of what its people have seen or been told.'
_NO_DEALS = 'This campaign has no rules for deals or debts between people. Nothing is hidden: the engine keeps no such record here.'
_SOURCE_OF_KIND = {'reported': ('told', 'words'), 'deed': ('seen', 'deed')}


def _section(available, note=None):
    return {'available': available, 'note': note}


def _location(state, actor):
    value = state.get('actors', {}).get(actor, {}).get('current', {}).get('location')
    if isinstance(value, dict): value = value.get('value')
    return value if isinstance(value, str) and value.strip() else None


def _received(state, actor):
    """What the character received, oldest first: (record id, the evidence, the sequence it arrived at)."""
    clock = state.get('clock', 0)
    rows = []
    for key, receipt in state.get('knowledge', {}).get(actor, {}).items():
        evidence = state.get('evidence', {}).get(key)
        if not evidence or not evidence['recorded_at'] <= receipt['received_at'] <= clock:
            continue
        rows.append((key, evidence, receipt['received_at']))
    return sorted(rows, key=lambda r: (r[2], r[0]))


def _offers(state, actor):
    """Offers made in conversation that the character took part in (the communication contract's own list)."""
    if not isinstance(state.get('communication_results'), dict):
        return []
    import communication_contract
    return communication_contract._offers(SimpleNamespace(s=state), actor)


def _talk_seconds(state, actor, action):
    """The game's seconds when the character last held the named first-Rise talk (asking for the grant,
    accepting it, inviting a neighbour): the seconds on the character's own receipt for it. None when
    the save keeps no such receipt."""
    receipts = state.get('settlement_receipts', {}).get(actor, {})
    for event in reversed(state.get('journal') or []):
        params = event.get('params') or {}
        if params.get('actor') == actor and params.get('action') == action and params.get('request_id') in receipts:
            return receipts[params['request_id']]['elapsed_seconds']
    return None


def people(state, actor, limit=KNOWN_LIMIT):
    """Everyone `actor` knows, in the `fulcrum-people-1` field set. `limit=None` returns every entry."""
    actors = state.get('actors', {})
    settlement = 'settlement_model' in state
    # Entries carry times in the first Rise, and in a dated start that was started with a clock (clock-2).
    timed = settlement or bool(day_clock.settlement_rules(state))
    clocked = isinstance(state.get('elapsed_time'), dict) and type(state['elapsed_time'].get('seconds')) is int
    found = {}  # person -> {'known': [...], 'said_to': [...], 'obligations': [...], 'first': (sequence, seconds, at_start, how)}

    def person(pid):
        return found.setdefault(pid, {'known': [], 'said_to': [], 'obligations': [], 'first': []})

    def other(pid):
        return isinstance(pid, str) and pid != actor and pid in actors

    def name(pid):
        return actors[pid].get('name') if pid in actors else None

    # 1. What the character received: words from the person, or a record about them.
    recipients = {r['evidence_id']: r['recipient'] for r in (state.get('communication_results') or {}).values()
                  if r.get('actor') == actor and 'evidence_id' in r}
    for key, evidence, sequence in _received(state, actor):
        at_start = key.startswith('setup:')
        seconds = 0 if at_start and clocked else None
        if seconds is None and timed:
            # A conversation: the time it began (stamped under a clock profile, else placed by its order).
            seconds = day_clock.seconds_at_sequence(state, sequence)
        speaker, subject = evidence.get('originator'), evidence.get('subject')
        if other(speaker):
            person(speaker)['known'].append({'id': 'evidence:' + key, 'at_seconds': seconds, 'at_sequence': sequence,
                'at_start': at_start, 'text': evidence['assertion'], 'source': 'told', 'kind': 'words',
                'from': speaker, 'from_name': name(speaker)})
            person(speaker)['first'].append((sequence, seconds, at_start, 'introduced' if at_start else 'told'))
        if other(subject) and subject != speaker and speaker != actor:
            teller = speaker if other(speaker) else None
            person(subject)['known'].append({'id': 'evidence:' + key, 'at_seconds': seconds, 'at_sequence': sequence,
                'at_start': at_start, 'text': evidence['assertion'], 'source': 'reported', 'kind': 'record',
                'from': teller, 'from_name': name(teller) if teller else None})
            person(subject)['first'].append((sequence, seconds, at_start, 'reported'))
        if speaker == actor and other(recipients.get(key)):
            # The character's own words to someone: kept apart, because they are not knowledge of that person.
            person(recipients[key])['said_to'].append({'id': 'evidence:' + key, 'at_seconds': seconds,
                'at_sequence': sequence, 'text': evidence['assertion']})
            person(recipients[key])['first'].append((sequence, seconds, at_start, 'spoke_to'))

    # 2. The first Rise: the character's own receipts name who spoke (words) and who acted (deeds).
    if settlement:
        receipts = state.get('settlement_receipts', {}).get(actor, {})
        order = sorted(receipts, key=lambda k: (receipts[k]['recorded_at'], receipts[k]['elapsed_seconds'], k))
        for key in order:
            receipt = receipts[key]
            for index, line in enumerate(receipt.get('lines') or []):
                if not other(line.get('speaker')) or line.get('kind') not in _SOURCE_OF_KIND: continue
                source, kind = _SOURCE_OF_KIND[line['kind']]
                who = line['speaker']
                person(who)['known'].append({'id': f'receipt:{key}:{index}', 'at_seconds': receipt['elapsed_seconds'],
                    'at_sequence': receipt['recorded_at'], 'at_start': False, 'text': line['text'],
                    'source': source, 'kind': kind, 'from': who, 'from_name': name(who)})
                person(who)['first'].append((receipt['recorded_at'], receipt['elapsed_seconds'], False, source))

    # 3. People the character was told of by name at the start of a dated campaign.
    clock = state.get('clock', 0)
    for grant in (state.get('gameplay_visibility') or {}).get(actor, {}).get('known_actors', []):
        if (isinstance(grant, dict) and grant.get('active') is True and other(grant.get('actor_id'))
                and type(grant.get('received_at')) is int and 0 <= grant['received_at'] <= clock
                and (grant.get('valid_until') is None or type(grant['valid_until']) is int and grant['valid_until'] >= clock)):
            person(grant['actor_id'])['first'].append((grant['received_at'], None, False, 'known'))

    # 4. The character's own household, and what it owes or has agreed (first Rise).
    household = roles = None
    standings, standing_rules = {}, None
    if settlement:
        from household_view import settlement_debts
        from settlement_runtime import household_of
        roles = {org['actor']: key for key, org in state.get('organizations', {}).items() if org.get('actor')}
    # Someone who keeps no household of their own in this Rise (the steward) has only what they received.
    if settlement and any(actor in h['members'] for h in state.get('households', {}).values()):
        household = household_of(state, actor)
        if isinstance(state.get('needs_rules'), dict):
            # Adopted rule rise-standing-1: worked out from the household's own recorded dealings.
            import standing
            standing_rules = standing.rules()
            standings = standing.settlement_standing(state, household, actor)
            for pid in standings:
                if other(pid): person(pid)
        for member in state['households'][household]['members']:
            if other(member):
                person(member)['first'].append((0, 0 if clocked else None, True, 'household'))
        for debt in settlement_debts(state, household):
            if not other(debt['to']): continue
            # An offer heard but not yet answered is theirs to take or leave; nothing is owed until accepted.
            person(debt['to'])['obligations'].append({**debt,
                'direction': 'they_offered' if debt['status'] == 'offered' else 'you_owe',
                'open': debt['status'] in ('offered', 'open', 'lapsed')})
        grant = state.get('grants', {}).get('founding')
        if grant and grant.get('household') == household:
            giver = state.get('organizations', {}).get(grant['issuer'], {}).get('actor')
            if other(giver):
                person(giver)['obligations'].append({'id': 'grant:founding', 'to': giver, 'to_name': name(giver),
                    'kind': 'grant', 'direction': 'granted_to_you', 'status': grant['status'],
                    'open': bool(grant.get('active')) and grant['status'] in ('offered', 'accepted'),
                    'site': grant['site'], 'rights': list(grant['rights']),
                    'suspended_rights': list(grant.get('suspended_rights', [])),
                    # When it was accepted, or offered while it waits: at the opening if it came with the start.
                    'since_seconds': ((0 if clocked else None) if 'offered_to' not in grant else
                                      _talk_seconds(state, actor, 'accept_grant' if grant['status'] == 'accepted' else 'request_grant')),
                    'due_seconds': None})
        for key, move in state.get('migrations', {}).items():
            # An agreement the founder made with a neighbour to move to the camp; made face to face.
            for mover in move.get('members', []):
                if not other(mover) or mover not in found: continue
                person(mover)['obligations'].append({'id': 'move:' + key, 'to': mover, 'to_name': name(mover),
                    'kind': 'move_to_camp', 'direction': 'they_agreed', 'status': move['status'],
                    'open': move['status'] in ('agreed', 'transit'),
                    'since_seconds': _talk_seconds(state, actor, 'invite'), 'due_seconds': move.get('arrive_at')})

    # 5. Offers made in conversation, as the character received them.
    offers = _offers(state, actor)
    for offer in offers:
        partner = offer['recipient'] if offer['offerer'] == actor else offer['offerer']
        if not other(partner): continue
        person(partner)['obligations'].append({'id': 'offer:' + offer['offer_id'], 'to': partner, 'to_name': name(partner),
            'kind': 'offer', 'direction': 'you_offered' if offer['offerer'] == actor else 'they_offered',
            'status': offer['status'], 'open': offer['status'] == 'offered',
            'terms': copy.deepcopy(offer['terms']),
            'since_seconds': day_clock.seconds_at_sequence(state, offer['proposed_at']) if timed else None,
            'since_sequence': offer['proposed_at'],
            'due_seconds': None})

    here = _location(state, actor)
    rows = []
    for pid, record in found.items():
        known = _merge_repeats(sorted(record['known'], key=lambda e: (e['at_sequence'], e['id'])))
        first = min(record['first'], key=lambda f: (f[0], f[3])) if record['first'] else (None, None, False, None)
        in_household = bool(household) and pid in state['households'][household]['members']
        rows.append({'id': pid, 'name': name(pid),
            'role': (roles or {}).get(pid) or ('household' if in_household else None),
            'in_household': in_household,
            # Whether they are where the character is now. Where an absent person is, the character does not know.
            'here': (_location(state, pid) == here) if settlement and here else None,
            'first_met_seconds': first[1], 'first_met_sequence': first[0], 'first_met_at_start': first[2],
            'first_met_how': first[3],
            'relationship': _relationship(standings.get(pid), standing_rules),
            'known_total': len(known), 'known': known[-limit:] if limit else known,
            'said_to': sorted(record['said_to'], key=lambda e: (e['at_sequence'], e['id'])),
            'obligations': record['obligations']})
    def at(seconds):
        return day_clock.settlement_stamp(state, seconds) if timed else None
    for row in rows:
        # The time of day of every dated entry (None in a game started without a clock).
        row['first_met_clock'] = at(row['first_met_seconds'])
        for entry in row['known']:
            entry['at_clock'], entry['last_at_clock'] = at(entry['at_seconds']), at(entry['last_at_seconds'])
        for entry in row['said_to']:
            entry['at_clock'] = at(entry['at_seconds'])
        for event in (row['relationship'] or {}).get('events', []):
            event['at_clock'] = at(event['at_seconds'])
        row['obligations'] = [{**o, 'since_clock': at(o.get('since_seconds')), 'due_clock': at(o.get('due_seconds'))}
                              for o in row['obligations']]
        # Plain words beside the codes (view-words-1): labels only, the codes stay as they are.
        row['first_met_how_text'] = view_words.text('first_met_how', row['first_met_how'])
        for event in (row['relationship'] or {}).get('events', []):
            event['event_text'] = view_words.text('standing_event', event['event'])
        for o in row['obligations']:
            o['kind_text'] = view_words.text('kind', o['kind'])
            o['status_text'] = view_words.text('status', o['status'])
            o['direction_text'] = view_words.text('obligation_direction', o['direction'])
            if 'rights' in o:
                o['rights_text'] = view_words.texts('right', o['rights'])
                o['suspended_rights_text'] = view_words.texts('right', o['suspended_rights'])
    rows.sort(key=lambda r: (r['first_met_sequence'] is None, r['first_met_sequence'] or 0, r['id']))
    has_records = isinstance(state.get('knowledge'), dict) and isinstance(state.get('evidence'), dict)
    deals = settlement or isinstance(state.get('communication_results'), dict)
    return {'schema': SCHEMA, 'campaign': 'rise-settlement' if settlement else 'core', 'actor': actor,
            'elapsed_seconds': state['elapsed_time']['seconds'] if clocked else None,
            'clock': day_clock.of_settlement(state) if timed else None,
            'sections': {'known': _section(has_records, None if has_records else _NO_RECORDS),
                         'obligations': _section(deals, None if deals else _NO_DEALS),
                         'relationship': (_section(True, _STANDING_NOTE) if standing_rules
                                          else _section(False, _NO_RELATIONSHIP))},
            'people': rows}


def _relationship(row, rules):
    """A person's standing with the character under rise-standing-1, or None where no rule applies."""
    if rules is None:
        return None
    import standing
    row = row or {'standing': rules['start'], 'label': standing.label(rules['start']), 'events': []}
    return {'profile': standing.PROFILE, 'standing': row['standing'], 'label': row['label'],
            'min': rules['min'], 'max': rules['max'], 'events': copy.deepcopy(row['events'])}


def _merge_repeats(entries):
    """The same thing seen or heard again (Oren's standing offer, restated at every look) is one entry:
    it keeps its first time, and gains `times` and the last time it was repeated."""
    merged, index = [], {}
    for entry in entries:
        key = (entry['text'], entry['source'], entry['kind'], entry['from'])
        if key in index:
            first = index[key]
            first['times'] += 1
            first['last_at_seconds'], first['last_at_sequence'] = entry['at_seconds'], entry['at_sequence']
        else:
            index[key] = {**entry, 'times': 1, 'last_at_seconds': entry['at_seconds'], 'last_at_sequence': entry['at_sequence']}
            merged.append(index[key])
    return merged


# ---------------------------------------------------------------- Rise on the living duchy (rise_world.py)

_WORLD_STANDING_NOTE = ('Standing runs from -100 to 100 and starts at 0. Here it is the living world\'s own number '
                        'for how that person regards you. The engine keeps no list of what changed it, so no events '
                        'are listed. It is shown to you; what people do follows the world\'s own rules.')
_WORLD_NO_DEALS = ('This campaign keeps its debts and wages between households, on the household sheet. Nothing is '
                   'hidden: the engine keeps no deal between you and one person here.')
_WORLD_OLD_SAVE = ('This game was begun before the engine recorded which people its records name. Only your '
                   'household and what you have learned since are listed.')
_DAY, _HOUR = 86400, 3600


def _regard(game, sid, pid, w):
    """The living world's number for how `pid` regards the founder, where the founder is known in that
    settlement: as themselves at home, as the visitor they are (or last were) elsewhere."""
    pl = game['player']
    if sid == pl['sid']:
        me = pl['pid']
    elif sid == pl['at'] and pl.get('visitor_pid'):
        me = pl['visitor_pid']
    else:
        head = f'visitor.{pl["pid"]}.'
        visits = [q for q in w['people'] if q.startswith(head)]
        me = max(visits, key=lambda q: tuple(int(x) for x in q[len(head):].split('.')), default=None)
    return w.get('affinity', {}).get(pid, {}).get(me, 0) if me else 0


def world_people(game, limit=KNOWN_LIMIT):
    """Everyone the founder of a living-duchy Rise knows, in the `fulcrum-people-1` field set.

    Built only from what the founder has received: their own household, and the facts in the founder's
    knowledge that name a person (a notice seen or told, an attempt made on someone, words said to someone).
    Someone merely in sight is not listed: the "people here" list shows those. A person's id is `<person>@<settlement>`, because the same short id can be
    used in two settlements; `local_id` is the id the "people here" list uses, and `settlement` says where
    they were known. Nobody the founder has no record of is listed, and nothing is said of where an absent
    person is now. `relationship` is the living world's own number for how the person regards the founder,
    with the word bands of rise-standing-1. The view reads the game and changes nothing."""
    import freetext
    import standing
    pl = game['player']
    rw = game['rw']
    founder = pl['pid']
    home = rw['places'][pl['sid']]['world']
    names = {s['id']: s['name'] for s in rw['region']['settlements']}
    facts = game.get('knowledge', {}).get(founder, [])
    found = {}

    def person(ref):
        sid, pid = ref
        if sid not in rw['places'] or pid not in rw['places'][sid]['world']['people']:
            return None
        if (sid, pid) == (pl['sid'], founder) or pid.startswith(f'visitor.{founder}.'):
            return None
        return found.setdefault((sid, pid), {'known': [], 'said_to': [], 'first': []})

    def when(index, fact):
        seconds = fact['at_seconds'] if type(fact.get('at_seconds')) is int else fact['day'] * _DAY + fact['hour'] * _HOUR
        return fact.get('seq', index), seconds

    hid = home['people'][founder]['household']
    for pid in home['households'][hid]['members']:
        record = person((pl['sid'], pid))
        if record is not None:
            born = home['people'][pid].get('born_at')
            # A child born since the start is first known at its birth; the others from the opening.
            record['first'].append((-1, 0, True, 'household') if born is None else (-1, born, False, 'household'))
    recorded = False
    for index, fact in enumerate(facts):
        recorded = recorded or 'seq' in fact
        sequence, seconds = when(index, fact)
        at_start = fact.get('kind') in ('grant', 'neighbours') and seconds == 0
        for ref in fact.get('about') or []:
            record = person(ref)
            if record is None: continue
            seen = fact.get('kind') == 'attempt'
            who = '@'.join((ref[1], ref[0]))
            record['known'].append({'id': f'fact:{sequence}', 'at_seconds': seconds, 'at_sequence': sequence,
                'at_start': at_start, 'text': fact['text'], 'source': 'seen' if seen else 'reported',
                'kind': 'deed' if seen else 'record', 'from': who if seen else None,
                'from_name': rw['places'][ref[0]]['world']['people'][ref[1]]['name'] if seen else None})
            record['first'].append((sequence, seconds, at_start, 'seen' if seen else 'reported'))
        if fact.get('to'):
            record = person(fact['to'])
            if record is not None:
                record['said_to'].append({'id': f'fact:{sequence}', 'at_seconds': seconds, 'at_sequence': sequence,
                                          'text': fact.get('words', fact['text'])})
                record['first'].append((sequence, seconds, False, 'spoke_to'))

    at_world = rw['places'][pl['at']]['world']
    me_here = founder if pl['at'] == pl['sid'] else pl.get('visitor_pid')
    present = set(freetext.present(at_world, me_here)) if me_here in at_world['people'] else set()
    rules = standing.rules()
    rows = []
    for (sid, pid), record in found.items():
        w = rw['places'][sid]['world']
        who = w['people'][pid]
        known = _merge_repeats(sorted(record['known'], key=lambda e: (e['at_sequence'], e['id'])))
        first = min(record['first'], key=lambda f: (f[0], f[3]))
        in_household = sid == pl['sid'] and pid in home['households'][hid]['members']
        here = sid == pl['at'] and pid in present
        value = max(rules['min'], min(rules['max'], _regard(game, sid, pid, w)))
        rows.append({'id': f'{pid}@{sid}', 'local_id': pid, 'settlement': sid, 'settlement_name': names.get(sid),
            'name': who['name'],
            # Their work is published only while the founder can see them (as in the "people here" list).
            'role': 'household' if in_household else who.get('job') if here else None,
            'in_household': in_household, 'here': here,
            'first_met_seconds': first[1], 'first_met_sequence': first[0], 'first_met_at_start': first[2],
            'first_met_how': first[3],
            'relationship': {'profile': standing.PROFILE, 'standing': value, 'label': standing.label(value),
                             'min': rules['min'], 'max': rules['max'], 'events': []},
            'known_total': len(known), 'known': known[-limit:] if limit else known,
            'said_to': sorted(record['said_to'], key=lambda e: (e['at_sequence'], e['id'])),
            'obligations': []})
    for row in rows:
        row['first_met_clock'] = day_clock.world_stamp(row['first_met_seconds'])
        for entry in row['known']:
            entry['at_clock'] = day_clock.world_stamp(entry['at_seconds'])
            entry['last_at_clock'] = day_clock.world_stamp(entry['last_at_seconds'])
        for entry in row['said_to']:
            entry['at_clock'] = day_clock.world_stamp(entry['at_seconds'])
        row['first_met_how_text'] = view_words.text('first_met_how', row['first_met_how'])
    rows.sort(key=lambda r: (r['first_met_sequence'], r['id']))
    return {'schema': SCHEMA, 'campaign': 'rise-world', 'actor': founder,
            'elapsed_seconds': home['seconds'], 'clock': day_clock.of_world(home),
            'sections': {'known': _section(True, None if recorded or not facts else _WORLD_OLD_SAVE),
                         'obligations': _section(False, _WORLD_NO_DEALS),
                         'relationship': _section(True, _WORLD_STANDING_NOTE)},
            'people': rows}
