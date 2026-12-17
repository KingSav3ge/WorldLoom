"""Beggars, alms, soup kitchens and poor houses (rule poor-1, ADOPTED 13 December 2026).

The user, 13 December 2026: "Poor that don't fall under other categories can become *Beggers* to generate farthlings
to buy some food, others may give them food/farthlings and the settlements can operate poor houses / soup kitchens";
then "Givers by generosity", and for the kitchens "D but services vary by means". Opt-in with rules.poor; a world
without it is unchanged. Numbers live in data/poor.json and are Claude's, for review. Nothing here uses chance: who
gives to whom follows generosity, pride and liking.
"""
import json
from functools import lru_cache
from pathlib import Path

import materials

DATA = Path(__file__).resolve().parents[1] / 'data' / 'poor.json'
DAY = 86400


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def profile(w):
    name = (w.get('rules') or {}).get('poor')
    return data()['profiles'][name] if name else None


def _p():
    import people
    return people


def _state(w):
    return w.setdefault('poor', {'gave': {}, 'workless': {}, 'house': {}, 'budget': 0, 'spent': 0, 'month': -1,
                                 'stats': {}})


def _stat(w, key, n=1):
    s = _state(w)['stats']
    s[key] = s.get(key, 0) + n


def _worked(w, household):
    """Whether any member was hired yesterday or is in service (the hiring call resets hires each morning)."""
    lab = w.get('labour') or {}
    members = set(w['households'][household]['members'])
    return bool(members & set(lab.get('hires', {}))) or bool(members & set(lab.get('servants', {})))


def beggars(w, spec):
    """{household: the member who begs}: short of food, without work, and not too proud."""
    P = _p()
    out = {}
    housed = (w.get('labour') or {}).get('almshouse', {})
    for hid in sorted(w['households']):
        living = P.living(w, hid)
        if not living or hid in housed or P.food_days_x10(w, hid) >= spec['below_food_days'] * 10 or _worked(w, hid):
            continue
        able = [q for q in living if w['people'][q]['age'] >= spec['min_age'] and q not in w['away']
                and w['people'][q]['traits']['pride'] <= spec['max_pride']]
        if able:
            out[hid] = min(able, key=lambda q: (w['people'][q]['traits']['pride'], q))
    return out


def beg(w, spec):
    """One day's begging: every generous household that has not given this week gives to one beggar."""
    P = _p()
    import labour
    asking = beggars(w, spec)
    if not asking:
        return
    st = _state(w)
    today = w['seconds'] // DAY
    got = dict.fromkeys(asking, 0)
    bread = materials.daily_need('adult')
    for giver in sorted(w['households']):
        if giver in asking or today - st['gave'].get(giver, -10 ** 6) < spec['giver_every_days']:
            continue
        kind = [q for q in P.living(w, giver) if w['people'][q]['traits']['generosity'] >= spec['giver_min_generosity']]
        if not kind or P.food_days_x10(w, giver) <= spec['giver_min_food_days'] * 10:
            continue
        hand = max(kind, key=lambda q: (w['people'][q]['traits']['generosity'], q))
        to = min(asking, key=lambda h: (-w['affinity'][hand].get(asking[h], 0), got[h], h))
        if w['stocks'][giver].get('money', 0) >= spec['gift_farthings']:
            P._pay(w, giver, to, spec['gift_farthings'], 'alms to a beggar')
            _stat(w, 'alms_coin', spec['gift_farthings'])
        else:
            labour._give_keeping_food(w, giver, to, bread, 'bread given to a beggar')
            _stat(w, 'alms_bread')
        got[to] += 1
        st['gave'][giver] = today
        beggar = asking[to]
        w['affinity'][beggar][hand] = min(100, w['affinity'][beggar].get(hand, 0) + spec['affinity_gain'])
    for hid, n in sorted(got.items()):
        person = w['people'][asking[hid]]
        person['location'] = 'market_place'
        _stat(w, 'beggar_days')
        if n:
            P._record(w, asking[hid], f'begged and was given alms by {n} household{"s" if n != 1 else ""}',
                      f'poor-1 (user rule): under {spec["below_food_days"]} days of food and no work; generous '
                      f'households with plenty give a farthing or a day\'s bread once a week', kind='begged')


def means(w, spec):
    """The service this settlement can afford, or None: by treasury coin for each living household."""
    P = _p()
    built = {b['type'] for b in w['layout'].get('buildings', {}).values()}
    if not built & set(spec['needs_any_building']):
        return None
    households = sum(1 for h in w['households'] if P.living(w, h))
    if not households:
        return None
    per = w['stocks']['treasury'].get('money', 0) // households
    for tier in spec['means']:
        if per >= tier['min_treasury_farthings_per_household']:
            return tier
    return None


def _treasury_feeds(w, household, kcal, why):
    """The treasury buys food at published prices from households with plenty, within the month's budget."""
    P = _p()
    st = _state(w)
    got = 0
    for seller in sorted((h for h in w['households'] if h != household and P.living(w, h) and P.food_days_x10(w, h) > 400),
                         key=lambda h: (-P.food_days_x10(w, h), h)):
        if got >= kcal or st['spent'] >= st['budget']:
            break
        before = w['stocks']['treasury'].get('money', 0)
        got += P._buy_food(w, 'treasury', seller, kcal - got, why='the treasury buys food for the poor')
        st['spent'] += before - w['stocks']['treasury'].get('money', 0)
    if got:
        P._give_food(w, 'treasury', household, got, why)
    return got


def kitchen(w, spec):
    """The soup kitchen and the poor house, as the settlement's means allow."""
    P = _p()
    import labour
    st = _state(w)
    month = (w['seconds'] // DAY) // 30
    if st['month'] != month:
        st.update(month=month, spent=0,
                  budget=w['stocks']['treasury'].get('money', 0) * spec['month_spend_permille_of_treasury'] // 1000)
    for hid in list(st['house']):  # a poor-house family leaves when one of its members is hired, or it is gone
        if not P.living(w, hid) or _worked(w, hid):
            del st['house'][hid]
            w['labour']['almshouse'].pop(hid, None)
            if P.living(w, hid):
                P._record(w, P.living(w, hid)[0], 'left the poor house', 'poor-1 (user rule): a member has work again',
                          kind='left_poor_house')
    tier = means(w, spec)
    short = spec['below_food_days'] * 10
    for hid in sorted(w['households']):
        living = P.living(w, hid)
        if not living:
            st['workless'].pop(hid, None)
            continue
        hungry = P.food_days_x10(w, hid) < 50
        st['workless'][hid] = st['workless'].get(hid, 0) + 1 if hungry and not _worked(w, hid) else 0
        if tier is None:
            continue
        if hid in st['house']:
            want = spec['poor_house_supply_days'] * P.daily_need(w, hid) - P.food_kcal(w, hid)
            if want > 0 and _treasury_feeds(w, hid, want, 'food for the poor house'):
                _stat(w, 'poor_house_supplies')
            continue
        if (tier['poor_house'] and w.get('labour') is not None and hid not in w['labour'].get('almshouse', {})
                and st['workless'][hid] >= spec['poor_house_after_workless_days']):
            care = labour.profile(w)['care'] if labour.profile(w) else None
            if care and labour._enter_almshouse(w, hid, care):
                st['house'][hid] = w['seconds'] // DAY
                _stat(w, 'poor_house_entries')
                P._record(w, living[0], 'went to the poor house',
                          f'poor-1 (user rule): short of food and without work for '
                          f'{spec["poor_house_after_workless_days"]} days; the settlement can afford '
                          f'{tier["label"]}', kind='went_to_poor_house')
                continue
        if P.food_days_x10(w, hid) < short:
            meal = P.daily_need(w, hid) * tier['meal_permille_of_day'] // 1000
            if meal > 0 and _treasury_feeds(w, hid, meal, 'a meal from the soup kitchen'):
                _stat(w, 'kitchen_meals')
                if st['stats']['kitchen_meals'] % 50 == 1:
                    P._record(w, living[0], 'ate at the soup kitchen',
                              f'poor-1 (user rule): under {spec["below_food_days"]} days of food; the settlement can '
                              f'afford {tier["label"]}', kind='soup_kitchen')


def day(w):
    prof = profile(w)
    if not prof:
        return
    beg(w, prof['begging'])
    kitchen(w, prof['kitchen'])
