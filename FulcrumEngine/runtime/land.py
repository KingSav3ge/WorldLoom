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
              f'land-1 (user rule): a {w["households"][hid].get("wealth_class", "modest")} household holds '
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
        made = holding(w, hid, prof['holding_m2'].get(cls, prof['holding_m2']['modest']), crop, start=True)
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


def new_household(w, hid, crop):
    """A new household (a wedding, or movers) takes up a cottager's holding while land within reach allows."""
    prof = profile(w)
    if not prof:
        return False
    if _left(w) is not None and _left(w) <= 0:
        return True
    holding(w, hid, prof['new_household_m2'], crop)
    w.pop('_fields_by', None)
    return True


def day(w):
    """After the harvest, each household's fields turn over: winter to spring, spring to fallow, fallow to winter."""
    prof = profile(w)
    if not prof or _doy(w['seconds']) != prof['rotate_day']:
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
