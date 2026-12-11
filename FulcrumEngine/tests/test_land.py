"""land-1 (the user's choices of 10 December 2026, Decision 6 "1 / 1 / 2"): holdings by class in three fields,
one grain harvest a year at 1.5 times real yields; worlds without rules.land keep play-scale fields."""
import _engine_path  # noqa: F401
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
