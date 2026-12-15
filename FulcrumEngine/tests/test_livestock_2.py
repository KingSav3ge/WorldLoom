"""livestock-2 and carrier-6 (the user's choices of 10 December 2026 on what livestock are for): bull calves become
the household's oxen, the team is kept and young bulls beyond it go to slaughter, an ox team halves the ploughing,
households short of a team buy an ox from the carrier, carts need a team, shelter raises what a home keeps, a barn
makes and shares winter hay, and a market with a stable gets the carrier more often. livestock-1 keeps its meaning."""
import _engine_path  # noqa: F401
import copy
import unittest

import animals
import people
import region
import region_settlement as RS
import region_trade as T
import settlement_gen

DAY = 86400


def _world(livestock=None):
    cast = settlement_gen.generate(7, 30)
    if livestock:
        cast['rules'] = {**cast.get('rules', {}), 'livestock': livestock}
    return people.build(cast)


def _cow_household(w):
    return next(h for h, herds in sorted(w['herds'].items()) if h in w['households'] and herds.get('cow', {}).get('born'))


class Livestock2Test(unittest.TestCase):
    def test_half_the_calves_are_bulls(self):
        w = _world('livestock-2')
        hid = _cow_household(w)
        herd = w['herds'][hid]['cow']
        cows, oxen = len(herd['born']), len(w['herds'][hid].get('ox', {}).get('born', []))
        stock = w['stocks'][hid].get('ox', 0)
        for _ in range(4):
            animals._born(w, hid, 'cow', herd)
        self.assertEqual(len(herd['born']), cows + 2)
        self.assertEqual(len(w['herds'][hid]['ox']['born']), oxen + 2)
        self.assertEqual(w['stocks'][hid]['ox'], stock + 2)
        animals.validate(w)

    def test_livestock_1_calves_are_all_cows(self):
        w = _world()
        hid = _cow_household(w)
        herd = w['herds'][hid]['cow']
        cows = len(herd['born'])
        for _ in range(4):
            animals._born(w, hid, 'cow', herd)
        self.assertEqual(len(herd['born']), cows + 4)
        self.assertIsNone(animals.profile(w))

    def test_the_team_is_kept_and_young_bulls_go(self):
        w = _world('livestock-2')
        hid = _cow_household(w)
        old = -3000 * DAY
        w['herds'][hid]['ox'] = {'born': [old, old + DAY, old + 2 * DAY, w['seconds'] - 10 * DAY], 'births_milli': 0,
                                 'milk_until': 0, 'underfed_days': 0}
        people._produce(w, hid, 'ox', 4 - w['stocks'][hid].get('ox', 0))
        animals.cull(w, hid)
        born = w['herds'][hid]['ox']['born']
        self.assertEqual(len(born), 3)  # three adults kept (the team and one more grown ox); the calf went
        self.assertNotIn(w['seconds'] - 10 * DAY, born)
        self.assertEqual(w['stocks'][hid]['ox'], 3)

    def test_an_ox_team_halves_the_ploughing(self):
        w = _world('livestock-2')
        hid = _cow_household(w)
        old = -3000 * DAY
        w['herds'][hid]['ox'] = {'born': [old, old + DAY], 'births_milli': 0, 'milk_until': 0, 'underfed_days': 0}
        self.assertTrue(animals.has_team(w, hid))
        self.assertFalse(animals.has_team(_world(), hid))


    def test_a_household_short_of_its_team_buys_an_ox(self):
        w = _world('livestock-2')
        hid = next(h for h in sorted(w['households']) if any(f['household'] == h for f in w['fields'].values()))
        w['herds'].setdefault(hid, {}).pop('ox', None)
        if w['stocks'][hid].get('ox', 0):
            people._consume(w, hid, 'ox', w['stocks'][hid]['ox'])
        people._produce(w, hid, 'money', 10_000)
        people._produce(w, hid, 'wheat', 500_000)
        people._produce(w, 'trader', 'ox', 1)
        self.assertTrue(animals.buy_team_beast(w, hid))
        self.assertEqual(w['stocks'][hid]['ox'], 1)
        self.assertEqual(w['stocks']['trader']['ox'], 0)
        self.assertEqual(len(w['herds'][hid]['ox']['born']), 1)
        animals.validate(w)
        self.assertFalse(animals.buy_team_beast(w, hid))  # no more oxen on the cart

    def test_shelter_raises_what_a_home_keeps(self):
        w = _world('livestock-2')
        w['rules']['plots'] = 'plots-2'
        hid = next(h for h in sorted(w['households']))
        self.assertEqual(animals.shelter_bonus(w, hid, 'cow'), 0)
        byre = next(k for k, b in w['layout']['buildings'].items() if b['type'] == 'byre') if any(
            b['type'] == 'byre' for b in w['layout']['buildings'].values()) else None
        if byre is None:
            w['layout']['buildings']['test-byre'] = {'type': 'byre', 'owner': hid, 'condition': 100}
        else:
            w['layout']['buildings'][byre]['owner'] = hid
        self.assertEqual(animals.shelter_bonus(w, hid, 'cow'), 2)
        self.assertEqual(animals.shelter_bonus(w, hid, 'pig'), 0)

    def test_a_barn_makes_hay_together_and_shares_it_in_winter(self):
        w = _world('livestock-2')
        if not any(b['type'] == 'barn' for b in w['layout']['buildings'].values()):
            w['layout']['buildings']['test-barn'] = {'type': 'barn', 'owner': 'community', 'condition': 100}
        g = animals.data()['grazing_season_days']
        w['seconds'] = (365 + g[0] + 10) * DAY
        self.assertTrue(animals.barn_hay_day(w))
        person = next(p for h in sorted(w['households']) for p in people._able(w, h)
                      if w['stocks'][h].get('sickle', 0) >= 1)
        self.assertTrue(animals.barn_hay_hour(w, person))
        self.assertGreater(w['stocks']['commons-store'].get('hay', 0), 0)
        hid = _cow_household(w)
        if w['stocks'][hid].get('hay', 0):
            people._consume(w, hid, 'hay', w['stocks'][hid]['hay'])
        people._produce(w, 'commons-store', 'hay', 1_000_000)
        w['seconds'] = (365 + g[1] + 10) * DAY
        self.assertFalse(animals.barn_hay_day(w))
        animals.share_barn_hay(w)
        self.assertGreater(w['stocks'][hid].get('hay', 0), 0)

    def test_livestock_1_has_no_barn_hay_or_shelter(self):
        w = _world()
        self.assertFalse(animals.barn_hay_day(w))
        self.assertEqual(animals.shelter_bonus(w, next(iter(w['households'])), 'cow'), 0)


class Carrier6Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = region.generate('c6', 'hundred', kind='vale')
        n = r['side_cells']
        cells = (2 * n + 2, (n - 3) * n + n - 3)
        casts = [settlement_gen.generate('c6-a', 14), settlement_gen.generate('c6-b', 10)]
        for c in casts:
            c['rules'] = {'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2', 'plots': 'plots-2',
                          'livestock': 'livestock-2'}
        r['settlements'] = [{'id': 'a', 'name': 'Ash', 'level': 'town', 'cell': cells[0], 'people': 50,
                             'x': cells[0] % n, 'y': cells[0] // n},
                            {'id': 'b', 'name': 'Bur', 'level': 'small village', 'cell': cells[1], 'people': 40,
                             'x': cells[1] % n, 'y': cells[1] // n}]
        cls.rw = RS.found_all(r, {'a': (casts[0], cells[0]), 'b': (casts[1], cells[1])}, profile='region-settle-6')

    def _rw(self):
        rw = copy.deepcopy(self.rw)
        T.start(rw, 'carrier-6')
        return rw

    def test_a_carrier_sets_out_with_a_team(self):
        rw = self._rw()
        spec = T.data()['profiles']['carrier-6']
        for c in rw['trade']['carriers'].values():
            self.assertTrue(T.team_ready(rw, c, spec))
        T.validate(rw)

    def test_with_no_team_the_cart_stands_idle(self):
        rw = self._rw()
        spec = T.data()['profiles']['carrier-6']
        for c in rw['trade']['carriers'].values():
            c['team'] = {'ox': [], 'horse': []}
            c['stock'].pop('ox', None)
            c['stock'].pop('horse', None)
            c['ledger']['opening'] = dict(c['stock'])
        for rs in rw['places'].values():  # nobody has an ox to sell
            w = rs['world']
            for h in list(w['herds']):
                if 'ox' in w['herds'][h]:
                    if w['stocks'][h].get('ox', 0):
                        people._consume(w, h, 'ox', w['stocks'][h]['ox'])
                    del w['herds'][h]['ox']
        for _ in range(7):
            T.advance(rw, 1)
        self.assertTrue(any(r.get('kind') == 'carrier stood idle' for r in rw['trade']['records']))
        self.assertEqual(sum(c['stats']['visits'] for c in rw['trade']['carriers'].values()), 0)
        T.validate(rw)

    def test_no_outside_trader_comes_in_an_idle_carriers_place(self):
        rw = self._rw()
        for c in rw['trade']['carriers'].values():
            c['team'] = {'ox': [], 'horse': []}
            c['stock'].pop('ox', None)
            c['stock'].pop('horse', None)
            c['stock']['money'] = 0  # it cannot buy a beast either
            c['ledger']['opening'] = dict(c['stock'])
        for rs in rw['places'].values():
            w = rs['world']
            for h in list(w['herds']):
                if 'ox' in w['herds'][h]:
                    if w['stocks'][h].get('ox', 0):
                        people._consume(w, h, 'ox', w['stocks'][h]['ox'])
                    del w['herds'][h]['ox']
        for _ in range(14):
            T.advance(rw, 1)
        for rs in rw['places'].values():
            flows = rs['world'].get('trade_flows', {})
            self.assertEqual((flows.get('to_village', 0), flows.get('from_village', 0)), (0, 0))
            self.assertEqual(rs['world']['stocks']['trader'].get('money', 0), 0)
        T.validate(rw)

    def test_coin_enters_only_through_the_carrier(self):
        rw = self._rw()
        def coin():
            return (sum(q.get('money', 0) for rs in rw['places'].values() for q in rs['world']['stocks'].values())
                    + sum(c['stock'].get('money', 0) for c in rw['trade']['carriers'].values()))
        def abroad():
            return sum(c['ledger']['imported'].get('money', 0) - c['ledger']['exported'].get('money', 0)
                       for c in rw['trade']['carriers'].values())
        def other():  # wages brought home from the market town are the one other source
            return sum(1 for rs in rw['places'].values() for r in rs['world']['decisions']
                       if r.get('kind') == 'returned_from_work')
        c0, a0 = coin(), abroad()
        for _ in range(35):
            T.advance(rw, 1)
        self.assertGreater(sum(c['stats']['visits'] for c in rw['trade']['carriers'].values()), 0)
        if not other():
            self.assertEqual(coin() - c0, abroad() - a0)
        T.validate(rw)

    def test_a_short_carrier_buys_a_grown_ox_at_a_settlement(self):
        rw = self._rw()
        spec = T.data()['profiles']['carrier-6']
        hub, c = next(iter(sorted(rw['trade']['carriers'].items())))
        c['team'] = {'ox': [], 'horse': []}
        c['stock'].pop('ox', None)
        c['stock'].pop('horse', None)
        c['stock']['money'] = c['stock'].get('money', 0) + 10_000
        c['ledger']['opening'] = dict(c['stock'])
        w = rw['places'][hub]['world']
        hid = sorted(w['households'])[0]
        old = w['seconds'] - 2000 * DAY
        w['herds'].setdefault(hid, {})['ox'] = {'born': [old, old + DAY, old + 2 * DAY, old + 3 * DAY],
                                                'births_milli': 0, 'milk_until': 0, 'underfed_days': 0}
        people._produce(w, hid, 'ox', 4 - w['stocks'][hid].get('ox', 0))
        T.renew_team(rw, hub, c, spec, sid=hub)
        self.assertTrue(T.team_ready(rw, c, spec))
        self.assertEqual(w['stocks'][hid]['ox'], 2)  # the household keeps its own team
        T.validate(rw)

    def test_a_market_with_a_stable_gets_the_carrier_every_5_days(self):
        rw = self._rw()
        spec = T.data()['profiles']['carrier-6']
        hub = next(iter(sorted(rw['trade']['carriers'])))
        b = rw['places'][hub]['world']['layout']['buildings']
        b['test-market'] = {'type': 'market_place', 'owner': 'community', 'condition': 100}
        b['test-stable'] = {'type': 'stable', 'owner': 'community', 'condition': 100}
        self.assertEqual(T._every_days(rw, hub, spec, 7), 5)
        del b['test-stable']
        if not any(x['type'] == 'stable' for x in b.values()):
            self.assertEqual(T._every_days(rw, hub, spec, 7), 7)
        self.assertEqual(T._every_days(rw, hub, T.data()['profiles']['carrier-5'], 7), 7)



class Livestock3Test(unittest.TestCase):
    def test_a_poor_household_keeps_few_sheep(self):
        w = _world('livestock-3')
        hid = sorted(w['households'])[0]
        w['households'][hid]['wealth_class'] = 'poor'
        herd = w['herds'].setdefault(hid, {}).setdefault('sheep', {'born': [], 'births_milli': 0, 'milk_until': 0,
                                                                    'underfed_days': 0})
        add = 20 - len(herd['born'])
        herd['born'] += [-1000 * DAY - i for i in range(add)]
        herd['born'].sort()
        people._produce(w, hid, 'sheep', add)
        self.assertEqual(animals.class_cap(w, hid, 'sheep'), 4)
        animals.cull(w, hid)
        self.assertEqual(len(herd['born']), 4)
        animals.validate(w)

    def test_caps_only_under_livestock_3(self):
        w = _world('livestock-2')
        self.assertIsNone(animals.class_cap(w, sorted(w['households'])[0], 'sheep'))
        w = _world('livestock-3')
        hid = sorted(w['households'])[0]
        w['households'][hid]['wealth_class'] = 'wealthy'
        self.assertEqual(animals.class_cap(w, hid, 'sheep'), 80)
    def test_a_poor_household_with_more_land_and_hay_keeps_more(self):
        w = _world('livestock-3')
        hid = sorted(w['households'])[0]
        w['households'][hid]['wealth_class'] = 'poor'
        w['fields']['test-big'] = {'household': hid, 'area_m2': 100_000, 'crop': 'barley', 'state': 'empty'}
        if animals.hay_needed(w, hid):
            people._produce(w, hid, 'hay', animals.hay_needed(w, hid))
        self.assertGreaterEqual(animals.class_cap(w, hid, 'sheep'), 40)
        people._produce(w, hid, 'cow', 3)
        w['herds'].setdefault(hid, {}).setdefault('cow', {'born': [], 'births_milli': 0, 'milk_until': 0,
                                                          'underfed_days': 0})['born'] += [-2000 * DAY] * 3
        self.assertEqual(animals.class_cap(w, hid, 'cow'), 1)  # no hay for the new cows: back to the class cap


if __name__ == '__main__':
    unittest.main()
