"""What a settlement the game generates starts with (rule start-1, ADOPTED 13 December 2026).

The user, 13 December 2026: "Settlements established by the game at world generation should start with X amount of
currency and X amount of resources/tools/clothes/animals", then chose "A year in hand". Opt-in with rules.start; a
world without it starts exactly as before. Numbers live in data/start.json and are Claude's, for review.
"""
import json
from functools import lru_cache
from pathlib import Path

import materials

DATA = Path(__file__).resolve().parents[1] / 'data' / 'start.json'
HOUR = 3600


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def profile(w):
    name = (w.get('rules') or {}).get('start')
    return data()['profiles'][name] if name else None


def treasury_year(w):
    """A year of the treasury's running costs: community buildings' upkeep and the pay of guards and officials."""
    import buildings
    import land
    import money
    import production
    total = 0
    for b in w['layout']['buildings'].values():
        if b['owner'] != 'community':
            continue
        up = buildings.building(b['type'])['upkeep_per_year']
        total += sum(money.price(m, g, w['currency']) for m, g in up['materials_g'].items())
        total += production.wage(w, 'labourer', up['labour_seconds'])
    town = ((land.profile(w) or {}).get('town_jobs') or {})
    if town:
        paid = sum(1 for p in w['people'].values() if p['alive'] and p['job'] in town['paid_jobs'])
        total += paid * 365 * production.wage(w, town['paid_wage'], town['paid_hours'] * HOUR)
    return total


def craft_inputs(w, job, prof):
    """The materials a trade works through in the profile's craft days: {material: grams or pieces}."""
    import production
    import settlement_gen
    fills = prof['craft_days'] // prof['craft_fill_days']
    built = {b['type'] for b in w['layout']['buildings'].values()}
    need = {}
    shelf = False
    for proc in production.data()['processes'].values():
        if proc['job'] != job or proc['building'] not in built or not proc.get('target_g'):
            continue
        if proc.get('cooking_only') or proc.get('feasts_only'):
            continue
        shelf = True
        batches = -(-proc['target_g'] * fills // proc['output_g'])
        inputs = dict(proc.get('inputs', {}))
        if 'inputs_any' in proc:
            inputs[proc['inputs_any']['grain'][0]] = proc['input_g']
        for m, q in inputs.items():
            need[m] = need.get(m, 0) + q * batches
    if not shelf:
        tools = set(materials.data().get('items', {}))
        need = {m: q * fills for m, q in settlement_gen.CRAFT_STOCK.get(job, {}).items() if m not in tools}
    made_here = {proc.get('output') for proc in production.data()['processes'].values() if proc['job'] == job}
    return {m: q for m, q in need.items() if m not in made_here}


def lay_out(w):
    """At a world's start under start-1, before the opening ledger: fill the treasury, the trades and the poor."""
    prof = profile(w)
    if not prof:
        return
    import money
    P = __import__('people')
    jobs = P.jobs()['jobs']
    given = w['start'] = {'treasury': 0, 'craft_goods': 0, 'craft_coin': 0, 'poor_coin': 0, 'cloth_g': 0}
    coin = treasury_year(w) * prof['treasury_months'] // 12
    w['stocks']['treasury']['money'] = w['stocks']['treasury'].get('money', 0) + coin
    given['treasury'] = coin
    for hid in sorted(w['households']):
        living = [q for q in w['households'][hid]['members'] if w['people'][q]['alive']]
        if not living:
            continue
        stock = w['stocks'][hid]
        for job in sorted({w['people'][q]['job'] for q in living if jobs[w['people'][q]['job']]['work'] == 'craft'}):
            need = craft_inputs(w, job, prof)
            worth = 0
            fresh = 0
            for m, q in sorted(need.items()):
                price = money.price(m, q, w['currency'])
                worth += price
                life = (materials.data()['materials'][m].get('food') or {}).get('shelf_life_days')
                if life is not None and life < prof['craft_days']:
                    fresh += price  # would spoil on the shelf: the household holds its price in coin instead
                elif stock.get(m, 0) < q:
                    stock[m] = q
            stock['money'] = stock.get('money', 0) + worth + fresh
            given['craft_goods'] += worth
            given['craft_coin'] += worth
        if w['households'][hid].get('wealth_class') == 'poor' and stock.get('money', 0) < prof['poor_coin_farthings']:
            given['poor_coin'] += prof['poor_coin_farthings'] - stock.get('money', 0)
            stock['money'] = prof['poor_coin_farthings']
        cloth = prof['cloth_g_per_person'] * len(living)
        stock['cloth'] = stock.get('cloth', 0) + cloth
        given['cloth_g'] += cloth
