"""Settlements side by side (side_by_side.py, 14 December 2026): several processor cores give exactly what one
gives. Each check runs the same small region twice, one settlement at a time and side by side, and compares
everything: every person, stock, ledger, record and log."""
import _engine_path  # noqa: F401
import collections
import copy
import unittest

import people
import region
import region_settlement as RS
import region_trade as T
import settlement_gen
import side_by_side as SB

RULES = {'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2', 'plots': 'plots-2', 'feasts': 'feast-1'}


def tally(sid, rs, memo):
    """An end-of-day function as a run tool would give: it looks at its own settlement only."""
    w = rs['world']
    counts = memo.setdefault('counts', collections.Counter())
    counts['days'] += 1
    counts['alive'] += sum(1 for p in w['people'].values() if p['alive'])
    counts['short'] += sum(1 for h in w['households'] if people.living(w, h) and people.food_days_x10(w, h) < 50)
    memo.setdefault('seen', set()).update(w['people'])


def small_region(seed, settle, carrier, households=(12, 8, 7, 9, 6)):
    r = region.generate(seed, 'hundred', kind='vale')
    n = r['side_cells']
    cells = [2 * n + 2, 2 * n + n - 3, (n - 3) * n + 2, (n - 3) * n + n - 3, (n // 2) * n + n // 2]
    ids = ['a', 'b', 'c', 'd', 'e'][:len(households)]
    r['settlements'] = [{'id': sid, 'name': sid.upper() + 'ford', 'level': 'town' if sid in ('a', 'd') else 'hamlet',
                         'cell': cell, 'people': 4 * hh, 'x': cell % n, 'y': cell // n}
                        for sid, cell, hh in zip(ids, cells, households)]
    r['roads'] = [{'from': 'a', 'to': 'b', 'km': 6}, {'from': 'a', 'to': 'e', 'km': 5}, {'from': 'd', 'to': 'c', 'km': 7}]
    places = {}
    for sid, cell, hh in zip(ids, cells, households):
        cast = settlement_gen.generate(f'{seed}-{sid}', hh)
        cast['rules'] = dict(RULES)
        places[sid] = (cast, cell)
    rw = RS.found_all(r, places, profile=settle)
    T.start(rw, carrier)
    return rw


def starve(rw, sid, n):
    """Empty the food of n households that have already been short for four weeks, so that hunger sets them
    moving within days."""
    import materials
    w = rw['places'][sid]['world']
    done = 0
    for hid in sorted(w['households']):
        if done < n and w['households'][hid]['auto'] and people.living(w, hid):
            for m in materials.foods(w['stocks'][hid]):
                people._consume(w, hid, m, w['stocks'][hid][m])
            rw['migration']['short_run'].setdefault(sid, {})[hid] = 28
            done += 1


class SideBySideTest(unittest.TestCase):
    def _both(self, rw, days, workers=3, parts=None):
        a, b = copy.deepcopy(rw), copy.deepcopy(rw)
        ma, mb = {}, {}
        SB.one_at_a_time(a, days, tally, ma)
        with SB.Team(workers) as team:
            for n in parts or [days]:
                team.advance(b, n, tally, mb)
            counted = dict(team.days)
        T.validate(b)
        self.assertEqual(a, b)
        self.assertEqual(SB.fingerprint(a), SB.fingerprint(b))  # order within dictionaries and lists too
        self.assertEqual(ma, mb)
        self.assertEqual(list(ma), list(mb))
        return b, counted

    def test_same_result_through_visit_days_a_month_start_and_moves(self):
        rw = small_region('sbs-1', 'region-settle-4', 'carrier-2')
        starve(rw, 'b', 8)
        b, counted = self._both(rw, 40)
        self.assertEqual(counted['one_at_a_time'], 0)
        self.assertEqual(counted['side_by_side'], 40)
        self.assertLess(counted['brought_home'], 40)  # most days nothing had to cross between settlements
        self.assertTrue(b['migration']['moves'], 'the check should include people moving between settlements')
        self.assertTrue(any(c['stats']['visits'] for c in b['trade']['carriers'].values()))

    def test_same_result_with_teams_taxes_and_support(self):
        rw = small_region('sbs-2', 'region-settle-6', 'carrier-6')
        starve(rw, 'c', 7)
        b, counted = self._both(rw, 36, workers=4, parts=[10, 26])  # two calls with one team: the helpers are reused
        self.assertEqual(counted['one_at_a_time'], 0)

    def test_same_result_with_the_duchy_rule_sets_of_15_december(self):
        # travel on the road, town taxes by class, town jobs, a year in hand, beggars and kitchens, custom for crafts
        global RULES
        keep = RULES
        RULES = {**keep, 'livestock': 'livestock-3', 'land': 'land-3', 'start': 'start-1', 'poor': 'poor-1',
                 'custom': 'custom-1'}
        try:
            rw = small_region('sbs-5', 'region-settle-10', 'carrier-6')
        finally:
            RULES = keep
        starve(rw, 'c', 7)
        b, counted = self._both(rw, 36, workers=4)
        self.assertEqual(counted['one_at_a_time'], 0)
        self.assertTrue(any('custom' in rs['world'] for rs in b['places'].values()))

    def test_same_result_with_carriers_selling_town_goods(self):
        # carrier-7 and custom-3 (the user, 16 December 2026): cloth, leather and ale from the towns to the villages
        global RULES
        keep = RULES
        RULES = {**keep, 'livestock': 'livestock-3', 'land': 'land-3', 'start': 'start-1', 'poor': 'poor-1',
                 'custom': 'custom-3'}
        try:
            rw = small_region('sbs-6', 'region-settle-10', 'carrier-7')
        finally:
            RULES = keep
        for sid in ('a', 'd'):  # the towns have cloth and ale to sell
            w = rw['places'][sid]['world']
            hid = next(h for h in sorted(w['households']) if people.living(w, h))
            w['people'][people.living(w, hid)[0]]['job'] = 'weaver'
            people._produce(w, hid, 'cloth', 60_000)
        for sid in ('b', 'c', 'e'):  # the villages have worn their cloth out and have coin
            w = rw['places'][sid]['world']
            for hid in sorted(w['households']):
                if w['stocks'][hid].get('cloth'):
                    people._consume(w, hid, 'cloth', w['stocks'][hid]['cloth'])
                people._produce(w, hid, 'money', 200)
        b, counted = self._both(rw, 36, workers=4)
        self.assertEqual(counted['one_at_a_time'], 0)
        sold = sum(rs['world'].get('custom', {}).get('stats', {}).get('sold_to_carrier_cloth', 0) for rs in b['places'].values())
        bought = sum(rs['world'].get('custom', {}).get('stats', {}).get('bought_from_carrier_cloth', 0) for rs in b['places'].values())
        self.assertGreater(sold, 0)
        self.assertGreater(bought, 0)
        self.assertNotIn('cloth', b['trade']['carriers']['a']['ledger'].get('abroad_out', {}))

    def test_the_callers_own_objects_stay_in_use(self):
        rw = small_region('sbs-3', 'region-settle-4', 'carrier-2', households=(8, 6, 6))
        rs, world, carrier = rw['places']['b'], rw['places']['b']['world'], rw['trade']['carriers']['a']
        SB.advance(rw, 3, workers=2)
        self.assertIs(rw['places']['b'], rs)
        self.assertIs(rw['places']['b']['world'], world)
        self.assertIs(rw['trade']['carriers']['a'], carrier)
        self.assertIs(rs['region'], rw['region'])
        self.assertEqual(world['seconds'], 3 * 86400)

    def test_one_core_or_no_carriers_runs_one_at_a_time(self):
        rw = small_region('sbs-3', 'region-settle-4', 'carrier-2', households=(8, 6, 6))
        a, b = copy.deepcopy(rw), copy.deepcopy(rw)
        T.advance(a, 2)
        with SB.Team(1) as team:
            team.advance(b, 2)
            self.assertEqual(team.days, {'side_by_side': 0, 'brought_home': 0, 'one_at_a_time': 2})
        self.assertEqual(SB.fingerprint(a), SB.fingerprint(b))
        del rw['trade']
        a, b = copy.deepcopy(rw), copy.deepcopy(rw)
        RS.advance_all(a, 2)
        SB.advance(b, 2, workers=3)
        self.assertEqual(SB.fingerprint(a), SB.fingerprint(b))

    def test_a_circuit_is_kept_whole_on_visit_days(self):
        rw = small_region('sbs-4', 'region-settle-4', 'carrier-2')
        plan = SB.Team(3)._plan(rw)
        for hub, members in rw['trade']['circuits'].items():
            self.assertEqual(len({plan['visit'][m] for m in members}), 1, hub)
        self.assertGreater(len(set(plan['ordinary'].values())), 2)  # on other days they are spread over every helper

    def test_carrier_records_merge_in_the_order_one_process_writes_them(self):
        rw = {'trade': {'records': [{'day': 1, 'kind': 'old', 'hub': 'a'}]}}
        one = [{'day': 2, 'kind': 'lost a beast'}, {'day': 2, 'kind': 'traded', 'hub': 'd'},
               {'day': 9, 'kind': 'traded', 'hub': 'd'}]
        two = [{'day': 2, 'kind': 'traded', 'hub': 'a'}, {'day': 9, 'kind': 'idle', 'hub': 'a'}]
        SB.Team._merge_records(rw, [one, two])
        self.assertEqual([(x['day'], x['kind'], x.get('hub')) for x in rw['trade']['records']],
                         [(1, 'old', 'a'), (2, 'traded', 'a'), (2, 'lost a beast', None), (2, 'traded', 'd'),
                          (9, 'idle', 'a'), (9, 'traded', 'd')])

    def test_fingerprint_sees_order_and_values(self):
        self.assertEqual(SB.fingerprint({'a': [1, {2, 3}]}), SB.fingerprint({'a': [1, {3, 2}]}))
        self.assertNotEqual(SB.fingerprint({'a': 1, 'b': 2}), SB.fingerprint({'b': 2, 'a': 1}))
        self.assertNotEqual(SB.fingerprint({'a': 1}), SB.fingerprint({'a': True}))


if __name__ == '__main__':
    unittest.main()
