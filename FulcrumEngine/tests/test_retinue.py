"""Households in dated starts through a retinue (opt-in profile retinue-1).

Ian's rules of 13 December 2026 (the steward's sum, the steady yearly rise) and his choices of
16 December 2026: wages on the 1415 scale, an evaluation tested on the real skill with near misses by
chance, yes on coin, a pass and standing, a sheet that shows what the character has seen or been told,
and a household that needs a roof and 30 days' food. Other numbers are Claude's until he reviews them
(data/retinue.json).
"""
import _engine_path  # noqa: F401
import json
import unittest

import retinue as T
from core_world import CoreWorld
from irgs_reference import InvalidEvent
from test_clock_dated import act, create

ORG = 'FICTIONAL-QUAY-COMPANY'
NEW = {'kind': 'new', 'name': 'Synthetic archer', 'species': 'human'}


def start(clock_profile='clock-2'):
    return create('quay-delivery-v1', clock_profile, character={**NEW, 'retinue_profile': 'retinue-1'})


def do(world, actor, tag, **action):
    return T.execute(world, 'synthetic:retinue-' + tag, actor, {'kind': 'retinue_action', **action},
                     'explicit-synthetic-retinue-' + tag)['outcome']


def ask(world, actor, declared=55, tag='ask'):
    return do(world, actor, tag, do='ask_to_join', organisation=ORG, post='archer', declared={'archery': declared})


def join(world, actor):
    request = ask(world, actor)['request_id']
    do(world, actor, 'wait-1', do='wait', request_id=request)
    return do(world, actor, 'wait-2', do='wait', request_id=request)


class SumTests(unittest.TestCase):
    def setUp(self):
        self.r = T.rules('retinue-1')

    def test_wages_match_1415_pay(self):
        self.assertEqual(T.daily_wage(self.r, 60, 2, 4), 24)    # archer: 6 pence a day
        self.assertEqual(T.daily_wage(self.r, 80, 5, 10), 46)   # man-at-arms: about 12 pence
        self.assertEqual(T.daily_wage(self.r, 100, 5, 30), 50)  # veterancy counts up to 10 years
        self.assertEqual(T.daily_wage(self.r, 0, 0, 0), 0)
        self.assertEqual(T.daily_wage(self.r, 55, 2, 2), 21)    # (22 + 16 + 4) / 2

    def test_the_wage_rises_by_half_the_first_wage_each_year(self):
        self.assertEqual([T.wage_in_year(self.r, 24, y) for y in (1, 2, 3, 4)], [24, 36, 48, 60])
        self.assertEqual([T.wage_in_year(self.r, 21, y) for y in (1, 2, 3)], [21, 31, 42])  # halves round down

    def test_first_year_cost_has_the_gear_and_later_years_do_not(self):
        first = T.year_cost(self.r, 24, 1, 480)
        self.assertEqual(first, {'year': 1, 'gear': 480, 'food': 1460, 'wage': 8760, 'total': 10700})
        self.assertEqual(T.year_cost(self.r, 24, 2), {'year': 2, 'gear': 0, 'food': 1460, 'wage': 13140, 'total': 14600})

    def test_evaluation_uses_the_real_skill_and_chance_only_for_a_near_miss(self):
        need = {'archery': 50}
        self.assertEqual(T.evaluate(self.r, {'archery': 50}, need, 9999)['passed'], True)   # no luck needed
        self.assertEqual(T.evaluate(self.r, {'archery': 39}, need, 0)['passed'], False)     # no luck helps
        self.assertEqual(T.evaluate(self.r, {'archery': 40}, need, 4999), {'passed': True, 'short_by': 10, 'by_chance': True})
        self.assertEqual(T.evaluate(self.r, {'archery': 49}, need, 5000)['passed'], False)
        self.assertEqual(T.evaluate(self.r, {}, need, 0)['passed'], False)

    def test_the_answer_needs_coin_a_pass_and_standing(self):
        self.assertEqual(T.decide(self.r, 10700, 10700, True, 0), {'yes': True, 'reason': 'accepted'})
        self.assertEqual(T.decide(self.r, 10699, 10700, True, 50)['reason'], 'cannot_afford')
        self.assertEqual(T.decide(self.r, 99999, 10700, True, -1)['reason'], 'poor_standing')
        self.assertEqual(T.decide(self.r, 99999, 10700, False, 100)['reason'], 'evaluation_failed')

    def test_passing_along_takes_the_way_at_walking_pace_and_any_wait(self):
        self.assertEqual(T.pass_seconds(self.r, {'distance_m': 400, 'means': 'walk', 'wait_seconds': 0}), 360)
        self.assertEqual(T.pass_seconds(self.r, {'distance_m': 1, 'means': 'walk', 'wait_seconds': 600}), 601)

    def test_numbers_are_in_the_data_file_with_their_owner(self):
        text = json.dumps(T.rules('retinue-1'))
        self.assertIn('ADOPTED by the user on 16 December 2026', text)
        self.assertIn("CLAUDE'S", text)
        self.assertFalse(T.rules('retinue-1')['deeds']['built'])


class GameTests(unittest.TestCase):
    def test_a_game_started_without_the_rules_is_unchanged(self):
        world, actor = create('quay-delivery-v1')
        self.assertNotIn('retinue', world.s)
        self.assertNotIn('farthing', world.s['opening_stock'])
        self.assertIsNone(T.household_sheet(world.s, actor))
        self.assertEqual(T.options(world.s, actor), [])
        with self.assertRaises(InvalidEvent):
            ask(world, actor)

    def test_the_rules_need_an_opening_and_a_known_profile(self):
        with self.assertRaises(ValueError):
            create('quay-delivery-v1', character={**NEW, 'retinue_profile': 'retinue-9'})
        with self.assertRaises(ValueError):
            create('', character={**NEW, 'retinue_profile': 'retinue-1'})

    def test_a_stranger_has_no_sheet_and_can_ask_only_where_a_member_stands(self):
        world, actor = start()
        self.assertIsNone(T.household_sheet(world.s, actor))
        self.assertEqual([o['do'] for o in T.options(world.s, actor)], ['ask_to_join'])
        act(world, actor, 'quay-passage')
        self.assertEqual(T.options(world.s, actor), [])
        with self.assertRaises(T.RetinueActionUnavailable):
            ask(world, actor)
        self.assertEqual(world.s['retinue']['requests'], {})

    def test_asking_is_an_attempt_and_the_answer_comes_after_the_request_is_passed_along(self):
        world, actor = start()
        coin = world.s['stocks'][ORG]['farthing']
        asked = ask(world, actor)
        self.assertEqual(asked['elapsed_seconds'], 24)  # 12 words at 2 seconds a word (clock-2)
        self.assertNotIn(actor, world.s['retinue']['memberships'])
        self.assertIsNone(T.household_sheet(world.s, actor))
        tried = do(world, actor, 'w1', do='wait', request_id=asked['request_id'])
        self.assertEqual(tried['elapsed_seconds'], 360 + 3600)  # 400 m on foot, then an hour's trial
        self.assertEqual(tried['request_status'], 'waiting')
        answered = do(world, actor, 'w2', do='wait', request_id=asked['request_id'])
        self.assertEqual(answered['elapsed_seconds'], 180 + 540)  # on to the captain, and word back
        self.assertEqual(answered['request_status'], 'accepted')
        self.assertIn('21 farthings a day', answered['summary'])
        request = world.s['retinue']['requests'][asked['request_id']]
        self.assertEqual(request['sum']['first_year'], {'year': 1, 'gear': 480, 'food': 1460, 'wage': 7665, 'total': 9605})
        self.assertEqual(request['decision']['reason'], 'accepted')
        self.assertEqual(world.s['stocks'][ORG]['farthing'], coin)  # nothing is paid before a day is served
        self.assertEqual(answered['clock']['text_seconds'], '07:18:24')

    def test_a_false_claim_does_not_pass_the_trial(self):
        world, actor = start()
        world.s['retinue']['characters'][actor]['skills']['archery'] = 30
        world = CoreWorld(state=world.s)
        asked = ask(world, actor, declared=90)
        tried = do(world, actor, 'w1', do='wait', request_id=asked['request_id'])
        self.assertEqual(tried['request_status'], 'refused')
        self.assertIn('will not put you forward', tried['summary'])
        self.assertNotIn(actor, world.s['retinue']['memberships'])
        self.assertEqual(world.s['retinue']['requests'][asked['request_id']]['evaluation']['short_by'], 20)

    def test_a_near_miss_is_one_replayable_draw(self):
        results = []
        for _ in range(2):
            world, actor = start()
            world.s['retinue']['characters'][actor]['skills']['archery'] = 45
            world = CoreWorld(state=world.s)
            asked = ask(world, actor)
            do(world, actor, 'w1', do='wait', request_id=asked['request_id'])
            verdict = world.s['retinue']['requests'][asked['request_id']]['evaluation']
            self.assertTrue(verdict['by_chance'])
            results.append(verdict['passed'])
        self.assertEqual(results[0], results[1])

    def test_a_company_without_the_coin_or_a_head_who_thinks_ill_says_no(self):
        world, actor = start()
        world.s['retinue']['organisations'][ORG]['standing'][actor] = -5
        world = CoreWorld(state=world.s)
        self.assertEqual(join(world, actor)['request_status'], 'refused')
        self.assertEqual(next(iter(world.s['retinue']['requests'].values()))['decision']['reason'], 'poor_standing')
        world, actor = start()
        world.s['stocks'][ORG]['farthing'] = 9604
        world.s['opening_stock']['farthing'] = 9604
        world = CoreWorld(state=world.s)
        refused = join(world, actor)
        self.assertEqual(refused['request_status'], 'refused')
        self.assertIn('cannot keep another this year', refused['summary'])

    def test_a_member_has_the_sheet_with_only_what_they_know(self):
        world, actor = start()
        join(world, actor)
        sheet = T.household_sheet(world.s, actor)
        self.assertEqual((sheet['schema'], sheet['campaign'], sheet['household_kind']), ('fulcrum-household-1', 'core', 'retinue'))
        self.assertEqual(sheet['keep']['wage_farthings_per_day'], 21)
        # the same field set the apps already read for the first Rise, plus allowed additions
        self.assertLessEqual({'schema', 'campaign', 'name', 'elapsed_seconds', 'clock', 'members', 'sections', 'ledger', 'animals'}, set(sheet))
        self.assertEqual(set(sheet['members'][0]), {'id', 'name', 'player', 'here', 'age', 'job', 'needs', 'health', 'stats', 'skills'})
        self.assertEqual(set(sheet['sections']), {'health', 'skills', 'ledger', 'animals'})
        self.assertLessEqual({'id', 'at_seconds', 'at_clock', 'direction', 'material', 'quantity', 'with', 'with_name', 'why'}, set(sheet['ledger']['entries'][0]))
        self.assertIsNone(sheet['keep']['coin_known'])
        self.assertEqual(sheet['not_known'], ['what the household holds in coin and stores'])  # has met all three
        self.assertEqual([m['player'] for m in sheet['members']], [True, False, False, False])
        T.learn(world.s, actor, ORG, 'coin')
        world = CoreWorld(state=world.s)
        told = T.household_sheet(world.s, actor)
        self.assertEqual((told['keep']['coin_known'], told['not_known']), (20000, []))

    def test_a_member_who_has_not_met_everyone_is_told_so(self):
        world, actor = start()
        world.s['retinue']['organisations'][ORG]['seneschal'] = None
        join(world, actor)
        world.s['retinue']['known'][actor][ORG].remove('member:FICTIONAL-COMPANY-CAPTAIN')
        sheet = T.household_sheet(world.s, actor)
        self.assertIn('other members of the household', sheet['not_known'])
        self.assertEqual(len(sheet['members']), 3)

    def test_wages_are_paid_from_the_companys_coin_for_whole_days_served(self):
        world, actor = start()
        join(world, actor)
        early = do(world, actor, 'pay-0', do='draw_pay')
        self.assertEqual((early['status'], early['paid_farthings']), ('not_done', 0))
        world.s['elapsed_time']['seconds'] += 3 * 86400
        world = CoreWorld(state=world.s)
        self.assertEqual(T.owed(world.s, actor), 63)
        self.assertEqual(T.household_sheet(world.s, actor)['ledger']['debts'][0]['owed_farthings'], 63)
        paid = do(world, actor, 'pay-1', do='draw_pay')
        self.assertEqual(paid['paid_farthings'], 63)
        self.assertEqual((world.s['stocks'][actor]['farthing'], world.s['stocks'][ORG]['farthing']), (63, 20000 - 63))
        self.assertEqual(T.household_sheet(world.s, actor)['ledger']['money']['coins'], 63)
        world.s['elapsed_time']['seconds'] += 365 * 86400
        world = CoreWorld(state=world.s)
        self.assertEqual(T.owed(world.s, actor), 362 * 21 + 3 * 31)  # the second year pays half as much again
        self.assertEqual(T.household_sheet(world.s, actor)['keep']['year_of_service'], 2)

    def test_starting_a_household_needs_a_roof_and_thirty_days_food(self):
        world, actor = start()
        no_roof = do(world, actor, 'h1', do='start_household', dwelling='lodging')
        self.assertEqual(no_roof['status'], 'not_done')
        self.assertIn('no roof', no_roof['summary'])
        T.grant_dwelling(world.s, actor, 'lodging', 'rented', food=['bread'])
        world.s['stocks'][actor]['bread'] = 29999
        world.s['opening_stock']['bread'] = 29999
        world = CoreWorld(state=world.s)
        hungry = do(world, actor, 'h2', do='start_household', dwelling='lodging')
        self.assertEqual((hungry['status'], hungry['food_needed_g'], hungry['food_held_g']), ('not_done', 30000, 29999))
        self.assertIsNone(T.household_sheet(world.s, actor))
        world.s['stocks'][actor]['bread'] = 30000
        world.s['opening_stock']['bread'] = 30000
        world = CoreWorld(state=world.s)
        done = do(world, actor, 'h3', do='start_household', dwelling='lodging')
        self.assertEqual(done['status'], 'done')
        sheet = T.household_sheet(world.s, actor)
        self.assertEqual((sheet['household_kind'], sheet['not_known'], len(sheet['members'])), ('own', [], 1))
        self.assertEqual(world.s['stocks'][actor]['bread'], 30000)  # no fee, and the food stays theirs

    def test_a_saved_game_loads_and_a_repeat_is_refused(self):
        world, actor = start()
        asked = ask(world, actor)
        again = CoreWorld.load(world.save())
        self.assertEqual(again.checksum(), world.checksum())
        with self.assertRaises(InvalidEvent):
            ask(again, actor)
        do(again, actor, 'w1', do='wait', request_id=asked['request_id'])
        self.assertEqual(again.s['retinue']['requests'][asked['request_id']]['evaluation']['passed'], True)


if __name__ == '__main__':
    unittest.main()
