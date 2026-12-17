"""custom-1 (the user, 15 December 2026, "Both: wear and bought bread"): clothes and shoes wear out and are replaced,
and town families without land buy bread and ale from the bakers and brewers."""
import _engine_path  # noqa: F401
import copy
import unittest

import custom
import materials
import people
import settlement_gen

DAY = 86400


def _world(rule='custom-1'):
    cast = settlement_gen.generate(7, 60)
    cast['rules'] = {**cast.get('rules', {}), 'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2'}
    if rule:
        cast['rules']['custom'] = rule
    return people.build(cast)


def _coin(w):
    return sum(s.get('money', 0) for s in w['stocks'].values())


def _total(w, material):
    return sum(s.get(material, 0) for s in w['stocks'].values())


class WearTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = _world()
        cls.spec = custom.data()['profiles']['custom-1']['wear']

    def _household(self, w):
        return next(h for h in sorted(w['households']) if len(people.living(w, h)) >= 2)

    def test_a_year_wears_two_kilograms_of_cloth_a_person_in_whole_grams(self):
        w = copy.deepcopy(self.base)
        hid = self._household(w)
        n = len(people.living(w, hid))
        people._produce(w, hid, 'cloth', 40_000 - w['stocks'][hid].get('cloth', 0))
        people._produce(w, hid, 'leather', 40_000 - w['stocks'][hid].get('leather', 0))
        for other in w['households']:
            if other != hid and w['stocks'][other].get('money'):
                people._consume(w, other, 'money', w['stocks'][other]['money'])  # nobody can buy its cloth meanwhile
        for _ in range(365):
            custom.wear(w, dict(self.spec, buy_every_days=10 ** 9))
        self.assertEqual(w['stocks'][hid]['cloth'], 40_000 - 2000 * n)
        self.assertEqual(w['stocks'][hid]['leather'], 40_000 - 500 * n)
        self.assertEqual(w['ledger']['consumed']['cloth'] >= 2000 * n, True)
        people.validate(w)

    def test_a_household_with_none_goes_without_and_the_days_are_counted(self):
        w = copy.deepcopy(self.base)
        for hid in w['households']:
            for m in ('cloth', 'leather'):
                if w['stocks'][hid].get(m):
                    people._consume(w, hid, m, w['stocks'][hid][m])
            w['stocks'][hid]['money'] = 0
        for _ in range(3):
            custom.wear(w, self.spec)
        self.assertGreater(w['custom']['stats']['went_without_cloth_days'], 0)
        self.assertEqual(_total(w, 'cloth'), 0)

    def test_a_household_running_low_buys_from_one_with_cloth_to_spare(self):
        w = copy.deepcopy(self.base)
        ids = sorted(h for h in w['households'] if people.living(w, h))
        for hid in ids:
            for m in ('cloth', 'leather'):
                if w['stocks'][hid].get(m):
                    people._consume(w, hid, m, w['stocks'][hid][m])
        seller = ids[0]
        people._produce(w, seller, 'cloth', 500_000)
        for hid in ids[1:]:
            people._produce(w, hid, 'money', 2000)
            people._produce(w, hid, 'barley', 200_000)
        coin, cloth, before = _coin(w), _total(w, 'cloth'), w['stocks'][seller].get('money', 0)
        spec = dict(self.spec, g_per_person_per_year={'cloth': 2000})
        for d in range(7):
            custom.wear(w, spec)
            w['seconds'] += DAY
        self.assertEqual(_coin(w), coin)
        self.assertGreater(w['stocks'][seller].get('money', 0), before)
        self.assertEqual(_total(w, 'cloth') + w['custom']['stats'].get('worn_cloth_g', 0), cloth)
        buyer = next(h for h in ids[1:] if w['stocks'][h].get('cloth', 0))
        n = len(people.living(w, buyer))
        self.assertLessEqual(w['stocks'][buyer]['cloth'], n * 2000 * 90 // 365)
        self.assertTrue(any(d.get('kind') == 'bought_wear' for d in w['decisions']))

    def test_households_do_not_buy_each_others_clothes_in_circles(self):
        # every household holds exactly its own 90 days: nobody has any to spare, so nothing is sold
        w = copy.deepcopy(self.base)
        for hid in w['households']:
            n = len(people.living(w, hid))
            have = w['stocks'][hid].get('cloth', 0)
            want = n * 2000 * 20 // 365
            if have > want:
                people._consume(w, hid, 'cloth', have - want)
            elif want > have:
                people._produce(w, hid, 'cloth', want - have)
            people._produce(w, hid, 'money', 500)
        spec = dict(self.spec, g_per_person_per_year={'cloth': 2000})
        for d in range(7):
            custom.wear(w, spec)
            w['seconds'] += DAY
        self.assertNotIn('bought_cloth_g', w['custom']['stats'])

    def test_a_hungry_household_buys_food_before_cloth(self):
        w = copy.deepcopy(self.base)
        ids = sorted(h for h in w['households'] if people.living(w, h))
        people._produce(w, ids[0], 'cloth', 500_000)
        hid = ids[1]
        for m in list(materials.foods(w['stocks'][hid])) + ['cloth']:
            if w['stocks'][hid].get(m):
                people._consume(w, hid, m, w['stocks'][hid][m])
        people._produce(w, hid, 'money', 2000)
        money = w['stocks'][hid]['money']
        for d in range(7):
            custom.wear(w, self.spec)
            w['seconds'] += DAY
        self.assertEqual(w['stocks'][hid]['money'], money)

    def test_a_world_without_the_rule_is_unchanged(self):
        w = _world(None)
        people.advance(w, DAY)
        self.assertNotIn('custom', w)


class BoughtFoodTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = _world()
        cls.spec = custom.data()['profiles']['custom-1']['bought_food']

    def _town(self):
        w = copy.deepcopy(self.base)
        w['market_tax_percent'] = 10
        ids = sorted(h for h in w['households'] if people.living(w, h) and w['households'][h]['auto'])
        baker, brewer, buyer = ids[0], ids[1], ids[2]
        w['people'][people.living(w, baker)[0]]['job'] = 'baker'
        w['people'][people.living(w, brewer)[0]]['job'] = 'brewer'
        people._produce(w, baker, 'bread', 200_000)
        people._produce(w, brewer, 'ale', 200_000)
        for k in [k for k, f in w['fields'].items() if f.get('household') == buyer]:
            del w['fields'][k]
        for m in ('bread', 'ale'):
            if w['stocks'][buyer].get(m):
                people._consume(w, buyer, m, w['stocks'][buyer][m])
        self.assertTrue(custom.landless(w, buyer))
        return w, baker, brewer, buyer

    def test_a_landless_town_family_buys_the_days_bread_and_ale(self):
        w, baker, brewer, buyer = self._town()
        people._produce(w, buyer, 'money', 5000)
        coin, took = _coin(w), {h: w['stocks'][h].get('money', 0) for h in (baker, brewer)}
        custom.bought_food(w, self.spec)
        need = materials.grams_for_kcal('bread', people.daily_need(w, buyer) // 2)
        adults = sum(1 for q in people.living(w, buyer) if w['people'][q]['need'] in ('adult', 'adult_heavy'))
        self.assertEqual(w['stocks'][buyer]['bread'], need)
        self.assertEqual(w['stocks'][buyer].get('ale', 0), adults * 1000)
        self.assertGreater(w['stocks'][baker]['money'] + w['stocks']['treasury'].get('money', 0), took[baker])
        self.assertEqual(_coin(w), coin)
        bread = w['stocks'][buyer]['bread']
        custom.bought_food(w, self.spec)  # it has the day's bread already
        self.assertEqual(w['stocks'][buyer]['bread'], bread)
        people.validate(w)

    def test_a_family_short_of_coin_goes_on_cooking_its_own_grain(self):
        w, baker, brewer, buyer = self._town()
        w['stocks'][buyer]['money'] = 0
        people._produce(w, buyer, 'money', 3)
        custom.bought_food(w, self.spec)
        self.assertEqual(w['stocks'][buyer].get('bread', 0), 0)

    def test_nobody_buys_where_there_is_no_town(self):
        w, baker, brewer, buyer = self._town()
        del w['market_tax_percent']
        people._produce(w, buyer, 'money', 5000)
        custom.bought_food(w, self.spec)
        self.assertEqual(w['stocks'][buyer].get('bread', 0), 0)

    def test_a_baker_keeps_three_days_of_its_own_food(self):
        w, baker, brewer, buyer = self._town()
        for m in list(materials.foods(w['stocks'][baker])):
            people._consume(w, baker, m, w['stocks'][baker][m])
        keep = materials.grams_for_kcal('bread', 3 * people.daily_need(w, baker))
        people._produce(w, baker, 'bread', keep)
        people._produce(w, buyer, 'money', 5000)
        custom.bought_food(w, self.spec)
        self.assertEqual(w['stocks'][buyer].get('bread', 0), 0)
        self.assertEqual(w['stocks'][baker]['bread'], keep)


class TollAndAleTest(unittest.TestCase):
    """custom-2 (the user, 15 December 2026, "Miller's toll and dearer ale")."""

    @classmethod
    def setUpClass(cls):
        cls.base = _world('custom-2')
        cls.spec = custom.data()['profiles']['custom-2']['milling']

    def _mill(self):
        w = copy.deepcopy(self.base)
        ids = sorted(h for h in w['households'] if people.living(w, h) and w['households'][h]['auto'])
        baker, miller = ids[0], ids[1]
        for hid in ids:
            for q in people.living(w, hid):
                if w['people'][q]['job'] in ('baker', 'miller'):
                    w['people'][q]['job'] = 'farmer'
        w['people'][people.living(w, baker)[0]]['job'] = 'baker'
        w['people'][people.living(w, miller)[0]]['job'] = 'miller'
        if not any(b['type'] == 'watermill' for b in w['layout']['buildings'].values()):
            key = next(iter(w['layout']['buildings']))
            w['layout']['buildings']['test-mill'] = dict(w['layout']['buildings'][key], type='watermill')
        if w['stocks'][baker].get('flour'):
            people._consume(w, baker, 'flour', w['stocks'][baker]['flour'])
        people._produce(w, baker, 'wheat', 400_000)
        return w, baker, miller

    def test_the_miller_keeps_one_part_in_sixteen_and_the_baker_gets_flour(self):
        w, baker, miller = self._mill()
        before = w['stocks'][miller].get('wheat', 0)
        coin = _coin(w)
        custom.milling(w, self.spec)
        st = w['custom']['stats']
        self.assertEqual(st['toll_g'], st['milled_for_toll_g'] // 16)
        self.assertEqual(w['stocks'][miller].get('wheat', 0) - before, st['toll_g'])
        self.assertGreaterEqual(w['stocks'][baker]['flour'], 60_000)
        self.assertLess(w['stocks'][baker]['flour'], 60_100)
        self.assertEqual(w['stocks'][baker]['flour'], (st['milled_for_toll_g'] - st['toll_g']) * 51 // 60)
        self.assertEqual(_coin(w), coin)
        people.validate(w)
        flour = w['stocks'][baker]['flour']
        custom.milling(w, self.spec)  # it has its three batches: nothing more is ground
        self.assertEqual(w['stocks'][baker]['flour'], flour)

    def test_a_baker_keeps_five_days_of_its_own_food(self):
        w, baker, miller = self._mill()
        for m in list(materials.foods(w['stocks'][baker])):
            people._consume(w, baker, m, w['stocks'][baker][m])
        if w['stocks'][baker].get('money'):
            people._consume(w, baker, 'money', w['stocks'][baker]['money'])
        keep = materials.grams_for_kcal('wheat', 5 * people.daily_need(w, baker))
        people._produce(w, baker, 'wheat', keep)
        custom.milling(w, self.spec)
        self.assertEqual(w['stocks'][baker]['wheat'], keep)

    def test_no_mill_no_milling(self):
        w, baker, miller = self._mill()
        for k in [k for k, b in w['layout']['buildings'].items() if b['type'] == 'watermill']:
            del w['layout']['buildings'][k]
        custom.milling(w, self.spec)
        self.assertEqual(w['stocks'][baker].get('flour', 0), 0)

    def test_ale_costs_double_and_other_prices_and_custom_1_are_unchanged(self):
        w = copy.deepcopy(self.base)
        plain = people._price(w, 'ale', 40_000)
        bread = people._price(w, 'bread', 10_000)
        custom.day(w)
        self.assertEqual(people._price(w, 'ale', 40_000), 2 * plain)
        self.assertEqual(people._price(w, 'bread', 10_000), bread)
        self.assertLessEqual(people._price(w, 'ale', people._quantity_for(w, 'ale', 7)), 7)
        one = _world('custom-1')
        custom.day(one)
        self.assertNotIn('price_permille', one)
        self.assertNotIn('milling', custom.data()['profiles']['custom-1'])


class CarrierTownGoodsTest(unittest.TestCase):
    """carrier-7 with custom-3 (the user, 16 December 2026, "Carriers sell town goods, and B")."""

    @classmethod
    def setUpClass(cls):
        cls.base = _world('custom-3')

    def _with_trader(self):
        w = copy.deepcopy(self.base)
        ids = sorted(h for h in w['households'] if people.living(w, h) and w['households'][h]['auto'])
        w['stocks'].setdefault('trader', {})
        return w, ids

    def test_a_weaver_sells_the_carrier_cloth_beyond_its_own_wear(self):
        w, ids = self._with_trader()
        weaver, other = ids[0], ids[1]
        w['people'][people.living(w, weaver)[0]]['job'] = 'weaver'
        for q in people.living(w, other):
            if w['people'][q]['job'] == 'weaver':
                w['people'][q]['job'] = 'farmer'
        n = len(people.living(w, weaver))
        own = n * 2000 * 90 // 365
        for hid in (weaver, other):
            if w['stocks'][hid].get('cloth'):
                people._consume(w, hid, 'cloth', w['stocks'][hid]['cloth'])
            people._produce(w, hid, 'cloth', own + 5000)
        people._produce(w, 'trader', 'money', 10_000)
        coin = _coin(w)
        terms = {'room': {'cloth': 3000, 'leather': 0, 'ale': 0}, 'pay_percent': 100}
        earned = custom.sell_to_carrier(w, weaver, terms)
        self.assertEqual(w['stocks']['trader']['cloth'], 3000)  # the cart's room, not all 5 kg spare
        self.assertEqual(earned, people._price(w, 'cloth', 3000))
        self.assertEqual(terms['room']['cloth'], 0)
        self.assertEqual(custom.sell_to_carrier(w, other, {'room': {'cloth': 3000}, 'pay_percent': 100}), 0)  # not a maker
        terms = {'room': {'cloth': 10 ** 6}, 'pay_percent': 100}
        custom.sell_to_carrier(w, weaver, terms)
        self.assertEqual(w['stocks'][weaver]['cloth'], own)  # it keeps its own 90 days of wear
        self.assertEqual(_coin(w), coin)

    def test_a_village_household_buys_cloth_at_a_fifth_more_and_ale_only_with_ninety_days_of_coin(self):
        w, ids = self._with_trader()
        hid, poor = ids[0], ids[1]
        for h in (hid, poor):
            for m in ('cloth', 'leather', 'ale'):
                if w['stocks'][h].get(m):
                    people._consume(w, h, m, w['stocks'][h][m])
            if w['stocks'][h].get('money'):
                people._consume(w, h, 'money', w['stocks'][h]['money'])
            people._produce(w, h, 'barley', 300_000)
        people._produce(w, hid, 'money', 50_000)
        people._produce(w, poor, 'money', 40)
        for m, q in (('cloth', 100_000), ('leather', 50_000), ('ale', 500_000)):
            people._produce(w, 'trader', m, q)
        w['price_permille'] = {'ale': 2000}
        terms = {'goods': ['cloth', 'leather', 'ale'], 'percent': 120, 'ale_days': 7}
        before = w['stocks'][hid]['money']
        custom.buy_from_carrier(w, hid, terms)
        n = len(people.living(w, hid))
        adults = sum(1 for q in people.living(w, hid) if w['people'][q]['need'] in ('adult', 'adult_heavy'))
        cloth, leather, ale = n * 2000 * 90 // 365, n * 500 * 90 // 365, adults * 1000 * 7
        self.assertEqual((w['stocks'][hid]['cloth'], w['stocks'][hid]['leather'], w['stocks'][hid]['ale']),
                         (cloth, leather, ale))
        cost = sum(people._price(w, m, q) * 120 // 100 for m, q in (('cloth', cloth), ('leather', leather), ('ale', ale)))
        self.assertEqual(before - w['stocks'][hid]['money'], cost)
        self.assertEqual(w['stocks']['trader']['money'], cost)
        custom.buy_from_carrier(w, poor, terms)
        self.assertEqual(w['stocks'][poor].get('ale', 0), 0)  # 40 farthings is not 90 days of ale
        self.assertGreater(w['stocks'][poor].get('cloth', 0), 0)  # but it buys what cloth it can pay for
        self.assertTrue(any(d.get('kind') == 'bought_from_carrier' for d in w['decisions']))

    def test_custom_2_keeps_thirty_days_and_buys_nothing_from_the_cart(self):
        p = custom.data()['profiles']
        self.assertEqual(p['custom-2']['bought_food']['min_coin_days'], 30)
        self.assertEqual(p['custom-3']['bought_food']['min_coin_days'], 90)
        w = _world('custom-2')
        hid = sorted(h for h in w['households'] if people.living(w, h))[0]
        w['stocks'].setdefault('trader', {})
        people._produce(w, 'trader', 'cloth', 100_000)
        people._produce(w, hid, 'money', 50_000)
        if w['stocks'][hid].get('cloth'):
            people._consume(w, hid, 'cloth', w['stocks'][hid]['cloth'])
        custom.buy_from_carrier(w, hid, {'goods': ['cloth'], 'percent': 120, 'ale_days': 7})
        self.assertEqual(w['stocks'][hid].get('cloth', 0), 0)


if __name__ == '__main__':
    unittest.main()
