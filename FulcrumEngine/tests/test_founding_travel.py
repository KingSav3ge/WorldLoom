"""Founding parties under the travel rule (travel-1 in profile region-settle-11; batch 5 task R, 17 December
2026): the households that found a new settlement are set down there at once, each household's food for the
journey is eaten from its own stores, and nobody in the party can act, eat or grow hungrier until the journey's
hours have passed. Earlier profiles found settlements as before."""
import _engine_path  # noqa: F401
import copy
import unittest

import materials
import people
import region
import region_growth as G
import region_migration as M
import region_settlement as RS
import region_trade as T
import settlement_gen
import side_by_side as SB
from test_side_by_side import tally


def _totals(w):
    out = {}
    for stock in w['stocks'].values():
        for m, q in stock.items():
            out[m] = out.get(m, 0) + q
    return out


def _region(profile):
    r = region.generate('rs4', 'hundred', kind='vale')
    n = r['side_cells']
    cells = (2 * n + 2, (n - 3) * n + n - 3)
    casts = [settlement_gen.generate('rs4-a', 14), settlement_gen.generate('rs4-b', 10)]
    for c in casts:
        c['rules'] = {'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2', 'plots': 'plots-2'}
    r['roads'] = [{'from': 'a', 'to': 'b', 'km': 9}]
    r['settlements'] = [{'id': 'a', 'name': 'Ash', 'level': 'town', 'cell': cells[0], 'people': 50,
                         'x': cells[0] % n, 'y': cells[0] // n},
                        {'id': 'b', 'name': 'Bur', 'level': 'small village', 'cell': cells[1], 'people': 40,
                         'x': cells[1] % n, 'y': cells[1] // n}]
    rw = RS.found_all(r, {'a': (casts[0], cells[0]), 'b': (casts[1], cells[1])}, profile=profile)
    T.start(rw, 'carrier-2')
    return rw


def _party(ws, n=3):
    tied = M._tied(ws)
    return [h for h in sorted(ws['households']) if ws['households'][h]['auto'] and people.living(ws, h)
            and not tied & set(people.living(ws, h))][:n]


class FoundingTravelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rw = _region('region-settle-11')
        cls.old = _region('region-settle-10')

    def _found(self, rw, empty=False):
        ws = rw['places']['a']['world']
        hids = _party(ws)
        if empty:
            for h in hids:
                for m in materials.foods(ws['stocks'][h]):
                    people._consume(ws, h, m, ws['stocks'][h][m])
        members = [p for h in hids for p in people.living(ws, h)]
        goods = {}
        for h in hids:
            for acct in (h, 'seed:' + h):
                for m, q in ws['stocks'].get(acct, {}).items():
                    goods[m] = goods.get(m, 0) + q
        kcal = sum(people.food_kcal(ws, h) for h in hids)
        needs = [ws['people'][p]['need'] for p in members]
        rw['region']['day'] = 365  # founding happens at a year's start
        new = G.found_from(rw, 'a', hids)
        self.assertIsNotNone(new, 'this region has a lawful site (test_region_settle_4 founds on it too)')
        return ws, rw['places'][new]['world'], new, goods, kcal, needs

    def test_the_profile_is_the_one_before_with_only_this_added(self):
        p = copy.deepcopy(RS.data()['profiles'])
        new, old = p['region-settle-11'], p['region-settle-10']
        t = new['migration']['travel']
        self.assertTrue(t.pop('founding_parties')['enabled'])
        self.assertEqual(t['km_per_hour'].pop('founding_party'), 2)  # the user's choice, 17 December 2026
        for q in (new, old):
            q.pop('label')
        self.assertEqual(new, old)

    def test_hours_follow_the_distance_to_the_new_site(self):
        rw = copy.deepcopy(self.rw)
        ws, wn, new, *_ = self._found(rw)
        entry = rw['growth']['founded'][-1]
        r = rw['region']
        n = r['side_cells']
        a, b = rw['places']['a']['site'], rw['places'][new]['site']
        self.assertEqual(entry['travel_km'], M._km(rw, 'a', new))
        self.assertEqual(entry['travel_hours'], max(1, -(-entry['travel_km'] // 2)))
        self.assertEqual(entry['travel_hours'], M._travel_hours(rw, 'a', new, 'household'))  # a family's pace
        self.assertNotEqual(a, b)
        self.assertLessEqual(entry['travel_km'], 30)  # within a day's walk, by the founding rule

    def test_food_for_the_journey_is_eaten_and_everything_else_arrives(self):
        rw = copy.deepcopy(self.rw)
        ws, wn, new, goods, kcal, needs = self._found(rw)
        hours = rw['growth']['founded'][-1]['travel_hours']
        want = sum(materials.daily_need(x) * hours // 24 for x in needs)
        got = _totals(wn)
        foods = set(materials.foods(goods))
        for m, q in goods.items():
            if m in foods:
                self.assertLessEqual(got.get(m, 0), q, m)
            else:
                self.assertEqual(got.get(m, 0), q, m)  # nothing but food is used up on the road
        arrived = sum(materials.kcal(m, got.get(m, 0)) for m in foods)
        left = sum(materials.kcal(m, goods[m]) for m in foods)
        self.assertGreaterEqual(left - arrived, want)  # at least the journey's food is gone (whole grams round up)
        self.assertLess(left - arrived, want + 200 * len(needs))
        self.assertGreaterEqual(sum(t['kcal'] for t in wn['travelling'].values()), want - len(needs))
        people.validate(ws)
        people.validate(wn)
        T.validate(rw)  # every settlement's books still balance

    def test_the_party_cannot_act_and_does_not_grow_hungrier_until_it_arrives(self):
        rw = copy.deepcopy(self.rw)
        ws, wn, new, *_ = self._found(rw)
        hours = rw['growth']['founded'][-1]['travel_hours']
        party = sorted(p for p, v in wn['people'].items() if v['alive'])
        self.assertEqual(sorted(wn['travelling']), party)
        for p in party:
            self.assertEqual(wn['away'][p], wn['seconds'] + hours * 3600)
            self.assertEqual(wn['people'][p]['location'], 'on the road')
        self.assertTrue(set(party) <= M._tied(wn))
        frozen = {p: (wn['people'][p]['health'], wn['people'][p]['days_starving'], wn['people'][p]['today_kcal']) for p in party}
        stock = _totals(wn)
        if hours > 1:
            people.advance(wn, (hours - 1) * 3600)
            for p in party:
                self.assertIn(p, wn['away'])
                self.assertEqual((wn['people'][p]['health'], wn['people'][p]['days_starving'], wn['people'][p]['today_kcal']), frozen[p])
            after = _totals(wn)
            for m in materials.foods(stock):
                self.assertEqual(after.get(m, 0), stock[m], m)  # nobody ate from the stores while on the road
        people.advance(wn, 2 * 3600)
        for p in party:
            self.assertNotIn(p, wn['away'])
            self.assertNotEqual(wn['people'][p]['location'], 'on the road')
        self.assertNotIn('travelling', wn)
        people.validate(wn)

    def test_a_party_with_no_food_still_goes(self):
        rw = copy.deepcopy(self.rw)
        ws, wn, new, *_ = self._found(rw, empty=True)
        self.assertEqual(sum(t['kcal'] for t in wn['travelling'].values()), 0)
        self.assertEqual(len(wn['away']), len(wn['travelling']))
        T.validate(rw)

    def test_the_reason_is_recorded(self):
        rw = copy.deepcopy(self.rw)
        ws, wn, new, *_ = self._found(rw)
        rec = rw['growth']['records'][-1] if rw['growth']['records'][-1]['kind'] == 'settlement founded' else \
            next(x for x in reversed(rw['growth']['records']) if x['kind'] == 'settlement founded')
        self.assertIn('on the road for', rec['reason'])

    def test_earlier_profiles_found_as_before(self):
        rw = copy.deepcopy(self.old)
        ws, wn, new, goods, kcal, needs = self._found(rw)
        self.assertNotIn('travelling', wn)
        self.assertFalse(wn['away'])
        self.assertNotIn('travel_hours', rw['growth']['founded'][-1])
        got = _totals(wn)
        for m, q in goods.items():
            self.assertEqual(got.get(m, 0), q, m)

    def test_the_new_settlement_lives_on_after_the_journey(self):
        rw = copy.deepcopy(self.rw)
        ws, wn, new, *_ = self._found(rw)
        count = sum(1 for p in wn['people'].values() if p['alive'])
        a, b = copy.deepcopy(rw), copy.deepcopy(rw)
        SB.one_at_a_time(a, 10, tally, {})
        SB.advance(b, 10, tally, {}, workers=3)
        self.assertEqual(SB.fingerprint(a), SB.fingerprint(b))  # side by side gives the same
        wa = a['places'][new]['world']
        self.assertNotIn('travelling', wa)
        self.assertEqual(sum(1 for p in wa['people'].values() if p['alive']), count)  # nobody lost on the road
        T.validate(a)


if __name__ == '__main__':
    unittest.main()
