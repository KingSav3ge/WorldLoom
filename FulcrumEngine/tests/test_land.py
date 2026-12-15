"""land-1 (the user's choices of 10 December 2026, Decision 6 "1 / 1 / 2"): holdings by class in three fields,
one grain harvest a year at 1.5 times real yields; worlds without rules.land keep play-scale fields."""
import _engine_path  # noqa: F401
import copy
import unittest

import land
import materials
import people
import settlement_gen

DAY = 86400


def _world(rule='land-1', households=30):
    cast = settlement_gen.generate(7, households)
    if rule:
        cast['rules'] = {**cast.get('rules', {}), 'land': rule}
    return people.build(cast)


def _farming(w):
    return [h for h in sorted(w['households']) if any(w['people'][q]['job'] == 'farmer' for q in w['households'][h]['members'])]


class LandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = _world()
        cls.prof = land.data()['profiles']['land-1']

    def test_play_scale_without_the_rule(self):
        w = _world(None)
        self.assertFalse(any('season' in f for f in w['fields'].values()))
        self.assertIsNone(land.profile(w))

    def test_farming_households_hold_land_by_class_in_three_fields(self):
        w = self.w
        for hid in _farming(w):
            grain = [f for f in w['fields'].values() if f['household'] == hid and f.get('season') in ('winter', 'spring', 'fallow')]
            self.assertEqual(sorted(f['season'] for f in grain), ['fallow', 'spring', 'winter'])
            cls = w['households'][hid].get('wealth_class', 'modest')
            self.assertEqual(sum(f['area_m2'] for f in grain), self.prof['holding_m2'][cls])

    def test_others_keep_only_a_garden(self):
        w = self.w
        for hid in sorted(set(w['households']) - set(_farming(w))):
            self.assertFalse(any(f['household'] == hid and f.get('season') in ('winter', 'spring', 'fallow')
                                 for f in w['fields'].values()))

    def test_winter_grain_is_in_the_ground_and_ripens_on_1_august(self):
        w = self.w
        winter = [f for f in w['fields'].values() if f.get('season') == 'winter']
        self.assertTrue(winter)
        for f in winter:
            self.assertEqual(f['state'], 'growing')
            self.assertEqual((f['sown_at'] + f['grow_seconds']) // DAY % 365, self.prof['harvest_day']['winter'])

    def test_spring_fields_wait_for_march(self):
        w = self.w
        f = next(f for f in w['fields'].values() if f.get('season') == 'spring')
        self.assertFalse(land.can_sow(w, f))  # 1 January
        saved = w['seconds']
        w['seconds'] = 70 * DAY
        try:
            self.assertTrue(land.can_sow(w, f))
        finally:
            w['seconds'] = saved
        fallow = next(f for f in w['fields'].values() if f.get('season') == 'fallow')
        self.assertFalse(land.can_sow(w, fallow))

    def test_real_yields_kinder_by_half(self):
        w = self.w
        f = next(f for f in w['fields'].values() if f.get('season') == 'winter')
        real = materials.crop_plan(f['crop'], f['area_m2'], play=False)['harvest_g']
        self.assertEqual(land.plan(w, f)['harvest_g'], real * 1500 // 1000)
        hours = self.prof['labour_hours_per_ha']['harvest']
        self.assertEqual(land.plan(w, f)['labour_seconds']['harvest'], hours * 3600 * f['area_m2'] // 10_000)

    def test_farmers_start_with_grain_until_harvest(self):
        w = self.w
        for hid in _farming(w):
            days = people.food_kcal(w, hid) // max(1, people.daily_need(w, hid))
            self.assertGreaterEqual(days, self.prof['harvest_day']['winter'])

    def test_fields_turn_over_after_harvest(self):
        w = _world()
        hid = _farming(w)[0]
        mine = [f for f in w['fields'].values() if f['household'] == hid and f.get('season') in ('winter', 'spring', 'fallow')]
        before = {id(f): f['season'] for f in mine}
        for f in mine:
            if f['state'] != 'fallow':
                f['state'] = 'empty'  # harvested
        pasture = w['pasture_m2']
        w['seconds'] = self.prof['rotate_day'] * DAY
        land.day(w)
        turn = {'winter': 'spring', 'spring': 'fallow', 'fallow': 'winter'}
        for f in mine:
            self.assertEqual(f['season'], turn[before[id(f)]])
        self.assertLessEqual(abs(w['pasture_m2'] - pasture), 3 * len(_farming(w)))  # thirds differ by a few m2 at most

    def test_a_few_days_run_and_conserve(self):
        w = _world(households=12)
        people.advance(w, 3 * DAY)
        people.validate(w)


class LandInRegionTest(unittest.TestCase):
    def test_holdings_fit_the_land_within_reach(self):
        import region
        import region_settlement as RS
        r = region.generate('ld', 'hundred', kind='vale')
        n = r['side_cells']
        cell = 2 * n + 2
        cast = settlement_gen.generate('ld-a', 14)
        cast['rules'] = {'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2', 'plots': 'plots-2',
                         'land': 'land-1'}
        r['settlements'] = [{'id': 'a', 'name': 'Ash', 'level': 'small village', 'cell': cell, 'people': 50,
                             'x': cell % n, 'y': cell // n}]
        rw = RS.found_all(r, {'a': (cast, cell)}, profile='region-settle-6')
        w = rw['places']['a']['world']
        held = sum(w['land_holdings']['held_m2'].values())
        self.assertGreater(held, 0)
        self.assertGreaterEqual(w['land_holdings']['arable_left_m2'], 0)
        fallow = sum(f['area_m2'] for f in w['fields'].values() if f['state'] == 'fallow')
        self.assertGreaterEqual(w['pasture_m2'], fallow)


if __name__ == '__main__':
    unittest.main()


class Land2Test(unittest.TestCase):
    """land-2 (the user, 11 December 2026, on 6a: "1.5, so if properly worked they can survive without issue"):
    a household holds its class's land but never less than feeds it for a year plus the surplus in the data."""

    def test_no_farming_household_holds_less_than_feeds_it(self):
        w = _world('land-2')
        prof = land.data()['profiles']['land-2']
        seen = 0
        for hid, held in w['land_holdings']['held_m2'].items():
            members = w['households'][hid]['members']
            crops = {f['crop'] for f in w['fields'].values() if f['household'] == hid and f.get('season') != 'garden'}
            floor = min(land.feeding_area(w, members, c) for c in crops)
            cls = w['households'][hid].get('wealth_class', 'modest')
            self.assertGreaterEqual(held, max(floor, prof['holding_m2'][cls]) - 3)
            seen += 1
        self.assertGreater(seen, 0)

    def test_floor_feeds_the_household_with_the_surplus(self):
        w = _world('land-2')
        hid = sorted(w['land_holdings']['held_m2'])[0]
        members = w['households'][hid]['members']
        area = land.feeding_area(w, members, 'barley')
        need = sum(materials.daily_need(w['people'][q]['need']) for q in members) * 365
        net = 0
        for crop in ('wheat', 'barley'):
            p = land.plan(w, {'crop': crop, 'area_m2': area // 3})
            net += materials.kcal(crop, p['harvest_g'] - p['seed_g'])
        self.assertGreaterEqual(net * 1000, need * 1290)
        self.assertLessEqual(net * 1000, need * 1310)

    def test_land_1_has_no_floor(self):
        w = _world('land-1')
        hid = sorted(w['land_holdings']['held_m2'])[0]
        self.assertEqual(land.feeding_area(w, w['households'][hid]['members'], 'barley'), 0)


def _short_of_land(rule):
    cast = settlement_gen.generate(7, 120)
    cast['rules'] = {**cast.get('rules', {}), 'land': rule}
    cast['site'] = {'arable_m2': 2_000_000}  # 200 ha: far less than 120 households' holdings
    return people.build(cast)


class Land3Test(unittest.TestCase):
    """land-3 (the user, 13 December 2026: "people can become tradespeople, be hired to work others land, or
    move"): farming households the land cannot hold take town jobs, with workshops, guards and officials."""

    @classmethod
    def setUpClass(cls):
        cls.w = _short_of_land('land-3')
        cls.spec = land.data()['profiles']['land-3']['town_jobs']

    def test_landless_households_split_by_the_shares(self):
        counts = self.w['town']['counts']
        total = sum(counts.values())
        self.assertGreater(total, 20)
        crafts = sum(n for job, n in counts.items() if job in self.spec['trades'])
        self.assertAlmostEqual(crafts / total, 0.45, delta=0.05)
        self.assertAlmostEqual(counts['labour'] / total, 0.45, delta=0.05)
        self.assertGreaterEqual(counts['constable'], 1)
        self.assertGreaterEqual(counts['clerk'], 1)

    def test_each_trade_has_a_workshop_for_every_three_households(self):
        kinds = [b['type'] for k, b in self.w['layout']['buildings'].items() if k.startswith('town')]
        want = sum(-(-n // self.spec['households_per_workshop']) for job, n in self.w['town']['counts'].items()
                   if job in self.spec['trades'])
        self.assertEqual(len(kinds), want)
        self.assertIn('bakehouse', kinds)

    def test_tradespeople_hold_their_starting_stock_and_the_books_balance(self):
        w = copy.deepcopy(self.w)
        weaver = next(p for p in w['people'].values() if p['job'] == 'weaver')
        self.assertGreaterEqual(w['stocks'][weaver['household']].get('wool', 0), 10000)
        people.advance(w, 2 * DAY)
        people.validate(w)

    def test_guards_and_officials_are_paid_from_the_treasury(self):
        w = copy.deepcopy(self.w)
        people._produce(w, 'treasury', 'money', 1000)
        paid = [p for p in w['people'].values() if p['alive'] and p['job'] in ('constable', 'clerk')]
        before = {p['household']: w['stocks'][p['household']].get('money', 0) for p in paid}
        coin = sum(s.get('money', 0) for s in w['stocks'].values())
        land.day(w)
        self.assertEqual(sum(s.get('money', 0) for s in w['stocks'].values()), coin)
        well = [p for p in paid if p['health'] == 'well']
        self.assertEqual(1000 - w['stocks']['treasury']['money'], 12 * len(well))
        self.assertTrue(all(w['stocks'][p['household']].get('money', 0) > before[p['household']] for p in well))

    def test_an_empty_treasury_pays_nothing(self):
        w = copy.deepcopy(self.w)
        w['stocks']['treasury']['money'] = 0
        land.day(w)
        self.assertGreater(w['town']['unpaid_days'], 0)

    def test_land_2_gives_no_town_jobs(self):
        w = _short_of_land('land-2')
        self.assertNotIn('town', w)
        self.assertFalse(any(p['job'] == 'clerk' for p in w['people'].values()))

    def test_officers_are_kept_as_last_years_income_pays(self):
        w = copy.deepcopy(self.w)
        serving = [pid for pid, p in w['people'].items() if p['alive'] and p['job'] in ('constable', 'clerk')]
        self.assertGreater(len(serving), 2)
        w['seconds'] = 365 * DAY
        w['town']['income'] = {'0': 2 * 12 * 365 + 5}  # pays two officers for a year
        land._review_officers(w, land.profile(w))
        now = [pid for pid, p in w['people'].items() if p['alive'] and p['job'] in ('constable', 'clerk')]
        self.assertEqual(len(now), 2)
        self.assertTrue(all(w['people'][pid]['job'] == 'farmer' for pid in serving if pid not in now))
        w['seconds'] = 2 * 365 * DAY
        w['town']['income']['1'] = 4 * 12 * 365
        land._review_officers(w, land.profile(w))
        now = [p['job'] for p in w['people'].values() if p['alive'] and p['job'] in ('constable', 'clerk')]
        self.assertEqual(len(now), 4)
        self.assertIn('constable', now)
        self.assertIn('clerk', now)

    def test_no_recorded_income_leaves_officers_alone(self):
        w = copy.deepcopy(self.w)
        before = sum(1 for p in w['people'].values() if p['job'] in ('constable', 'clerk'))
        w['seconds'] = 365 * DAY
        land._review_officers(w, land.profile(w))
        self.assertEqual(sum(1 for p in w['people'].values() if p['job'] in ('constable', 'clerk')), before)

    def test_a_craft_household_pays_the_market_tax_and_others_do_not(self):
        w = copy.deepcopy(self.w)
        w['market_tax_percent'] = 5
        weaver = next(p['household'] for p in w['people'].values() if p['alive'] and p['job'] == 'weaver')
        farmer = next(h for h in sorted(w['households']) if people.living(w, h) and all(
            w['people'][q]['job'] in ('farmer', 'child', 'elder') for q in w['households'][h]['members']))
        for h in (weaver, farmer):
            people._produce(w, h, 'money', 200)
        t0 = w['stocks']['treasury'].get('money', 0)
        self.assertEqual(people.market_tax(w, weaver, 100), 5)
        self.assertEqual(people.market_tax(w, farmer, 100), 0)
        self.assertEqual(w['stocks']['treasury'].get('money', 0) - t0, 5)
        self.assertEqual(w['town']['income'][str(w['seconds'] // (365 * DAY))], 5)
        del w['market_tax_percent']
        self.assertEqual(people.market_tax(w, weaver, 100), 0)
        people.validate(w)
