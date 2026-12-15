"""travel-1 (user rule, 13 December 2026; profile region-settle-7): people who move between settlements are
set down in the new one at once, with their travel food eaten from what they carry, and cannot act, eat or grow
hungrier for the hours the journey takes."""
import _engine_path  # noqa: F401
import copy
import unittest

import materials
import people
import region_migration as M
import region_settlement as RS
import region_trade as T
import side_by_side as SB
from test_side_by_side import small_region, tally


class TravelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rw = small_region('travel-1', 'region-settle-7', 'carrier-2')
        cls.old = small_region('travel-1', 'region-settle-6', 'carrier-2')

    def _move(self, rw, hid=None):
        ws = rw['places']['b']['world']
        hid = hid or next(h for h in sorted(ws['households']) if ws['households'][h]['auto'] and len(people.living(ws, h)) > 1)
        members = people.living(ws, hid)
        M._move_household(rw, 'b', 'a', hid, 'test')
        wd = rw['places']['a']['world']
        return ws, wd, hid, [f'b.{p}' for p in members]

    def test_hours_follow_the_distance(self):
        t = RS.data()['profiles']['region-settle-7']['migration']['travel']
        km = M._km(self.rw, 'b', 'a')
        self.assertEqual(t['km_per_hour'], {'household': 2, 'alone': 4})  # the user's choice, 13 December 2026
        self.assertEqual(M._travel_hours(self.rw, 'b', 'a', 'household'), max(1, -(-km // 2)))
        self.assertEqual(M._travel_hours(self.rw, 'b', 'a', 'alone'), max(1, -(-km // 4)))
        self.assertGreaterEqual(M._travel_hours(self.rw, 'b', 'a', 'household'), M._travel_hours(self.rw, 'b', 'a', 'alone'))
        self.assertIsNone(M._travel_hours(self.old, 'b', 'a', 'household'))

    def test_travel_food_is_eaten_and_every_gram_counted(self):
        rw = copy.deepcopy(self.rw)
        ws = rw['places']['b']['world']
        hid = next(h for h in sorted(ws['households']) if ws['households'][h]['auto'] and len(people.living(ws, h)) > 1)
        before = people.food_kcal(ws, hid)
        hours = M._travel_hours(rw, 'b', 'a', 'household')
        want = sum(materials.daily_need(ws['people'][p]['need']) * hours // 24 for p in people.living(ws, hid))
        eaten0 = dict(ws['ledger']['consumed'])
        ws, wd, hid, new = self._move(rw, hid)
        new_h = wd['people'][new[0]]['household']
        arrived = people.food_kcal(wd, new_h)
        self.assertGreaterEqual(before - arrived, want)  # at least the journey's food is gone (whole grams round up)
        self.assertLess(before - arrived, want + 200 * len(new))
        self.assertGreaterEqual(sum(wd['travelling'][p]['kcal'] for p in new), want - len(new))
        T.validate(rw)  # both settlements' books still balance

    def test_travellers_cannot_act_and_do_not_grow_hungrier_until_they_arrive(self):
        rw = copy.deepcopy(self.rw)
        ws, wd, hid, new = self._move(rw)
        hours = M._travel_hours(rw, 'b', 'a', 'household')
        for p in new:
            self.assertIn(p, wd['away'])
            self.assertEqual(wd['people'][p]['location'], 'on the road')
        self.assertTrue(set(new) <= M._tied(wd))  # nobody on the road is moved again
        frozen = {p: (wd['people'][p]['health'], wd['people'][p]['days_starving'], wd['people'][p]['today_kcal']) for p in new}
        if hours > 1:
            people.advance(wd, (hours - 1) * 3600)
            for p in new:
                self.assertIn(p, wd['away'])
                self.assertEqual((wd['people'][p]['health'], wd['people'][p]['days_starving'], wd['people'][p]['today_kcal']), frozen[p])
        people.advance(wd, 2 * 3600)
        for p in new:
            self.assertNotIn(p, wd['away'])
            self.assertNotEqual(wd['people'][p]['location'], 'on the road')
        self.assertNotIn('travelling', wd)
        kinds = [d.get('kind') for d in wd['decisions']] if isinstance(wd.get('decisions'), list) else []
        if kinds:
            self.assertIn('arrived', kinds)

    def test_a_household_with_no_food_still_goes(self):
        rw = copy.deepcopy(self.rw)
        ws = rw['places']['b']['world']
        hid = next(h for h in sorted(ws['households']) if ws['households'][h]['auto'] and len(people.living(ws, h)) > 1)
        for m in materials.foods(ws['stocks'][hid]):
            people._consume(ws, hid, m, ws['stocks'][hid][m])
        ws, wd, hid, new = self._move(rw, hid)
        self.assertTrue(all(p in wd['away'] for p in new))
        self.assertEqual(sum(wd['travelling'][p]['kcal'] for p in new), 0)
        T.validate(rw)

    def test_a_young_adult_alone_walks_faster(self):
        rw = copy.deepcopy(self.rw)
        ws = rw['places']['b']['world']
        s = M.spec(rw)
        pid = next(p for p in sorted(ws['people']) if ws['people'][p]['alive'] and ws['people'][p]['need'] in ('adult', 'adult_heavy'))
        M._move_young(rw, 'b', 'a', pid, s)
        wd = rw['places']['a']['world']
        self.assertEqual(wd['travelling'][f'b.{pid}']['hours'], M._travel_hours(rw, 'b', 'a', 'alone'))
        self.assertEqual(wd['away'][f'b.{pid}'], wd['seconds'] + 3600 * M._travel_hours(rw, 'b', 'a', 'alone'))
        T.validate(rw)

    def test_earlier_profiles_move_as_before(self):
        rw = copy.deepcopy(self.old)
        ws, wd, hid, new = self._move(rw)
        self.assertNotIn('travelling', wd)
        self.assertTrue(all(p not in wd['away'] for p in new))

    def test_side_by_side_gives_the_same_with_travel(self):
        rw = copy.deepcopy(self.rw)
        w = rw['places']['b']['world']
        n = 0
        for hid in sorted(w['households']):
            if n < 8 and w['households'][hid]['auto'] and people.living(w, hid):
                for m in materials.foods(w['stocks'][hid]):
                    people._consume(w, hid, m, w['stocks'][hid][m])
                rw['migration']['short_run'].setdefault('b', {})[hid] = 28
                n += 1
        a, b = copy.deepcopy(rw), copy.deepcopy(rw)
        SB.one_at_a_time(a, 12, tally, {})
        SB.advance(b, 12, tally, {}, workers=3)
        self.assertTrue(a['migration']['moves'])
        self.assertEqual(SB.fingerprint(a), SB.fingerprint(b))
        T.validate(a)


if __name__ == '__main__':
    unittest.main()
