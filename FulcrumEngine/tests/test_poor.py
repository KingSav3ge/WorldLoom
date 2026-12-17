"""poor-1 (the user, 13 December 2026: beggars, alms by generosity, soup kitchens and poor houses wherever there is a
church, with services that vary by the settlement's means)."""
import _engine_path  # noqa: F401
import copy
import unittest

import materials
import people
import poor
import settlement_gen

DAY = 86400


def _world(rule='poor-1'):
    cast = settlement_gen.generate(7, 60)
    cast['rules'] = {**cast.get('rules', {}), 'labour': 'labour-1', 'cooking': 'cook-split-1', 'economy': 'trade-2'}
    if rule:
        cast['rules']['poor'] = rule
    return people.build(cast)


def _empty(w, hid):
    for m in list(materials.foods(w['stocks'][hid])):
        people._consume(w, hid, m, w['stocks'][hid][m])


def _coin(w):
    return sum(s.get('money', 0) for s in w['stocks'].values())


class PoorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = _world()
        cls.prof = poor.data()['profiles']['poor-1']

    def _hungry(self, w, proud=False):
        hid = next(h for h in sorted(w['households']) if len(people.living(w, h)) >= 2 and not poor._worked(w, h))
        _empty(w, hid)
        for q in people.living(w, hid):
            w['people'][q]['traits']['pride'] = 90 if proud else 20
        return hid

    def test_a_hungry_workless_family_begs_and_generous_households_give(self):
        w = copy.deepcopy(self.base)
        hid = self._hungry(w)
        coin, before = _coin(w), w['stocks'][hid].get('money', 0)
        food = people.food_kcal(w, hid)
        poor.beg(w, self.prof['begging'])
        self.assertEqual(_coin(w), coin)
        self.assertTrue(w['stocks'][hid].get('money', 0) > before or people.food_kcal(w, hid) > food)
        self.assertGreater(w['decision_counts'].get('begged', 0), 0)
        people.validate(w)

    def test_a_giver_gives_once_a_week(self):
        w = copy.deepcopy(self.base)
        hid = self._hungry(w)
        poor.beg(w, self.prof['begging'])
        first = w['stocks'][hid].get('money', 0), people.food_kcal(w, hid)
        poor.beg(w, self.prof['begging'])
        self.assertEqual((w['stocks'][hid].get('money', 0), people.food_kcal(w, hid)), first)
        w['seconds'] += 7 * DAY
        poor.beg(w, self.prof['begging'])
        self.assertNotEqual((w['stocks'][hid].get('money', 0), people.food_kcal(w, hid)), first)

    def test_the_proud_do_not_beg(self):
        w = copy.deepcopy(self.base)
        hid = self._hungry(w, proud=True)
        self.assertNotIn(hid, poor.beggars(w, self.prof['begging']))

    def test_only_the_generous_with_plenty_give(self):
        w = copy.deepcopy(self.base)
        hid = self._hungry(w)
        for p in w['people'].values():
            p['traits']['generosity'] = 50
        before = w['stocks'][hid].get('money', 0), people.food_kcal(w, hid)
        poor.beg(w, self.prof['begging'])
        self.assertEqual((w['stocks'][hid].get('money', 0), people.food_kcal(w, hid)), before)

    def test_services_vary_by_means(self):
        w = copy.deepcopy(self.base)
        spec = self.prof['kitchen']
        n = sum(1 for h in w['households'] if people.living(w, h))
        w['stocks']['treasury']['money'] = 0
        self.assertIsNone(poor.means(w, spec))
        people._produce(w, 'treasury', 'money', 5 * n)
        self.assertEqual(poor.means(w, spec)['meal_permille_of_day'], 250)
        people._produce(w, 'treasury', 'money', 10 * n)
        self.assertTrue(poor.means(w, spec)['poor_house'])
        w['layout']['buildings'] = {k: b for k, b in w['layout']['buildings'].items()
                                    if b['type'] not in spec['needs_any_building']}
        self.assertIsNone(poor.means(w, spec))

    def test_the_kitchen_feeds_the_hungry_within_a_tenth_of_the_treasury_a_month(self):
        w = copy.deepcopy(self.base)
        hid = self._hungry(w)
        n = sum(1 for h in w['households'] if people.living(w, h))
        people._produce(w, 'treasury', 'money', 20 * n)
        start_coin, coin = w['stocks']['treasury']['money'], _coin(w)
        poor.kitchen(w, self.prof['kitchen'])
        self.assertGreater(people.food_kcal(w, hid), 0)
        self.assertLessEqual(people.food_kcal(w, hid), people.daily_need(w, hid))
        self.assertEqual(_coin(w), coin)
        self.assertLessEqual(start_coin - w['stocks']['treasury']['money'], start_coin // 10 + 50)
        people.validate(w)

    def test_a_family_long_without_work_goes_to_the_poor_house_and_leaves_when_hired(self):
        w = copy.deepcopy(self.base)
        hid = self._hungry(w)
        n = sum(1 for h in w['households'] if people.living(w, h))
        people._produce(w, 'treasury', 'money', 50 * n)
        if not any(b['type'] == 'almshouse' for b in w['layout']['buildings'].values()):
            w['layout']['buildings']['alms-test'] = {'type': 'almshouse', 'owner': 'community', 'condition': 100}
        poor._state(w)['workless'][hid] = 29
        poor.kitchen(w, self.prof['kitchen'])
        self.assertIn(hid, w['poor']['house'])
        self.assertIn(hid, w['labour']['almshouse'])
        w['labour']['hires'][people.living(w, hid)[0]] = 'someone'
        poor.kitchen(w, self.prof['kitchen'])
        self.assertNotIn(hid, w['poor']['house'])
        self.assertNotIn(hid, w['labour']['almshouse'])

    def test_a_world_without_the_rule_is_unchanged(self):
        w = _world(None)
        people.advance(w, DAY)
        self.assertNotIn('poor', w)

    def test_days_run_and_the_books_balance(self):
        w = copy.deepcopy(self.base)
        self._hungry(w)
        people.advance(w, 3 * DAY)
        people.validate(w)
