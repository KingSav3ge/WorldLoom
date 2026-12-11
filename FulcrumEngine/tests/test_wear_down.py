"""The user's answers on the duchy wear-down (10 December 2026): taxes (a household due everywhere, region-settle-6,
and a carrier toll, carrier-5), the largest settlement supporting the smaller (region-settle-6), and home-plot cuts
that do not multiply (plots-3, PROPOSED)."""
import _engine_path  # noqa: F401
import copy
import unittest

import people as P
import plots
import region
import region_growth as G
import region_settlement as RS
import region_trade as T
import settlement_gen


def _coin(rw):
    return sum(s.get('money', 0) for rs in rw['places'].values() for s in rs['world']['stocks'].values())


class WearDownTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = region.generate('wd', 'hundred', kind='vale')
        n = r['side_cells']
        cells = (2 * n + 2, (n - 3) * n + n - 3)
        casts = [settlement_gen.generate('wd-a', 14), settlement_gen.generate('wd-b', 6)]
        for c in casts:
            c['rules'] = {'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2', 'plots': 'plots-2'}
        r['settlements'] = [{'id': 'a', 'name': 'Ash', 'level': 'town', 'cell': cells[0], 'people': 50,
                             'x': cells[0] % n, 'y': cells[0] // n},
                            {'id': 'b', 'name': 'Bur', 'level': 'hamlet', 'cell': cells[1], 'people': 20,
                             'x': cells[1] % n, 'y': cells[1] // n}]
        cls.rw = RS.found_all(r, {'a': (casts[0], cells[0]), 'b': (casts[1], cells[1])}, profile='region-settle-6')

    def test_every_household_pays_the_due_even_with_a_market(self):
        rw = copy.deepcopy(self.rw)
        big = G._largest(rw)
        w = rw['places'][big]['world']
        payers = [h for h in w['households'] if w['households'][h]['auto'] and P.living(w, h)
                  and w['stocks'][h].get('money', 0) > 0]
        before, total = w['stocks']['treasury'].get('money', 0), _coin(rw)
        G._hamlet_due(rw, RS.data()['profiles']['region-settle-6']['household_due'])
        self.assertGreaterEqual(w['stocks']['treasury']['money'] - before, len(payers))
        self.assertEqual(_coin(rw), total)
        self.assertGreater(w['decision_counts'].get('household_due', 0), 0)

    def test_the_largest_pays_for_relief_in_the_smaller(self):
        rw = copy.deepcopy(self.rw)
        big = G._largest(rw)
        small = next(s for s in rw['places'] if s != big)
        wb, ws = rw['places'][big]['world'], rw['places'][small]['world']
        wb['stocks']['treasury']['money'] = 100_000
        ws['stocks']['treasury']['money'] = 0
        for h in ws['households']:  # everyone in the small place has run out of food
            for m in list(ws['stocks'][h]):
                if m != 'money' and ws['stocks'][h][m] and m in P.materials.foods(ws['stocks'][h]):
                    ws['stocks'][h][m] = 0
        total = _coin(rw)
        spec = RS.data()['profiles']['region-settle-6']['largest_supports']
        G._largest_supports(rw, spec)
        got = ws['stocks']['treasury']['money']
        self.assertGreater(got, 0)
        self.assertLessEqual(got, 100_000 * spec['max_permille_of_treasury_per_month'] // 1000)
        self.assertEqual(wb['stocks']['treasury']['money'], 100_000 - got)
        self.assertEqual(_coin(rw), total)
        self.assertGreater(ws['decision_counts'].get('support_received', 0), 0)

    def test_no_support_when_nobody_is_hungry(self):
        rw = copy.deepcopy(self.rw)
        big = G._largest(rw)
        wb = rw['places'][big]['world']
        wb['stocks']['treasury']['money'] = 100_000
        for rs in rw['places'].values():
            w = rs['world']
            for h in w['households']:
                w['stocks'][h]['wheat'] = w['stocks'][h].get('wheat', 0) + 10_000_000
        G._largest_supports(rw, RS.data()['profiles']['region-settle-6']['largest_supports'])
        self.assertEqual(wb['stocks']['treasury']['money'], 100_000)

    def test_the_carrier_pays_a_toll(self):
        rw = copy.deepcopy(self.rw)
        T.start(rw, 'carrier-5')
        tolls = 0
        for _ in range(8):
            T.advance(rw, 1)
            tolls = sum(rs['world']['decision_counts'].get('carrier_toll', 0) for rs in rw['places'].values())
            if tolls:
                break
        self.assertGreater(tolls, 0)
        T.validate(rw)

    def test_carrier_4_takes_no_toll(self):
        self.assertNotIn('settlement_toll', T.data()['profiles']['carrier-4'])
        self.assertIn('settlement_toll', T.data()['profiles']['carrier-5'])

    def test_earlier_profiles_keep_their_meaning(self):
        p5 = RS.data()['profiles']['region-settle-5']
        self.assertNotIn('household_due', p5)
        self.assertNotIn('largest_supports', p5)


class Plots3Test(unittest.TestCase):
    def _limits(self, profile, **kw):
        spec = plots.data()['profiles'][profile]
        args = dict(wealth='poor', able=1, level='city', short_days=0, hay_short=False)
        args.update(kw)
        return plots.limits(spec, spec['allowances']['longhouse'], **args)[0]

    def test_cuts_multiply_under_plots_2(self):
        self.assertEqual(self._limits('plots-2')['cow'], 0)

    def test_only_the_largest_cut_under_plots_3(self):
        out = self._limits('plots-3', wealth='comfortable', able=3)
        self.assertEqual(out['cow'], 1)  # a city halves the 2 cows, once
        out = self._limits('plots-3', wealth='comfortable', able=3, level='hamlet')
        self.assertEqual(out['cow'], 2)

    def test_a_home_keeps_one_of_each_animal_it_may_keep(self):
        out = self._limits('plots-3', short_days=30, hay_short=True)
        self.assertEqual(out['cow'], 1)
        self.assertGreaterEqual(out['goat'], 1)
        self.assertGreaterEqual(out['hen'], 1)
        spec = plots.data()['profiles']['plots-3']
        hovel = plots.limits(spec, spec['allowances']['hovel'], wealth='poor', able=1, level='city')[0]
        self.assertEqual(hovel['cow'], 0)  # a hovel may keep no cow, so the floor gives none


if __name__ == '__main__':
    unittest.main()
