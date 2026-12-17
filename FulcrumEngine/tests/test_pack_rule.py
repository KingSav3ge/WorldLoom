"""User-adopted rise-needs-4 (16 December 2026): food is where someone carries it.

The founder packs up to four grain portions at the stores, eats from the pack when away at a meal
time, receives grain into the pack when away from the stores, and puts everything away on walking
home. See docs/engine/NEEDS_AND_RELIEF_RULES.md.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import unittest
import household_view as H
import reasons
from settlement_runtime import validate_settlement
from test_needs_relief import _NeedsHelpers

PACK = 'rise-needs-4'


def grain_everywhere(s):
    held = sum(account.get('grain', 0) for account in s['stocks'].values())
    used = sum(f['quantity'] for f in s['material_flows'].values() if f['material'] == 'grain')
    return held + used


class PackRuleTests(_NeedsHelpers, unittest.TestCase):
    def camp(self, profile=PACK, **overrides):
        w = self.world(needs_profile=profile, company='sibling', **overrides)
        for action in ('walk_clearing', 'found'):
            self.act(w, action)
        return w

    def hungry(self, w, who='founder'):
        return w.s['needs'][who]['hungry']

    def test_packing_takes_free_grain_up_to_four_and_never_the_seed(self):
        w = self.camp()
        opening = grain_everywhere(w.s)
        stores = w.s['stocks']['founder-home']['grain']
        self.act(w, 'pack_food')
        self.assertEqual((w.s['stocks']['pack:founder']['grain'], w.s['stocks']['founder-home']['grain']), (4, stores - 4))
        self.assertIn('You pack 4 grain portion(s). Your pack holds 4 of the 4', self.last_text(w))
        self.assertEqual(w.s['elapsed_time']['seconds'], 300, 'packing takes no time')
        self.rejected(w, 'pack_food')  # full
        self.assertEqual(grain_everywhere(w.s), opening)
        validate_settlement(w.s)
        # With only the seed and one free portion left, one portion is packed and the seed stays.
        w = self.camp()
        w.s['stocks']['founder-home']['grain'] = 3
        w.s['opening_stock']['grain'] -= stores - 3
        self.act(w, 'pack_food')
        self.assertEqual((w.s['stocks']['pack:founder']['grain'], w.s['stocks']['founder-home']['grain']), (1, 2))
        self.rejected(w, 'pack_food')  # only seed left

    def test_away_at_a_meal_time_the_founder_eats_from_the_pack(self):
        w = self.camp()
        opening = grain_everywhere(w.s)
        self.act(w, 'pack_food')
        self.act(w, 'walk_commons')
        for _ in range(6):
            self.act(w, 'wait_hour')
        latest = H.latest_provision(w.s, 'founder-home')
        self.assertEqual((latest['demand'], latest['delivered'], latest['deficit']), (2, 2, 0))
        self.assertFalse(self.hungry(w) or self.hungry(w, 'rowan'))
        self.assertEqual(w.s['stocks']['pack:founder']['grain'], 3)
        meals = [f for k, f in w.s['material_flows'].items() if k.startswith('provision:') and f['account'] != 'oren-home']
        self.assertEqual(sorted((f['account'], f['quantity'], f['purpose']) for f in meals),
                         [('founder-home', 1, 'household provision'), ('pack:founder', 1, 'meal from the pack')])
        self.assertEqual(grain_everywhere(w.s), opening)
        self.act(w, 'inspect')
        self.assertIn('Your pack holds 3 grain portion(s).', ' '.join(r['text'] for r in H.settlement_receipts(w.s, 'founder')[-2:]))

    def test_with_an_empty_pack_the_founder_goes_hungry_and_given_grain_can_be_eaten_on_the_spot(self):
        w = self.camp()
        opening = grain_everywhere(w.s)
        stores = w.s['stocks']['founder-home']['grain']
        self.act(w, 'walk_commons')
        self.until_shortfall(w)
        self.assertTrue(self.hungry(w))
        self.assertFalse(self.hungry(w, 'rowan'))
        self.rejected(w, 'feed_household')  # stores elsewhere, pack empty
        stores = w.s['stocks']['founder-home']['grain']
        self.act(w, 'request_relief')
        self.assertIn('and you put them in your pack.', self.last_text(w))
        self.assertEqual((w.s['stocks']['pack:founder']['grain'], w.s['stocks']['founder-home']['grain']), (4, stores),
                         'grain given at the commons does not reach the camp stores')
        self.act(w, 'feed_household')
        self.assertIn('Ari eat from your pack. 3 portion(s) are left in it.', self.last_text(w))
        self.assertFalse(self.hungry(w))
        self.assertEqual([r['why']['code'] for r in H.settlement_receipts(w.s, 'founder') if r.get('why')
                          and r['why']['code'].startswith('fed')], ['fed.pack'])
        sheet = H.settlement_household(w.s, 'founder')
        [pack] = sheet['stores']['carried']
        self.assertEqual((pack['by_name'], pack['here'], pack['food_limit'], pack['items'][0]['text']), ('Ari', True, 4, '3 portions'))
        self.assertEqual({i['material']: i['quantity'] for i in sheet['stores']['items']}['grain'], stores)
        came_in = [e for e in sheet['ledger']['entries'] if e['direction'] == 'in']
        self.assertEqual([(e['quantity'], e['with_name']) for e in came_in], [(4, 'the commons store')])
        self.act(w, 'walk_clearing')
        self.assertIn('You put the 3 grain portion(s) you carried into your stores.', self.last_text(w))
        self.assertEqual((w.s['stocks']['pack:founder']['grain'], w.s['stocks']['founder-home']['grain']), (0, stores + 3))
        after = H.settlement_household(w.s, 'founder')
        self.assertEqual(after['stores']['carried'][0]['items'], [])
        self.assertEqual([e for e in after['ledger']['entries'] if e['direction'] == 'in'], came_in,
                         'packing and unpacking are not income')
        self.assertEqual(grain_everywhere(w.s), opening)
        validate_settlement(w.s)
        told = ' '.join(line for entry in reasons.settlement_reasons(w.s, 'founder')['results'] for line in entry.get('because', []))
        for words in ('ate from your pack', 'the 3 grain portion(s) you carried went into them'):
            self.assertIn(words, told)

    def test_the_earlier_rules_are_unchanged(self):
        w = self.camp('rise-needs-3')
        self.assertNotIn('pack:founder', w.s['stocks'])
        self.rejected(w, 'pack_food')
        self.act(w, 'walk_commons')
        self.until_shortfall(w)
        stores = w.s['stocks']['founder-home']['grain']
        self.act(w, 'request_relief')
        self.assertIn('and you carry them to your household stores.', self.last_text(w))
        self.assertEqual(w.s['stocks']['founder-home']['grain'], stores + 4)
        self.rejected(w, 'feed_household')
        self.assertEqual(H.settlement_household(w.s, 'founder')['stores']['carried'], [])

    def test_before_the_camp_the_stores_travel_with_the_household_and_nothing_goes_to_the_pack(self):
        w = self.world(needs_profile=PACK, company='solo')
        w.s['stocks']['founder-home']['grain'] = 2  # only the seed: a shortfall at the first meal
        w.s['opening_stock']['grain'] -= 10
        self.until_shortfall(w)
        self.act(w, 'request_relief')
        self.assertIn('and you carry them to your household stores.', self.last_text(w))
        self.assertEqual(w.s['stocks']['pack:founder']['grain'], 0)
        self.act(w, 'feed_household')
        self.assertIn('eat from the household stores', self.last_text(w))


if __name__ == '__main__':
    unittest.main()
