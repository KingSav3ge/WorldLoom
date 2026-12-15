"""Realistic land (rule land-1, ADOPTED 10 December 2026): holdings by class, three fields, and one grain
harvest a year at 1.5 times real yields.

The user chose realistic land as its own step on 10 December 2026, then Decision 6 options 6a-1, 6b-1 and 6c-2
("1 / 1 / 2"). Opt-in with rules.land; a world without it keeps play-scale fields exactly as before. Numbers live
in data/land.json and are Claude's, for review.
"""
import json
from functools import lru_cache
from pathlib import Path

import materials

DATA = Path(__file__).resolve().parents[1] / 'data' / 'land.json'
DAY = 86400


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def _p():
    import people
    return people


def profile(w):
    name = (w.get('rules') or {}).get('land')
    return data()['profiles'][name] if name else None


def _doy(seconds):
    return (seconds // DAY) % 365


def plan(w, f):
    """The crop plan for a field: real growing time, yield and labour under land-1, else the play-scale plan."""
    prof = profile(w)
    if not prof:
        return materials.crop_plan(f['crop'], f['area_m2'])
    p = materials.crop_plan(f['crop'], f['area_m2'], play=False)
    p['harvest_g'] = p['harvest_g'] * prof.get('yield_permille', 1000) // 1000
    p['seed_harvest_g'] = p['seed_harvest_g'] * prof.get('yield_permille', 1000) // 1000
    hours = prof['labour_hours_per_ha']
    p['labour_seconds'] = {k: hours[k] * 3600 * f['area_m2'] // 10_000 for k in ('sow', 'tend', 'harvest')}
    return p


def _season(f):
    return f.get('season', 'garden')


def can_sow(w, f):
    """Under land-1 a field is sown only in its season's sowing days; fallow is never sown."""
    prof = profile(w)
    if not prof:
        return True
    season = _season(f)
    if season == 'fallow':
        return False
    lo, hi = prof['sow_days'][season]
    return lo <= _doy(w['seconds']) <= hi


def grow_seconds(w, f, p):
    """Grain ripens on its season's harvest day; garden crops take their real growing time."""
    prof = profile(w)
    if not prof:
        return p['grow_seconds']
    season = _season(f)
    if season in prof['harvest_day']:
        days = (prof['harvest_day'][season] - _doy(w['seconds'])) % 365
        return max(1, days) * DAY
    return p['grow_seconds']


def _field(w, hid, key, area, crop, season, p_state='empty', sown_at=0):
    f = {'household': hid, 'area_m2': area, 'crop': crop, 'state': p_state, 'season': season, 'sown_at': sown_at,
         'grow_seconds': 0, 'tended': 0, 'harvest_worked': 0, 'sow_worked': 0}
    p = plan(w, f)
    f.update(grow_seconds=p['grow_seconds'], tend_needed=p['labour_seconds']['tend'],
             harvest_needed=p['labour_seconds']['harvest'], sow_needed=p['labour_seconds']['sow'])
    w['fields'][key] = f
    return f


def _crops(prof, crop):
    winter = crop if crop in prof['crops']['winter'] else prof['crops']['winter'][0]
    spring = crop if crop in prof['crops']['spring'] else prof['crops']['spring'][0]
    return winter, spring


def feeding_area(w, members, crop):
    """land-2 (user rule, 11 December 2026): the land whose grain, after seed, feeds these people for a year with
    the surplus set in the data when fully tended; 0 when the profile has no such floor."""
    prof = profile(w)
    spec = (prof or {}).get('feed_household')
    if not spec:
        return 0
    need = sum(materials.daily_need(w['people'][q]['need']) for q in members) * 365
    need = need * (1000 + spec['surplus_permille']) // 1000
    shares = prof['fields']
    total = sum(s for _, s in shares)
    ref = 10_000 * total  # a reference holding with one hectare per share
    winter, spring = _crops(prof, crop)
    net = 0
    for season, share in shares:
        if season == 'fallow':
            continue
        c = winter if season == 'winter' else spring
        p = plan(w, {'crop': c, 'area_m2': 10_000 * share})
        net += materials.kcal(c, max(0, p['harvest_g'] - p['seed_g']))
    return -(-need * ref // net) if net > 0 else 0


def _left(w):
    return w.setdefault('land_holdings', {}).get('arable_left_m2')


def holding(w, hid, area, crop, *, start=False):
    """Lay out a household's holding as three fields (winter, spring, fallow). At the start of a world the
    winter field is already sown and the household holds its grain until the first harvest."""
    P = _p()
    prof = profile(w)
    left = _left(w)
    if left is not None:
        area = min(area, left)
        w['land_holdings']['arable_left_m2'] = left - area
    shares = prof['fields']
    total = sum(s for _, s in shares)
    winter, spring = _crops(prof, crop)
    made = []
    n = len([k for k in w['fields'] if w['fields'][k]['household'] == hid])
    for i, (season, share) in enumerate(shares):
        part = area * share // total if i < len(shares) - 1 else area - sum(f['area_m2'] for f in made)
        if part <= 0:
            continue
        n += 1
        key = f'{hid}:field{n}'
        if season == 'fallow':
            f = _field(w, hid, key, part, spring, 'fallow', 'fallow')
        elif season == 'winter' and start:
            year0 = (w['seconds'] // (365 * DAY)) * 365 * DAY
            sown = year0 - ((365 - prof['sow_days']['winter'][0]) % 365) * DAY
            f = _field(w, hid, key, part, winter, 'winter', 'growing', sown_at=sown)
            f['grow_seconds'] = max(DAY, year0 + prof['harvest_day']['winter'] * DAY - sown)
            f['tended'] = f['tend_needed'] * max(0, w['seconds'] - sown) // f['grow_seconds']
        else:
            f = _field(w, hid, key, part, winter if season == 'winter' else spring, season)
        made.append(f)
    w['land_holdings'].setdefault('held_m2', {})[hid] = sum(f['area_m2'] for f in made)
    fallow = sum(f['area_m2'] for f in made if f['state'] == 'fallow')
    w['pasture_m2'] = w.get('pasture_m2', 0) + fallow
    P._record(w, (w['households'][hid]['members'] or [hid])[0] if hid in w['households'] else hid,
              f'holds {sum(f["area_m2"] for f in made) / 10_000:g} ha in three fields',
              f'{(w.get("rules") or {}).get("land")} (user rule): a {w["households"][hid].get("wealth_class", "modest")} household holds '
              f'{area / 10_000:g} ha; winter {winter}, spring {spring}, a third fallow', kind='holding')
    return made


def lay_out(w, cast):
    """At a world's start under land-1: farming households get holdings by class in place of play-scale grain
    fields; others keep only their garden beds. Farming households are topped up with their grain until harvest."""
    prof = profile(w)
    if not prof:
        return
    P = _p()
    w['land_holdings'] = {'arable_left_m2': (cast.get('site') or {}).get('arable_m2'), 'held_m2': {}}
    gardens = {k: f for k, f in w['fields'].items() if f['crop'] not in prof['crops']['winter'] + prof['crops']['spring']}
    grain = {k: f for k, f in w['fields'].items() if k not in gardens}
    for k, f in grain.items():
        if f['household'] in w['households']:
            del w['fields'][k]  # a household's play-scale grain field gives way to its holding
            continue
        # a settlement farm's fields (plots-1) keep their size and take turns in the three fields
        n = sorted(k2 for k2, f2 in grain.items() if f2['household'] == f['household']).index(k)
        season = [s_ for s_, _ in prof['fields']][n % len(prof['fields'])]
        winter, spring = _crops(prof, f['crop'])
        f.update(season=season, tended=0, harvest_worked=0, sow_worked=0)
        if season == 'fallow':
            f.update(state='fallow', crop=spring)
            w['pasture_m2'] = w.get('pasture_m2', 0) + f['area_m2']
        elif season == 'winter':
            sown = -((365 - prof['sow_days']['winter'][0]) % 365) * DAY
            f.update(state='growing', crop=winter, sown_at=sown,
                     grow_seconds=prof['harvest_day']['winter'] * DAY - sown)
        else:
            f.update(state='empty', crop=spring)
        p = plan(w, f)
        f.update(tend_needed=p['labour_seconds']['tend'], harvest_needed=p['labour_seconds']['harvest'],
                 sow_needed=p['labour_seconds']['sow'])
    for k, f in gardens.items():
        f['season'] = 'garden'
        p = plan(w, f)
        f.update(tend_needed=p['labour_seconds']['tend'], harvest_needed=p['labour_seconds']['harvest'],
                 sow_needed=p['labour_seconds']['sow'], tended=min(f['tended'], p['labour_seconds']['tend']))
        if f['state'] == 'growing' and not can_sow(w, f):
            f['state'] = 'empty'  # nothing grows in a winter garden
    w.pop('_fields_by', None)
    for hid in sorted(w['households']):
        members = [q for q in w['households'][hid]['members']]
        if not any(w['people'][q]['job'] == 'farmer' for q in members):
            continue
        crop = (cast['households'].get(hid) or {}).get('crop', 'barley')
        cls = w['households'][hid].get('wealth_class', 'modest')
        area = max(prof['holding_m2'].get(cls, prof['holding_m2']['modest']), feeding_area(w, members, crop))
        made = holding(w, hid, area, crop, start=True)
        need = sum(materials.daily_need(w['people'][q]['need']) for q in members)
        winter, _ = _crops(prof, crop)
        days = (prof['harvest_day']['winter'] - _doy(w['seconds'])) % 365 + prof['start_food_days_after_harvest']
        have = P.food_kcal(w, hid)
        short = need * days - have
        if short > 0:  # last year's crop, already in the store (starting stock, before the opening ledger)
            stock = w['stocks'][hid]
            stock[winter] = stock.get(winter, 0) + materials.grams_for_kcal(winter, short)
        seeds = w['stocks'].setdefault('seed:' + hid, {})
        for f in made:  # seed put by for the spring sowing
            if f['season'] == 'spring':
                p = plan(w, f)
                seeds[p['seed']] = max(seeds.get(p['seed'], 0), p['seed_g'])
    w.pop('_fields_by', None)
    _town_jobs(w, prof)


def _spread(shares, n):
    """The n-th pick (from 0) among weighted kinds, spread evenly in proportion (no chance involved)."""
    kinds = sorted(shares)
    total = sum(shares.values())
    counts = dict.fromkeys(kinds, 0)
    pick = None
    for i in range(n + 1):
        pick = max(kinds, key=lambda k: (shares[k] * (i + 1) - counts[k] * total, shares[k], k))
        counts[pick] += 1
    return pick


def _town_jobs(w, prof):
    """land-3 (the user, 13 December 2026): farming households the land within reach cannot hold take up a
    craft with its workshop, stay labourers who hire out, or serve as guards and officials."""
    spec = prof.get('town_jobs')
    if not spec:
        return
    import settlement_gen
    P = _p()
    held = w['land_holdings']['held_m2']
    workshop_of = {job: b for b, job in sorted(settlement_gen.CRAFT_BUILDINGS.items(), reverse=True)}
    town = w['town'] = {'counts': {}, 'workshops': 0}
    n = crafts = 0
    for hid in sorted(w['households']):
        if held.get(hid, 0) > 0:
            continue
        able = [q for q in w['households'][hid]['members']
                if w['people'][q]['alive'] and w['people'][q]['job'] == 'farmer' and 18 <= w['people'][q]['age'] < 60]
        if not able:
            continue
        kind = _spread(spec['shares_permille'], n)
        n += 1
        if kind == 'labour':
            town['counts']['labour'] = town['counts'].get('labour', 0) + 1
            continue
        person = w['people'][able[0]]
        if kind == 'craft':
            job = _spread(spec['trades'], crafts)
            crafts += 1
            stock = w['stocks'][hid]  # starting stock, before the opening ledger
            for m, q in settlement_gen.CRAFT_STOCK[job].items():
                stock[m] = stock.get(m, 0) + q
            for tool in settlement_gen.TOOLS[job]:
                stock[tool] = max(stock.get(tool, 0), 1)
            done = town['counts'].get(job, 0)
            if done % spec['households_per_workshop'] == 0:
                town['workshops'] += 1
                w['layout']['buildings'][f'town{town["workshops"]}'] = {
                    'type': workshop_of[job], 'owner': hid, 'condition': 100}
            person['need'] = 'adult_heavy' if job in ('smith', 'collier', 'quarryman', 'mason', 'miller') else 'adult'
        else:
            job = spec['guard_job'] if kind == 'guard' else spec['official_job']
        person['job'] = job
        town['counts'][job] = town['counts'].get(job, 0) + 1
        P._record(w, able[0], f'took up work as a {P.jobs()["jobs"][job]["label"]}',
                  f'{(w.get("rules") or {}).get("land")} (user rule): the land within reach holds no more farming '
                  f'households, so this one lives by a town job', kind='town_job')


def _review_officers(w, prof):
    """land-3 (the user, 13 December 2026): at each year's start the settlement keeps only as many guards and
    officials as last year's town due and market tax would pay for a year; the rest stand down to day labour, and
    landless labourers are taken on when income allows more."""
    spec = prof.get('town_jobs') or {}
    rule = spec.get('officers_by_income')
    town = w.get('town')
    if not rule or town is None or w['seconds'] <= 0 or _doy(w['seconds']) != rule['review_day']:
        return
    year = w['seconds'] // (365 * DAY)
    income = town.get('income', {}).get(str(year - 1))
    if income is None:
        return  # no town taxes are collected here: nothing to count
    import production
    P = _p()
    wage = production.wage(w, spec['paid_wage'], spec['paid_hours'] * 3600) * 365
    can = income // wage if wage else 0
    serving = sorted(pid for pid, p in w['people'].items() if p['alive'] and p['job'] in spec['paid_jobs'])
    why = (f'{(w.get("rules") or {}).get("land")} (user rule): last year\'s town due and market tax, '
           f'{P._display_money(w, income)}, pay {can} guards and officials for a year')
    for pid in serving[can:]:
        w['people'][pid]['job'] = 'farmer'
        P._record(w, pid, 'stood down from office to day labour', why, kind='office_ended')
    held = w.get('land_holdings', {}).get('held_m2', {})
    spare = sorted(pid for pid, p in w['people'].items()
                   if p['alive'] and p['job'] == 'farmer' and 18 <= p['age'] < 60 and p['health'] == 'well'
                   and held.get(p['household'], 0) <= 0 and pid not in w['away'])
    guards = sum(1 for pid in serving[:can] if w['people'][pid]['job'] == spec['guard_job'])
    for i, pid in enumerate(spare[:max(0, can - len(serving))]):
        n = len(serving) + i
        job = spec['guard_job'] if guards * 2 <= n else spec['official_job']
        guards += job == spec['guard_job']
        w['people'][pid]['job'] = job
        P._record(w, pid, f'took office as a {P.jobs()["jobs"][job]["label"]}', why, kind='office_begun')
    town['officers_allowed'] = can


def _pay_offices(w, prof):
    """land-3: guards and officials draw their day wage from the treasury, as far as it holds coin."""
    spec = prof.get('town_jobs')
    if not spec or 'town' not in w:
        return
    import production
    P = _p()
    wage = production.wage(w, spec['paid_wage'], spec['paid_hours'] * 3600)
    for pid in sorted(w['people']):
        p = w['people'][pid]
        if not p['alive'] or p['job'] not in spec['paid_jobs'] or p['health'] != 'well' or pid in w['away']:
            continue
        pay = min(wage, w['stocks']['treasury'].get('money', 0))
        if pay <= 0:
            w['town']['unpaid_days'] = w['town'].get('unpaid_days', 0) + 1
            continue
        P._pay(w, 'treasury', p['household'], pay, 'wage of office')
        w['town']['paid'] = w['town'].get('paid', 0) + pay


def new_household(w, hid, crop):
    """A new household (a wedding, or movers) takes up a cottager's holding while land within reach allows."""
    prof = profile(w)
    if not prof:
        return False
    if _left(w) is not None and _left(w) <= 0:
        return True
    members = w['households'][hid]['members'] if hid in w['households'] else []
    holding(w, hid, max(prof['new_household_m2'], feeding_area(w, members, crop)), crop)
    w.pop('_fields_by', None)
    return True


def day(w):
    """After the harvest, each household's fields turn over: winter to spring, spring to fallow, fallow to winter."""
    prof = profile(w)
    if not prof:
        return
    _review_officers(w, prof)
    _pay_offices(w, prof)
    if _doy(w['seconds']) != prof['rotate_day']:
        return
    turn = {'winter': 'spring', 'spring': 'fallow', 'fallow': 'winter'}
    for f in w['fields'].values():
        season = f.get('season')
        if season not in turn or f['state'] in ('growing', 'ripe'):
            continue
        new = turn[season]
        winter, spring = _crops(prof, f['crop'])
        if season == 'fallow':
            w['pasture_m2'] = max(0, w.get('pasture_m2', 0) - f['area_m2'])
        f['season'] = new
        if new == 'fallow':
            f['state'] = 'fallow'
            w['pasture_m2'] = w.get('pasture_m2', 0) + f['area_m2']
        else:
            f['state'] = 'empty'
            f['crop'] = f.get('winter_crop', winter) if new == 'winter' else f.get('spring_crop', spring)
        f.update(sow_worked=0, tended=0, harvest_worked=0, seed_ready=False)
        p = plan(w, f)
        f.update(tend_needed=p['labour_seconds']['tend'], harvest_needed=p['labour_seconds']['harvest'],
                 sow_needed=p['labour_seconds']['sow'])
