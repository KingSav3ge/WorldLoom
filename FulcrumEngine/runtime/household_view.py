"""What a player's own household looks like to them: one field set for the app's Household tab.

Schema `fulcrum-household-1`, documented in docs/engine/RISE_WORLD_API.md ("Household sheet").
These are views only. They read the game and change nothing, they decide nothing, and they show
only what the founder can know: their own household, its own dealings and its own animals.

Two sources give the same field set:

- `settlement_household(state, actor)`: the first Rise (Steward Elin, Oren, the clearing).
- `world_household(world, household_id, player_id)`: Rise on the living duchy (`rise_world`).

A section the campaign's rules do not have is published as `available: False` with a plain
reason, so the app can say so instead of guessing or showing an empty list as if it were a fact.
"""
import copy

import clock
import view_words

SCHEMA = 'fulcrum-household-1'
SECTIONS = ('health', 'skills', 'ledger', 'animals', 'stores', 'age', 'job')
ENTRY_LIMIT = 30  # how many ledger entries a view returns unless asked (a view size, not a game rule)

_SETTLEMENT_ACCOUNTS = {'steward-store': 'the commons store', 'wild-store': 'the woods by the clearing'}
_SET_ASIDE = {'seed': 'kept as seed', 'work': 'in use for work under way'}
_NO_RECORD = 'This Rise campaign keeps no record of people\u2019s {what}. Nothing is hidden: the engine holds no such fact here.'
_NOT_IN_THIS_RISE = 'This Rise campaign has no {what} rules. Nothing is hidden: the engine keeps no such record here.'


def _section(available, note=None):
    return {'available': available, 'note': note}


def _counted(quantity, unit):
    """'1 portion', '3 portions': the first Rise's unit names are plural words."""
    return f'{quantity} {unit[:-1] if quantity == 1 and unit.endswith("s") else unit}'


def _held(material, quantity, unit, text, set_aside):
    """One line of what a household holds. `quantity` counts everything of the material the household
    has, `set_aside` the parts of it that are spoken for (seed, work under way), and `free` the rest."""
    return {'material': material, 'quantity': quantity, 'unit': unit, 'text': text,
            'set_aside': set_aside, 'free': max(0, quantity - sum(part['quantity'] for part in set_aside))}


# ---------------------------------------------------------------- the first Rise (settlement_runtime)

def latest_provision(s, household):
    """The household's newest provision record, chosen by its time as the rules do.

    The records are kept in a dictionary whose order is not their time order once a game has
    been saved and loaded (saves sort the keys as text, so '108000:…' comes before '86400:…').
    Never take 'the last one' from that dictionary: use this.
    """
    found = [a for a in s['provision']['assessments'].values() if a['household'] == household]
    return copy.deepcopy(max(found, key=lambda a: a['at'])) if found else None


def receipt_lines(receipt):
    """A receipt's text as lines with their speakers. Joined by a space, the lines are the text.

    A receipt without labelled speakers (all of them before this change, and plain narration
    since) is one narration line.
    A line's kind is reported (the character's words), deed (something they did) or narration.
    """
    if receipt.get('lines'):
        return copy.deepcopy(receipt['lines'])
    return [{'text': receipt['text'], 'speaker': None, 'speaker_name': None, 'kind': 'narration'}]


def settlement_receipts(s, actor):
    """The actor's receipts, oldest first, each with its id and its lines (see receipt_lines).

    Ordered by when they were recorded, not by dictionary order, so the list is the same before
    and after a save.
    """
    records = s['settlement_receipts'].get(actor, {})
    order = sorted(records, key=lambda k: (records[k]['recorded_at'], records[k]['elapsed_seconds'], k))
    return [{'id': key, **copy.deepcopy(records[key]), 'lines': receipt_lines(records[key]),
             'clock': clock.settlement_stamp(s, records[key]['elapsed_seconds'])} for key in order]


def _account_name(s, account):
    if account in _SETTLEMENT_ACCOUNTS:
        return _SETTLEMENT_ACCOUNTS[account]
    household = s['households'].get(account)
    if household is None:
        return account
    if household.get('name'):
        return household['name']
    names = [s['actors'][a]['name'] for a in household['members']]
    return (names[0] + '’s household') if names else account


def _debt_words(debts):
    """Plain words beside each debt's codes (view-words-1): labels only, the codes stay as they are."""
    for debt in debts:
        debt['kind_text'] = view_words.text('kind', debt['kind'])
        debt['status_text'] = view_words.text('status', debt['status'])
    return debts


def _entry_words(entries):
    for entry in entries:
        entry['direction_text'] = view_words.text('ledger_direction', entry['direction'])
    return entries


def settlement_debts(s, h):
    """What household `h` owes in the first Rise, as its people know it: relief owed to the steward
    as footpath upkeep, and work owed to Oren. Oldest first. (Also the people view's debts.)"""
    units = s['settlement_model'].get('units', {})
    debts = []
    for key, o in s.get('relief_obligations', {}).items():
        if o['debtor'] != h: continue
        creditor = s['organizations'][o['creditor']]['actor']
        debts.append({'id': key, 'to': creditor, 'to_name': s['actors'][creditor]['name'], 'kind': o['kind'],
                      'for': {'material': 'grain', 'quantity': o['grain'], 'unit': units.get('grain')},
                      'owed_seconds': o['owed_seconds'], 'done_seconds': min(o['discharged_seconds'], o['owed_seconds']),
                      'left_seconds': max(0, o['owed_seconds'] - o['discharged_seconds']),
                      'status': o['status'], 'since_seconds': o['created_at'], 'due_seconds': None})
    for key, d in s.get('oren_deals', {}).items():
        # An offer the founder has not yet heard is not theirs to know; a declined one left no debt.
        if d['debtor'] != h or d['status'] == 'declined' or (d['status'] == 'offered' and not d['told']): continue
        debts.append({'id': key, 'to': 'oren', 'to_name': s['actors']['oren']['name'], 'kind': 'labour',
                      'for': {'material': 'grain', 'quantity': d['grain'], 'unit': units.get('grain')},
                      'owed_seconds': d['labour_seconds'], 'done_seconds': min(d['worked_seconds'], d['labour_seconds']),
                      'left_seconds': max(0, d['labour_seconds'] - d['worked_seconds']),
                      'status': d['status'], 'since_seconds': d.get('accepted_at', d['offered_at']),
                      'due_seconds': d.get('due_at')})
    debts.sort(key=lambda d: (d['since_seconds'], d['id']))
    for debt in debts:
        debt['since_clock'] = clock.settlement_stamp(s, debt['since_seconds'])
        debt['due_clock'] = clock.settlement_stamp(s, debt['due_seconds'])
    return _debt_words(debts)


def settlement_household(s, actor, limit=ENTRY_LIMIT):
    """The founder's household in the first Rise, in the `fulcrum-household-1` field set."""
    from settlement_runtime import household_of, location, _needs_on, _tired
    h = household_of(s, actor)
    site = location(s, actor)
    household = s['households'][h]
    now = s['elapsed_time']['seconds']
    needs_on = _needs_on(s)
    units = s['settlement_model'].get('units', {})
    members = []
    for member in household['members']:
        here = location(s, member) == site
        needs = None
        if needs_on and here and member in s['needs']:
            # As when inspecting: only members who are with the founder are described.
            need = s['needs'][member]
            needs = {'hungry': need['hungry'], 'tired': _tired(s, member),
                     'soaked': need.get('soaked_until', 0) > now,
                     'soaked_seconds_left': max(0, need.get('soaked_until', 0) - now),
                     'work_seconds_since_rest': need['worked_since_rest'],
                     'work_seconds_limit': s['needs_rules']['fatigue_work_seconds']}
        members.append({'id': member, 'name': s['actors'][member]['name'], 'player': member == actor,
                        'here': here, 'age': None, 'job': None, 'needs': needs,  # see sections.age and sections.job
                        'health': None, 'stats': None, 'skills': None})
    debts = settlement_debts(s, h)
    # The household's own accounts: its stores, and (rule rise-needs-4) what its people carry.
    own = {h} | {a for a, info in s['stock_accounts'].items() if a.startswith('pack:') and info.get('household') == h}
    entries = []
    for key, t in s.get('relief_transfers', {}).items():
        if (t['from'] in own) == (t['to'] in own): continue  # not ours, or only moved between stores and pack
        coming_in = t['to'] in own
        other = t['from'] if coming_in else t['to']
        entries.append({'id': key, 'at_seconds': t['elapsed_seconds'], 'at_clock': clock.settlement_stamp(s, t['elapsed_seconds']),
                        'direction': 'in' if coming_in else 'out',
                        'material': t['material'], 'quantity': t['quantity'], 'unit': units.get(t['material']),
                        'with': other, 'with_name': _account_name(s, other), 'why': None})
    for key, f in s['material_flows'].items():
        if f.get('account') not in own: continue
        entries.append({'id': key, 'at_seconds': f['elapsed_seconds'], 'at_clock': clock.settlement_stamp(s, f['elapsed_seconds']),
                        'direction': 'used',
                        'material': f['material'], 'quantity': f['quantity'], 'unit': units.get(f['material']),
                        'with': None, 'with_name': None, 'why': f['purpose']})
    entries.sort(key=lambda e: (e['at_seconds'], e['id']))
    _entry_words(entries)

    import place_view
    from settlement_runtime import _reserved_material
    stores_at = s['stock_accounts'][h]['site']
    items = []
    for material in sorted(set(units) | set(s['stocks'][h])):
        quantity = s['stocks'][h].get(material, 0)
        unit = units.get(material)
        set_aside = []
        seed = min(quantity, household['seed_reserve']) if material == 'grain' else 0
        if seed:
            set_aside.append({'why': 'seed', 'why_text': _SET_ASIDE['seed'], 'quantity': seed, 'text': _counted(seed, unit)})
        working = min(quantity - seed, _reserved_material(s, h, material))
        if working > 0:
            set_aside.append({'why': 'work', 'why_text': _SET_ASIDE['work'], 'quantity': working, 'text': _counted(working, unit)})
        items.append(_held(material, quantity, unit, _counted(quantity, unit), set_aside))
    carried = []
    for account in sorted(own - {h}):
        carrier = s['stock_accounts'][account]['carrier']
        grain = s['stocks'][account].get('grain', 0)
        carried.append({'by': carrier, 'by_name': s['actors'][carrier]['name'], 'here': location(s, carrier) == site,
                        'food_limit': s['needs_rules']['pack_grain_limit'],
                        'items': [_held('grain', grain, units.get('grain'), _counted(grain, units.get('grain')), [])] if grain else []})
    stock = {'site': stores_at, 'site_name': place_view.title(s, stores_at), 'founder_here': stores_at == site,
             'items': items, 'carried': carried}
    return {'schema': SCHEMA, 'campaign': 'rise-settlement', 'name': household.get('name'),
            'elapsed_seconds': now, 'clock': clock.of_settlement(s), 'members': members,
            'sections': {'health': _section(False, _NOT_IN_THIS_RISE.format(what='health or injury')),
                         'skills': _section(False, _NOT_IN_THIS_RISE.format(what='stats or skills')),
                         'ledger': _section(True, 'This Rise has no coin: debts are owed in work, and goods move in whole portions and bundles.'),
                         'animals': _section(False, _NOT_IN_THIS_RISE.format(what='animal')),
                         'stores': _section(True, 'Everything the household owns is kept in one place; what is set aside as seed or for work under way is not free to eat or use.'),
                         'age': _section(False, _NO_RECORD.format(what='ages')),
                         'job': _section(False, _NO_RECORD.format(what='trades or jobs'))},
            'stores': stock,
            'ledger': {'money': None, 'debts': debts, 'entries_total': len(entries),
                       'entries': entries[-limit:] if limit else entries},
            'animals': []}


# ---------------------------------------------------------------- Rise on the living duchy (people.py worlds)

def world_household(w, hid, player=None, limit=ENTRY_LIMIT):
    """A household of a living settlement, in the `fulcrum-household-1` field set."""
    import animals
    import materials
    import money
    household = w['households'][hid]
    members = []
    for pid in household['members']:
        p = w['people'][pid]
        if not p['alive']: continue
        injuries = [{'where': i['where'], 'severity': i['severity'], 'healing': i['heal_left_x100'] > 0,
                     'days_since': i['days_since']} for i in p.get('injuries', [])]
        members.append({'id': pid, 'name': p['name'], 'player': pid == player, 'here': pid not in w['away'],
                        'age': p['age'], 'job': p['job'],
                        'needs': {'yesterday': p['yesterday'], 'days_starving': p['days_starving']},
                        'health': {'state': p['health'], 'injuries': injuries},
                        'stats': dict(sorted(p.get('stats', {}).items())),
                        'skills': dict(sorted(p.get('skills', {}).items()))})
    coins = w['stocks'][hid].get('money', 0)
    debts = []
    credit = w.get('credit', {}).get(hid)
    if credit and credit['owed']:
        debts.append({'id': 'credit:' + hid, 'to': 'trader', 'to_name': 'the carrier', 'kind': 'credit',
                      'owed_coins': credit['owed'], 'owed_text': money.display(credit['owed'], w['currency']),
                      'status': 'bad' if credit['bad'] else 'open'})
    for key, owed in sorted(w.get('labour', {}).get('owed', {}).items()):
        employer, _, worker = key.partition('>')
        if hid not in (employer, worker): continue
        other = worker if employer == hid else employer
        debts.append({'id': 'wages:' + key, 'to': other, 'to_name': w['households'].get(other, {}).get('name', other),
                      'kind': 'wages_owed_by_us' if employer == hid else 'wages_owed_to_us',
                      'owed_barley_g': owed, 'owed_text': materials.display('barley', owed),
                      'status': 'open'})
    own = (hid, 'seed:' + hid)
    entries = []
    for index, t in enumerate(w['transfers']):
        if (t['from'] in own) == (t['to'] in own): continue  # not ours, or only moved between our own stores
        coming_in = t['to'] in own
        other = t['from'] if coming_in else t['to']
        text = money.display(t['quantity'], w['currency']) if t['material'] == 'money' else materials.display(t['material'], t['quantity'])
        entries.append({'id': str(index), 'at_seconds': t['at'], 'at_clock': clock.world_stamp(t['at']), 'day': t['at'] // 86400,
                        'direction': 'in' if coming_in else 'out', 'material': t['material'],
                        'quantity': t['quantity'], 'text': text, 'with': other,
                        'with_name': w['households'].get(other, {}).get('name', other), 'why': t['why']})
    _debt_words(debts)
    _entry_words(entries)
    herds = []
    for kind, herd in sorted(w.get('herds', {}).get(hid, {}).items()):
        if not herd['born']: continue
        adults = len(animals._adults(w, herd, animals.species()[kind]))
        herds.append({'kind': kind, 'count': len(herd['born']), 'adults': adults, 'young': len(herd['born']) - adults})
    seeds = w['stocks'].get('seed:' + hid, {})
    items = []
    for material in sorted(set(w['stocks'][hid]) | set(seeds)):
        if material == 'money': continue  # coin is in the ledger
        seed = seeds.get(material, 0)
        quantity = w['stocks'][hid].get(material, 0) + seed
        if not quantity: continue
        set_aside = [{'why': 'seed', 'why_text': _SET_ASIDE['seed'], 'quantity': seed, 'text': materials.display(material, seed)}] if seed else []
        items.append(_held(material, quantity, materials.precision(material), materials.display(material, quantity), set_aside))
    stock = {'site': None, 'site_name': None, 'founder_here': None, 'items': items, 'carried': []}
    return {'schema': SCHEMA, 'campaign': 'rise-world', 'name': household.get('name'),
            'elapsed_seconds': w['seconds'], 'clock': clock.of_world(w), 'members': members,
            'sections': {name: _section(True) for name in SECTIONS},
            'stores': stock,
            'ledger': {'money': {'coins': coins, 'text': money.display(coins, w['currency'])}, 'debts': debts,
                       'entries_total': len(entries), 'entries': entries[-limit:] if limit else entries},
            'animals': herds}
