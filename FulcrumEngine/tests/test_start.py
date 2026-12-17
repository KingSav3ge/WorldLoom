"""start-1 (the user, 13 December 2026: "Settlements established by the game at world generation should start with X
amount of currency and X amount of resources/tools/clothes/animals"; chose "A year in hand")."""
import _engine_path  # noqa: F401
import copy
import unittest

import money
import people
import settlement_gen
import start

DAY = 86400


def _world(rule='start-1', land='land-3'):
    cast = settlement_gen.generate(7, 120)
    cast['rules'] = {**cast.get('rules', {}), 'land': land}
    if rule:
        cast['rules']['start'] = rule
    cast['site'] = {'arable_m2': 2_000_000}
    return people.build(cast)


class StartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = _world()
        cls.plain = _world(None)
        cls.prof = start.data()['profiles']['start-1']

    def test_the_treasury_starts_with_a_years_costs(self):
        self.assertEqual(self.plain['stocks']['treasury'].get('money', 0), 0)
        self.assertEqual(self.w['stocks']['treasury']['money'], start.treasury_year(self.w))
        officers = sum(1 for p in self.w['people'].values() if p['job'] in ('constable', 'clerk'))
        self.assertGreaterEqual(self.w['stocks']['treasury']['money'], officers * 12 * 365)

    def test_poor_households_start_with_sixty_farthings(self):
        poor = [h for h, v in self.w['households'].items() if v.get('wealth_class') == 'poor' and people.living(self.w, h)]
        self.assertTrue(poor)
        self.assertTrue(all(self.w['stocks'][h].get('money', 0) >= 60 for h in poor))
        self.assertTrue(any(self.plain['stocks'][h].get('money', 0) < 60 for h in poor))

    def test_everyone_has_cloth(self):
        for h in self.w['households']:
            n = len(people.living(self.w, h))
            self.assertGreaterEqual(self.w['stocks'][h].get('cloth', 0), 2000 * n)

    def test_a_trade_holds_thirty_days_of_materials_and_coin_for_thirty_more(self):
        baker = next(p['household'] for p in self.w['people'].values() if p['alive'] and p['job'] == 'baker')
        need = start.craft_inputs(self.w, 'baker', self.prof)
        self.assertEqual(need['flour'], 260000)
        self.assertGreaterEqual(self.w['stocks'][baker]['flour'], need['flour'])
        worth = sum(money.price(m, q, self.w['currency']) for m, q in need.items())
        self.assertGreaterEqual(self.w['stocks'][baker]['money'] - self.plain['stocks'][baker].get('money', 0), worth)

    def test_fresh_materials_come_as_coin(self):
        butcher = next(p['household'] for p in self.w['people'].values() if p['alive'] and p['job'] == 'butcher')
        self.assertEqual(self.w['stocks'][butcher].get('fresh_meat', 0), self.plain['stocks'][butcher].get('fresh_meat', 0))
        self.assertGreater(self.w['stocks'][butcher]['money'], self.plain['stocks'][butcher].get('money', 0))

    def test_the_books_balance_and_a_world_without_the_rule_is_unchanged(self):
        w = copy.deepcopy(self.w)
        people.advance(w, 2 * DAY)
        people.validate(w)
        self.assertNotIn('start', self.plain)
