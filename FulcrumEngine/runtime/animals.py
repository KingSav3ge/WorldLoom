"""Livestock: feeding, products, breeding, ageing, herding and slaughter (rule livestock-1).

Animals are count stock (`cow`, `sheep`, `hen`, ...) so they are conserved like any
goods; each household also keeps the birth time of every animal, so ages are known.
Data: data/animals.json. Called by people.py once a day, by herders' working hours,
and by the hunger rules.
"""
import json
from functools import lru_cache
from pathlib import Path

import materials

DATA = Path(__file__).resolve().parents[1] / 'data' / 'animals.json'
DAY, HOUR = 86400, 3600


@lru_cache(maxsize=1)
def data():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    mats = materials.data()['materials']
    for key, s in d['species'].items():
        assert key in mats and mats[key]['kind'] == 'count', key
        for product in s.get('slaughter', {}):
            assert product in mats, (key, product)
    return d


def _p():
    import people
    return people


def species():
    return data()['species']


def profile(w):
    """The livestock profile a world opted into (rules.livestock), or None for livestock-1."""
    name = (w.get('rules') or {}).get('livestock')
    return data().get('profiles', {}).get(name) if name else None


def has_team(w, hid):
    """livestock-2: the household has a full team of adult oxen for the plough."""
    prof = profile(w)
    if not prof:
        return False
    herd = w.get('herds', {}).get(hid, {}).get('ox')
    return bool(herd) and len(_adults(w, herd, species()['ox'])) >= prof['ox_team']


def class_cap(w, hid, kind):
    """livestock-3 (PROPOSED 10 December 2026, Decision 5a option 1): the most of an animal a household of its wealth
    class may keep, or None where no cap applies."""
    prof = profile(w)
    caps = (prof or {}).get('class_caps')
    if not caps or hid not in w['households'] or kind not in caps:
        return None
    cap = caps[kind].get(w['households'][hid].get('wealth_class', 'modest'))
    stint = (prof.get('land_stint') or {}).get('per_10_ha', {}).get(kind)
    if stint and cap is not None:  # the user, 10 December 2026: "1+2": what the land carries, if they can afford it
        area = sum(f['area_m2'] for f in w['fields'].values() if f['household'] == hid)
        carried = area * stint // 100_000
        if carried > cap and hay_needed(w, hid) == 0:
            return carried
    return cap


def buy_team_beast(w, household):
    """livestock-2 (user, 10 December 2026: carriers bring oxen to sell): at the carrier's visit, a household that
    works a field but lacks its ox team buys one grown ox, if it has the coin and enough food put by."""
    P = _p()
    prof = profile(w)
    if not prof or w['stocks']['trader'].get('ox', 0) <= 0 or has_team(w, household):
        return False
    if not any(f['household'] == household for f in w['fields'].values()):
        return False
    cap = class_cap(w, household, 'ox')
    if cap is not None and cap < prof['ox_team']:
        return False  # livestock-3: a household of its class keeps no plough team
    if P.food_days_x10(w, household) < prof['buy_ox_when_food_days'] * 10:
        return False
    price = P._price(w, 'ox', 1)
    if w['stocks'][household].get('money', 0) < price:
        return False
    P._move(w, 'trader', household, 'ox', 1, 'bought an ox from the carrier')
    P._pay(w, household, 'trader', price, 'bought an ox from the carrier')
    herd = w['herds'].setdefault(household, {}).setdefault('ox', {'born': [], 'births_milli': 0, 'milk_until': 0,
                                                                   'underfed_days': 0})
    herd['born'].append(w['seconds'] - (species()['ox']['adult_age_days'] + 365) * DAY)
    herd['born'].sort()
    P._record(w, (P.living(w, household) or [household])[0], f'bought an ox for {P._display_money(w, price)}',
              f'livestock-2 (user rule): short of a plough team of {prof["ox_team"]}; at least '
              f'{prof["buy_ox_when_food_days"]} days of food put by (Claude\'s number)', kind='bought_ox')
    return True


def shelter_bonus(w, hid, kind):
    """livestock-2 (user, 10 December 2026, 4c option 1): shelter the household owns raises what its home may keep."""
    prof = profile(w)
    if not prof or not prof.get('shelter'):
        return 0
    owned = {b['type'] for b in w['layout']['buildings'].values() if b.get('owner') == hid}
    return sum(extra.get(kind, 0) for building, extra in prof['shelter'].items() if building in owned)


def _barns(w):
    return sum(1 for b in w['layout']['buildings'].values() if b['type'] == 'barn' and b.get('owner') == 'community')


def barn_hay_room(w):
    """livestock-2 (4d option 1): how much more hay the settlement's barns can hold for the winter."""
    prof = profile(w)
    if not prof or not prof.get('barn_hay') or not _barns(w):
        return 0
    import buildings
    cap = _barns(w) * buildings.building('barn').get('storage_g', 0) * prof['barn_hay']['fill_permille'] // 1000
    return max(0, cap - w['stocks']['commons-store'].get('hay', 0))


def barn_hay_day(w):
    """True on the settlement's hay day: the work day, in the grazing season, while the barns have room."""
    prof = profile(w)
    if not prof or not prof.get('barn_hay'):
        return False
    doy = _day_of_year(w)
    g = data()['grazing_season_days']
    return g[0] <= doy < g[1] and barn_hay_room(w) > 0


def barn_hay_hour(w, person):
    """An hour's haymaking for the barn: hay from the meadows into the steward's store, with the worker's sickle."""
    P = _p()
    hid = w['people'][person]['household']
    room = barn_hay_room(w)
    if room <= 0 or w['stocks'][hid].get('sickle', 0) < 1:
        return False
    import abilities
    want = min(room, abilities.effective(w, person, 'work', 'make_hay', materials.gather_yield('make_hay', HOUR)))
    hay = P.land_take(w, 'hay', want)
    if not hay:
        return False
    w['people'][person]['location'] = 'meadow'
    P._produce(w, 'commons-store', 'hay', hay)
    import production
    production.wear(w, hid, ['sickle'], HOUR)
    return True


def share_barn_hay(w):
    """In winter the barn's hay goes, a day at a time, to households whose grazing animals have none."""
    P = _p()
    prof = profile(w)
    if not prof or not prof.get('barn_hay') or w['stocks']['commons-store'].get('hay', 0) <= 0:
        return
    doy = _day_of_year(w)
    g = data()['grazing_season_days']
    if g[0] <= doy < g[1]:
        return
    given = helped = 0
    for hid in sorted(w['herds']):
        if hid not in w['households']:
            continue
        want = sum(species()[k].get('hay_g_per_day', 0) * len(h['born']) for k, h in w['herds'][hid].items())
        short = min(want - w['stocks'][hid].get('hay', 0), w['stocks']['commons-store'].get('hay', 0))
        if short > 0:
            P._move(w, 'commons-store', hid, 'hay', short, "a day's hay from the barn")
            given += short
            helped += 1
    if helped:
        w['barn_hay_given'] = w.get('barn_hay_given', 0) + given
        if doy % 30 == 0:
            P._record(w, w.get('governance', {}).get('leader'), f'shared barn hay with {helped} households',
                      "livestock-2 (user rule): the settlement's barn feeds animals whose owners ran out of hay",
                      kind='barn_hay_shared')


def _born(w, hid, kind, herd):
    """One animal born. Under livestock-2 a share of calves are bulls, which join the household's oxen."""
    P = _p()
    prof = profile(w)
    if prof and kind == 'cow':
        herd['bulls_milli'] = herd.get('bulls_milli', 0) + prof['bull_calves_permille']
        if herd['bulls_milli'] >= 1000:
            herd['bulls_milli'] -= 1000
            oxen = w['herds'][hid].setdefault('ox', {'born': [], 'births_milli': 0, 'milk_until': 0, 'underfed_days': 0})
            P._produce(w, hid, 'ox', 1)
            oxen['born'].append(w['seconds'])
            return
    P._produce(w, hid, kind, 1)
    herd['born'].append(w['seconds'])


def build(w, cast):
    """Record the birth times of the cast's starting animals (spread over their ages)."""
    w['herds'] = {}
    for hid in w['households']:
        for kind, spec in species().items():
            n = w['stocks'][hid].get(kind, 0)
            if n:
                ages = [spec['adult_age_days'] + (i * 397) % max(1, spec['life_days'] // 2 - spec['adult_age_days'])
                        for i in range(n)]
                w['herds'].setdefault(hid, {})[kind] = {'born': sorted(-a * DAY for a in ages), 'births_milli': 0,
                                                        'milk_until': 0, 'underfed_days': 0}
    w['pasture_m2'] = cast.get('pasture_m2', 0)


def _day_of_year(w):
    return (w['seconds'] // DAY) % 365


def _adults(w, herd, spec):
    return [b for b in herd['born'] if w['seconds'] - b >= spec['adult_age_days'] * DAY]


def day(w):
    """One day of every household's livestock."""
    P = _p()
    share_barn_hay(w)
    doy = _day_of_year(w)
    grazing = data()['grazing_season_days'][0] <= doy < data()['grazing_season_days'][1]
    demand = sum(species()[k]['pasture_m2_per_head'] * len(h['born'])
                 for herds in w['herds'].values() for k, h in herds.items())
    pasture_fraction = min(100, w.get('pasture_m2', 0) * 100 // demand) if demand else 100
    for hid, herds in w['herds'].items():
        import plots
        if hid not in w['households'] and hid not in plots.farm_accounts(w):
            continue
        stock = w['stocks'][hid]
        care_needed = sum(species()[k]['care_seconds_per_head_per_day'] * len(h['born']) for k, h in herds.items())
        free = sum(2 * HOUR for p in P._able(w, hid)) if hid in w['households'] and plots.free_animal_care(w) else 0
        care_given = w['care_today'].get(hid, 0) + free
        care = min(100, care_given * 100 // care_needed) if care_needed else 100
        for kind, herd in list(herds.items()):
            spec = species()[kind]
            heads = len(herd['born'])
            if not heads:
                continue
            fed = 100
            if grazing and spec['pasture_m2_per_head']:
                fed = pasture_fraction
            elif spec.get('hay_g_per_day'):
                want = spec['hay_g_per_day'] * heads
                have = min(stock.get('hay', 0), want)
                if have:
                    P._consume(w, hid, 'hay', have)
                fed = have * 100 // want
            elif spec.get('scraps_g_per_day'):
                want = spec['scraps_g_per_day'] * heads
                have = min(w['stocks'].get('area:woods', {}).get('forage', 0), want)
                if have:
                    P._consume(w, 'area:woods', 'forage', have)
                for food in ('forage', 'cabbage', 'turnips', 'oats', 'barley', 'rye', 'pulses'):  # scraps, roots, grain
                    if have >= want:
                        break
                    take = min(stock.get(food, 0), (want - have) // 2)
                    if take:
                        P._consume(w, hid, food, take)
                        have += take * 2
                fed = min(100, have * 100 // want)
            if spec.get('grain_g_per_day'):
                want = spec['grain_g_per_day'] * heads
                got = 0
                for grain in ('oats', 'barley', 'rye', 'wheat'):
                    take = min(stock.get(grain, 0), want - got)
                    if take:
                        P._consume(w, hid, grain, take)
                        got += take
                fed = min(fed, got * 100 // want if want else 100)
            herd['underfed_days'] = herd['underfed_days'] + 1 if fed < 50 else 0
            output = min(fed, care)
            adults = _adults(w, herd, spec)
            females = len(adults) if kind not in ('ox', 'horse') else 0
            if kind == 'sheep' or kind == 'goat' or kind == 'pig':
                females = (len(adults) + 1) // 2
            if output >= 50:
                if spec.get('milk_ml_per_day') and w['seconds'] < herd['milk_until']:
                    milk = spec['milk_ml_per_day'] * females * output // 100
                    if milk:
                        P._produce(w, hid, 'milk', milk)
                        w['produced_animal']['milk'] = w['produced_animal'].get('milk', 0) + milk
                if spec.get('eggs_g_per_day'):
                    eggs = spec['eggs_g_per_day'] * len(adults) * output // 100
                    if eggs:
                        P._produce(w, hid, 'eggs', eggs)
                        w['produced_animal']['eggs'] = w['produced_animal'].get('eggs', 0) + eggs
                if spec.get('wool_g_per_year') and doy == spec['shearing_day']:
                    wool = spec['wool_g_per_year'] * len(adults)
                    if wool:
                        P._produce(w, hid, 'wool', wool)
                        w['produced_animal']['wool'] = w['produced_animal'].get('wool', 0) + wool
                        P._record(w, (P.living(w, hid) or [hid])[0], f'sheared {len(adults)} sheep', 'livestock-1: shearing day', kind='sheared')
                if spec.get('births_per_female_per_year_x100') and females:
                    herd['births_milli'] += females * spec['births_per_female_per_year_x100'] * 10 // 365
                    while herd['births_milli'] >= 1000:
                        herd['births_milli'] -= 1000
                        _born(w, hid, kind, herd)
                        if spec.get('milk_days_after_birth'):
                            herd['milk_until'] = max(herd['milk_until'], w['seconds'] + spec['milk_days_after_birth'] * DAY)
            # Old age, and starvation after 10 underfed days (one animal at a time).
            old = [b for b in herd['born'] if w['seconds'] - b >= spec['life_days'] * DAY]
            if herd['underfed_days'] >= 10 and herd['born']:
                old.append(herd['born'][0])
                herd['underfed_days'] = 0
            for b in old[:2]:
                herd['born'].remove(b)
                P._consume(w, hid, kind, 1)
                P._record(w, P.living(w, hid)[0] if P.living(w, hid) else hid, f'lost a {kind}',
                          'livestock-1: ' + ('old age' if w['seconds'] - b >= spec['life_days'] * DAY else 'underfed'), kind='lost_animal')
    w['care_today'] = {}
    if data()['slaughter_season_days'][0] <= doy < data()['slaughter_season_days'][1]:
        for hid in list(w['herds']):
            cull(w, hid)
    elif doy % 30 == 0:
        for hid in list(w['herds']):
            cull(w, hid, small_only=True)


def slaughter(w, hid, kind, why, youngest=False):
    """Kill one animal (the oldest, or the youngest) for its meat, hide and tallow."""
    P = _p()
    herd = w['herds'][hid][kind]
    if not herd['born']:
        return False
    herd['born'].remove(max(herd['born']) if youngest else herd['born'][0])
    P._consume(w, hid, kind, 1)
    for product, grams in species()[kind].get('slaughter', {}).items():
        P._produce(w, hid, product, grams)
        w['produced_animal'][product] = w['produced_animal'].get(product, 0) + grams
    P._record(w, P.living(w, hid)[0] if P.living(w, hid) else hid, f'slaughtered a {kind}', why, kind='slaughtered')
    return True


def cull(w, hid, small_only=False):
    """Slaughter season: cull adults above the household's herd target (small stock monthly too)."""
    for kind, herd in w['herds'].get(hid, {}).items():
        spec = species()[kind]
        if small_only and kind not in ('hen', 'pig', 'goat'):
            continue
        import plots
        own = plots.herd_target(w, hid, kind)
        target = own if own is not None else spec.get('herd_target')
        prof = profile(w)
        cap = class_cap(w, hid, kind)
        if cap is not None:  # livestock-3 (proposed): what a household of its class may keep
            target = min(target, cap) if target is not None else cap
        if prof and kind == 'ox':  # livestock-2: the team is kept; young bulls beyond it go to slaughter
            adults = len(_adults(w, herd, spec))
            keep = max(prof['ox_team'], adults) if adults >= prof['ox_team'] else len(herd['born'])
            excess = len(herd['born']) - (min(keep, cap) if cap is not None else keep)
            for _ in range(max(0, excess)):
                slaughter(w, hid, kind, f'livestock-2: a young bull beyond the team of {prof["ox_team"]}', youngest=True)
            continue
        excess = len(herd['born']) - target if target is not None and (target or cap is not None) else 0
        for _ in range(max(0, excess)):
            slaughter(w, hid, kind, f'livestock-1: above the herd target of {target}'
                      + (f' (livestock-3: a {w["households"][hid].get("wealth_class", "modest")} household keeps '
                         f'up to {cap})' if cap is not None and cap == target else ''))


def slaughter_for_food(w, hid):
    """In hunger, slaughter one animal: the one giving the most meat that isn't the last breeder."""
    best = None
    for kind, herd in w['herds'].get(hid, {}).items():
        meat = species()[kind].get('slaughter', {}).get('fresh_meat', 0)
        if len(herd['born']) >= 2 and meat and (best is None or meat > best[1]):
            best = (kind, meat)
    return bool(best) and slaughter(w, hid, best[0], 'livestock-1: hunger; one animal killed to eat')


def hay_needed(w, hid):
    winter_days = 365 - (data()['grazing_season_days'][1] - data()['grazing_season_days'][0])
    need = sum(species()[k].get('hay_g_per_day', 0) * len(h['born']) for k, h in w['herds'].get(hid, {}).items()) * winter_days
    return max(0, need - w['stocks'][hid].get('hay', 0))


def make_hay_hour(w, person):
    """Any household with grazing animals makes hay in summer when it needs it."""
    P = _p()
    hid = w['people'][person]['household']
    doy = _day_of_year(w)
    if not (data()['grazing_season_days'][0] <= doy < data()['grazing_season_days'][1]):
        return False
    if hay_needed(w, hid) <= 0 or w['stocks'][hid].get('sickle', 0) < 1:
        return False
    w['people'][person]['location'] = 'meadow'
    import abilities
    hay = P.land_take(w, 'hay', abilities.effective(w, person, 'work', 'make_hay', materials.gather_yield('make_hay', HOUR)))
    if not hay:
        return False
    P._produce(w, hid, 'hay', hay)
    import production
    production.wear(w, hid, ['sickle'], HOUR)
    return True


def herder_hour(w, person):
    """A herder's hour: make hay in the grazing season when winter hay is short, otherwise tend animals."""
    P = _p()
    p = w['people'][person]
    hid = p['household']
    doy = _day_of_year(w)
    grazing = data()['grazing_season_days'][0] <= doy < data()['grazing_season_days'][1]
    herds = w['herds'].get(hid, {})
    winter_days = 365 - (data()['grazing_season_days'][1] - data()['grazing_season_days'][0])
    hay_need = sum(species()[k].get('hay_g_per_day', 0) * len(h['born']) for k, h in herds.items()) * winter_days
    if grazing and w['stocks'][hid].get('hay', 0) < hay_need and w['stocks'][hid].get('sickle', 0) >= 1 and doy % 2 == 0:
        p['location'] = 'meadow'
        import abilities
        hay = P.land_take(w, 'hay', abilities.effective(w, person, 'work', 'make_hay', materials.gather_yield('make_hay', HOUR)))
        if hay:
            P._produce(w, hid, 'hay', hay)
        import production
        production.wear(w, hid, ['sickle'], HOUR)
        return True
    if not herds:
        return False
    p['location'] = 'pasture'
    import abilities
    w['care_today'][hid] = w['care_today'].get(hid, 0) + abilities.effective(w, person, 'work', 'herder', HOUR)
    return True


def validate(w):
    for hid, herds in w.get('herds', {}).items():
        for kind, herd in herds.items():
            assert len(herd['born']) == w['stocks'][hid].get(kind, 0), (hid, kind)
