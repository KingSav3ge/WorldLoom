"""How people stand with the founder in the first Rise (profile rise-standing-1).

Adopted by the user on 13 December 2026: one standing number for each pair, from -100 to 100 as in
the living duchy, starting at 0 and changed only by recorded events. Numbers and word bands are in
data/standing.json.

The number is worked out from records the game already keeps (relief lent and worked off, Oren's
deals, the steward's inspections), so it needs nothing new in a save and reads the same for games
begun before the rule. It is shown to the player and decides nothing.

| Recorded event | Change |
|---|---|
| They lend the founder's household grain (Elin's relief, Oren's deal) | lent_grain |
| The work owed for it is finished without being found overdue or lapsing | debt_done_on_time |
| The work owed is finished after that | debt_done_late |
| The day passes without the work promised to Oren | deal_lapsed |
| Elin's inspection finds the footpath upkeep overdue | upkeep_overdue |
"""
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'standing.json'
PROFILE = 'rise-standing-1'
_INSPECTION = 'steward-inspection:'


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def rules(profile=PROFILE):
    return data()['profiles'][profile]


def label(value, profile=PROFILE):
    return next(band['label'] for band in rules(profile)['bands'] if value >= band['from'])


def settlement_events(s, household, founder):
    """Every recorded event that changes someone's standing with `household`, oldest first:
    (person, at_seconds, event, record id). Only the household's own dealings are read."""
    events = []
    # The steward's inspection leaves a receipt with the founder each time it finds upkeep overdue.
    overdue = sorted(r['elapsed_seconds'] for key, r in s.get('settlement_receipts', {}).get(founder, {}).items()
                     if key.startswith(_INSPECTION))
    for key, o in s.get('relief_obligations', {}).items():
        if o['debtor'] != household: continue
        lender = s['organizations'][o['creditor']]['actor']
        events.append((lender, o['created_at'], 'lent_grain', key))
        end = o.get('discharged_at') if o['status'] == 'discharged' else None
        found = [t for t in overdue if o['created_at'] < t and (end is None or t <= end)]
        events.extend((lender, t, 'upkeep_overdue', f'{key}:overdue:{t}') for t in found)
        if end is not None:
            events.append((lender, end, 'debt_done_late' if found else 'debt_done_on_time', key + ':done'))
    for key, d in s.get('oren_deals', {}).items():
        if d['debtor'] != household or 'accepted_at' not in d: continue
        lender = s['households'][d['creditor']]['members'][0]
        events.append((lender, d['accepted_at'], 'lent_grain', key))
        if 'lapsed_at' in d:
            events.append((lender, d['lapsed_at'], 'deal_lapsed', key + ':lapsed'))
        if 'settled_at' in d:
            events.append((lender, d['settled_at'], 'debt_done_late' if 'lapsed_at' in d else 'debt_done_on_time', key + ':done'))
    order = {'lent_grain': 0, 'upkeep_overdue': 1, 'deal_lapsed': 1, 'debt_done_late': 2, 'debt_done_on_time': 2}
    return sorted(events, key=lambda e: (e[1], order[e[2]], e[3]))


def settlement_standing(s, household, founder, profile=PROFILE):
    """person -> {'standing', 'label', 'events'} for everyone with a recorded event."""
    r = rules(profile)
    result = {}
    for who, at, event, key in settlement_events(s, household, founder):
        row = result.setdefault(who, {'standing': r['start'], 'events': []})
        change = r['changes'][event]
        row['standing'] = max(r['min'], min(r['max'], row['standing'] + change))
        row['events'].append({'id': key, 'at_seconds': at, 'event': event, 'change': change, 'standing_after': row['standing']})
    for row in result.values():
        row['label'] = label(row['standing'], profile)
    return result
