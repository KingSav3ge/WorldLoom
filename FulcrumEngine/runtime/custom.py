"""Custom for the crafts (rules custom-1 and custom-2, ADOPTED 15 December 2026).

The user, 15 December 2026, on the card "Choose what City households buy from craft families": "Both: wear and bought
bread" (clothes, shoes and tools wear out and are replaced, and town families without land buy bread and ale instead of
making their own). Opt-in with rules.custom; a world without it is unchanged. Numbers live in data/custom.json and are
Claude's, for review. Nothing here uses chance. Tools already wear out under tools-1 (production.wear).

custom-2 (the user, 15 December 2026, "Miller's toll and dearer ale"): bakers bring grain to the mill and the miller
keeps 1 part in 16; ale sells at 0.6 farthings a litre.

custom-3 with carrier-7 (the user, 16 December 2026, "Carriers sell town goods, and B"): carriers buy cloth, leather
and ale in towns and sell them in the smaller places at 20% more; only families with 90 days of coin buy bread and ale.
"""
import json
from functools import lru_cache
from pathlib import Path

import materials

DATA = Path(__file__).resolve().parents[1] / 'data' / 'custom.json'
DAY = 86400


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def profile(w):
    name = (w.get('rules') or {}).get('custom')
    return data()['profiles'][name] if name else None


def _p():
    import people
    return people


def _state(w):
    return w.setdefault('custom', {'owed': {}, 'stats': {}})


def _stat(w, key, n=1):
    s = _state(w)['stats']
    s[key] = s.get(key, 0) + n


# ---------------------------------------------------------------- wear

def wear(w, spec):
    """Each person's clothes and shoes wear a little each day, out of the household's cloth and leather; once a
    week a household running low buys more from those with some to spare."""
    P = _p()
    st = _state(w)
    today = w['seconds'] // DAY
    year = spec['year_days']
    for i, hid in enumerate(sorted(w['households'])):
        people = len(P.living(w, hid))
        if not people:
            st['owed'].pop(hid, None)
            continue
        owed = st['owed'].setdefault(hid, {})
        stock = w['stocks'][hid]
        for material, per_year in spec['g_per_person_per_year'].items():
            owed[material] = owed.get(material, 0) + people * per_year  # in grams x days of the year
            grams = owed[material] // year
            if not grams:
                continue
            owed[material] -= grams * year
            used = min(grams, stock.get(material, 0))
            if used:
                P._consume(w, hid, material, used)
                _stat(w, f'worn_{material}_g', used)
            if used < grams:
                _stat(w, f'went_without_{material}_days')
        if (today + i) % spec['buy_every_days'] or stock.get('money', 0) <= 0:
            continue
        if P.food_days_x10(w, hid) < spec['keep_food_days'] * 10:
            continue
        for material, per_year in spec['g_per_person_per_year'].items():
            if stock.get(material, 0) * year >= people * per_year * spec['buy_when_below_days']:
                continue
            want = people * per_year * spec['buy_up_to_days'] // year - stock.get(material, 0)
            got = _buy_wear(w, hid, material, want, per_year * spec['buy_up_to_days'] // year) if want > 0 else 0
            if got:
                _stat(w, f'bought_{material}_g', got)
                P._record(w, P.living(w, hid)[0], f'bought {material}',
                          f'custom-1 (user, 15 December 2026): clothes and shoes wear out; the household was under '
                          f'{spec["buy_when_below_days"]} days of {material}', kind='bought_wear', material=material,
                          grams=got)


def _buy_wear(w, buyer, material, quantity, keep_per_person):
    """Buy cloth or leather from households that hold more than their own people will wear in the buying period
    (a weaver or tanner among them), largest spare first. Returns the grams bought."""
    P = _p()
    import money
    import production
    spare = {}
    for h in production._holders(w, material):
        if h != buyer and h in w['households'] and P.living(w, h):
            left = w['stocks'][h].get(material, 0) - len(P.living(w, h)) * keep_per_person
            if left > 0:
                spare[h] = left
    got = 0
    for seller in sorted(spare, key=lambda h: (-spare[h], h)):
        purse = w['stocks'][buyer].get('money', 0)
        if got >= quantity or purse <= 0:
            break
        take = min(quantity - got, spare[seller])
        cost = P._price(w, material, take)
        if cost > purse:
            take = min(take, P._quantity_for(w, material, purse))
            cost = P._price(w, material, take)
        if take <= 0 or cost > purse:
            continue
        why = f'bought {material} for clothes and shoes'
        P._move(w, seller, buyer, material, take, why)
        P._pay(w, buyer, seller, cost, why)
        P.market_tax(w, seller, cost)
        got += take
    return got


# ---------------------------------------------------------------- bread and ale in town

def makers(w, material):
    """Households with a living member whose trade makes the material."""
    import production
    P = _p()
    jobs = {proc['job'] for proc in production.data()['processes'].values() if proc.get('output') == material}
    return [h for h in sorted(w['households'])
            if any(w['people'][q]['job'] in jobs for q in P.living(w, h))]


def landless(w, hid):
    """No farmland of its own: under the land rules, no holding (a garden plot does not count); otherwise, no
    field at all."""
    if 'land_holdings' in w:
        return not w['land_holdings'].get('held_m2', {}).get(hid)
    return not _p().fields_of(w, hid)


def _buy_from_makers(w, buyer, material, quantity, sellers, keep_days, why):
    """Buy up to `quantity` from the makers, each keeping `keep_days` of its own household's food. Returns what was
    bought and what it cost."""
    P = _p()
    import feasts
    import money
    got = paid = 0
    for seller in sellers:
        if got >= quantity or w['stocks'][buyer].get('money', 0) <= 0:
            break
        if seller == buyer:
            continue
        have = w['stocks'][seller].get(material, 0) - feasts.reserved(w, seller).get(material, 0)
        spare_kcal = P.food_kcal(w, seller) - keep_days * P.daily_need(w, seller)
        take = min(quantity - got, have, materials.grams_for_kcal(material, max(0, spare_kcal)))
        if take <= 0:
            continue
        purse = w['stocks'][buyer]['money']
        cost = P._price(w, material, take)
        if cost > purse:
            take = min(take, P._quantity_for(w, material, purse))
            cost = P._price(w, material, take)
        if take <= 0 or cost > purse:
            continue
        P._move(w, seller, buyer, material, take, why)
        P._pay(w, buyer, seller, cost, why)
        P.market_tax(w, seller, cost)
        got += take
        paid += cost
    return got, paid


def bought_food(w, spec):
    """In a town or city, families without land buy the day's bread and ale from the bakers and brewers."""
    P = _p()
    if spec['where'] == 'market_tax' and w.get('market_tax_percent') is None:
        return
    sellers = {'bread': makers(w, 'bread'), 'ale': makers(w, 'ale')}
    if not sellers['bread'] and not sellers['ale']:
        return
    for hid in sorted(w['households']):
        living = P.living(w, hid)
        if not living or not w['households'][hid]['auto'] or not landless(w, hid):
            continue
        stock = w['stocks'][hid]
        adults = sum(1 for q in living if w['people'][q]['need'] in spec['adult_needs'] and q not in w['away'])
        full = {'bread': materials.grams_for_kcal('bread', P.daily_need(w, hid) * spec['bread_permille_of_day'] // 1000),
                'ale': adults * spec['ale_ml_per_adult_per_day']}
        day_cost = sum(P._price(w, m, q) for m, q in full.items() if q > 0)
        if not day_cost or stock.get('money', 0) < day_cost * spec['min_coin_days']:
            continue
        for material in ('bread', 'ale'):
            want = full[material] - stock.get(material, 0)
            if want <= 0 or not sellers[material]:
                continue
            got, paid = _buy_from_makers(w, hid, material, want, sellers[material], spec['maker_keeps_days'],
                                         f'bought {material} for the day')
            if got:
                _stat(w, f'bought_{material}', got)
                _stat(w, 'spent_on_bread_and_ale', paid)
            if got < want:
                _stat(w, f'{material}_not_to_be_had_days')


# ---------------------------------------------------------------- the miller's toll (custom-2)

def milling(w, spec):
    """Bakers bring grain to the mill; the miller keeps one part in sixteen as pay and grinds the rest."""
    P = _p()
    import production
    grind = production.data()['processes']['grind']
    built = {b['type'] for b in w['layout'].get('buildings', {}).values()}
    if grind['building'] not in built:
        return
    millers = [(h, q) for h in sorted(w['households']) for q in P.living(w, h)
               if w['people'][q]['job'] == grind['job'] and q not in w['away']]
    if not millers:
        return
    left = {q: spec['miller_hours_per_day'] * grind['input_g'] for _, q in millers}
    grains = grind['inputs_any']['grain']
    need_per_flour = (grind['input_g'], grind['output_g'])
    for hid in makers(w, 'bread'):
        stock = w['stocks'][hid]
        want = spec['baker_flour_g'] - stock.get('flour', 0)
        if want <= 0:
            continue
        # grain to bring so that, after the toll, the mill returns the flour wanted
        ground = -(-want * need_per_flour[0] // need_per_flour[1])
        bring = -(-ground * spec['toll_one_in'] // (spec['toll_one_in'] - 1))
        spare_kcal = P.food_kcal(w, hid) - spec['keep_food_days'] * P.daily_need(w, hid)
        own = {}
        for g in grains:
            grams = min(stock.get(g, 0), materials.grams_for_kcal(g, max(0, spare_kcal)))
            if grams > 0:
                own[g] = grams
                spare_kcal -= materials.kcal(g, grams)
        short = bring - sum(own.values())
        for g in grains:
            if short <= 0 or stock.get('money', 0) <= 0:
                break
            got = production.procure(w, hid, g, short, why='bought grain to take to the mill')
            if got:
                own[g] = own.get(g, 0) + got
                short -= got
        for g in grains:
            for mh, miller in millers:
                grams = min(own.get(g, 0), bring, left[miller])
                if grams < spec['toll_one_in'] or mh == hid:
                    continue
                toll = grams // spec['toll_one_in']
                flour = (grams - toll) * need_per_flour[1] // need_per_flour[0]
                P._move(w, hid, mh, g, toll, "the miller's toll")
                P._consume(w, hid, g, grams - toll)
                P._produce(w, hid, 'flour', flour)
                w['production']['flour'] = w['production'].get('flour', 0) + flour
                own[g] -= grams
                bring -= grams
                left[miller] -= grams
                _stat(w, 'milled_for_toll_g', grams)
                _stat(w, 'toll_g', toll)
                P._record(w, miller, f'ground {materials.display(g, grams - toll)} of {g} for a baker',
                          f'custom-2 (user, 15 December 2026): the miller keeps 1 part in {spec["toll_one_in"]} of '
                          f'grain brought to the mill, {materials.display(g, toll)} here', kind='milled', grams=grams,
                          toll=toll, baker=hid)


# ---------------------------------------------------------------- the carrier's town goods (carrier-7, custom-3)

def _makes(w, hid, material):
    import production
    jobs = {proc['job'] for proc in production.data()['processes'].values() if proc.get('output') == material}
    return any(w['people'][q]['job'] in jobs for q in _p().living(w, hid))


def sell_to_carrier(w, hid, terms):
    """A household that makes cloth, leather or ale sells the carrier what it has beyond its own needs, while the
    cart has room. Returns the coin earned."""
    P = _p()
    import feasts
    prof = profile(w) or {}
    earned = 0
    for material in sorted(terms['room']):
        room = terms['room'][material]
        have = w['stocks'][hid].get(material, 0)
        if room <= 0 or have <= 0 or not _makes(w, hid, material):
            continue
        if 'food' in materials.data()['materials'][material]:
            keep_days = (prof.get('bought_food') or {}).get('maker_keeps_days', 30)
            spare_kcal = P.food_kcal(w, hid) - keep_days * P.daily_need(w, hid)
            spare = min(have - feasts.reserved(w, hid).get(material, 0),
                        materials.grams_for_kcal(material, max(0, spare_kcal)))
        else:
            wear = prof.get('wear') or {}
            per_year = wear.get('g_per_person_per_year', {}).get(material, 0)
            spare = have - len(P.living(w, hid)) * per_year * wear.get('buy_up_to_days', 0) // wear.get('year_days', 365)
        take = min(spare, room)
        if take <= 0:
            continue
        purse = w['stocks']['trader'].get('money', 0)
        pay = P._price(w, material, take) * terms['pay_percent'] // 100
        if pay > purse:
            take = min(take, P._quantity_for(w, material, purse * 100 // terms['pay_percent']))
            pay = P._price(w, material, take) * terms['pay_percent'] // 100
        if take <= 0 or pay <= 0 or pay > purse:
            continue
        P._move(w, hid, 'trader', material, take, 'sold to the carrier')
        P._pay(w, 'trader', hid, pay, 'sold to the carrier')
        P.market_tax(w, hid, pay)
        terms['room'][material] -= take
        earned += pay
        _stat(w, f'sold_to_carrier_{material}', take)
    return earned


def _from_cart(w, hid, material, want, percent, why):
    P = _p()
    take = min(want, w['stocks']['trader'].get(material, 0))
    if take <= 0:
        return 0
    purse = w['stocks'][hid].get('money', 0)
    cost = P._price(w, material, take) * percent // 100
    if cost > purse:
        take = min(take, P._quantity_for(w, material, purse * 100 // percent))
        cost = P._price(w, material, take) * percent // 100
    if take <= 0 or cost > purse:
        return 0
    P._move(w, 'trader', hid, material, take, why)
    P._pay(w, hid, 'trader', cost, why)
    _stat(w, f'bought_from_carrier_{material}', take)
    return take


def buy_from_carrier(w, hid, terms):
    """At the carrier's call in a smaller place: cloth and leather by the wear rule, and a week's ale for a family
    with the coin."""
    P = _p()
    prof = profile(w)
    if not prof or not prof.get('from_carrier'):
        return
    living = P.living(w, hid)
    stock = w['stocks'][hid]
    if not living or stock.get('money', 0) <= 0:
        return
    wear_spec = prof.get('wear')
    got = {}
    if wear_spec and P.food_days_x10(w, hid) >= wear_spec['keep_food_days'] * 10:
        year = wear_spec['year_days']
        for material, per_year in wear_spec['g_per_person_per_year'].items():
            if material not in terms['goods']:
                continue
            if stock.get(material, 0) * year >= len(living) * per_year * wear_spec['buy_when_below_days']:
                continue
            want = len(living) * per_year * wear_spec['buy_up_to_days'] // year - stock.get(material, 0)
            got[material] = _from_cart(w, hid, material, want, terms['percent'], f'bought {material} from the carrier')
    food = prof.get('bought_food')
    if food and 'ale' in terms['goods']:
        adults = sum(1 for q in living if w['people'][q]['need'] in food['adult_needs'] and q not in w['away'])
        daily = adults * food['ale_ml_per_adult_per_day']
        cost = P._price(w, 'ale', daily) * terms['percent'] // 100 if daily else 0
        if cost and stock.get('money', 0) >= cost * food['min_coin_days']:
            want = daily * terms['ale_days'] - stock.get('ale', 0)
            got['ale'] = _from_cart(w, hid, 'ale', want, terms['percent'], 'bought ale from the carrier')
    bought = {m: q for m, q in got.items() if q}
    if bought:
        P._record(w, living[0], 'bought ' + ', '.join(materials.display(m, q) + ' of ' + m for m, q in sorted(bought.items()))
                  + ' from the carrier',
                  f'carrier-7 and custom-3 (user, 16 December 2026): the carrier sells town goods in the smaller '
                  f'places at {terms["percent"]}% of the published price', kind='bought_from_carrier', goods=bought)


def day(w):
    prof = profile(w)
    if not prof:
        return
    if prof.get('price_permille'):
        w['price_permille'] = dict(prof['price_permille'])
    if prof.get('milling'):
        milling(w, prof['milling'])
    if prof.get('wear'):
        wear(w, prof['wear'])
    if prof.get('bought_food'):
        bought_food(w, prof['bought_food'])
