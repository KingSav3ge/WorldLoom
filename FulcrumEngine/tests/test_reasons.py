"""Why did that happen? (data set fulcrum-reasons-1, runtime/reasons.py)

Every result a player sees carries the engine's recorded reason, or says plainly that none was
recorded. The reasons are written when the engine decides, show only what the player's character
could know, and change nothing: no wording, no outcome, no save.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import re
import unittest
from pathlib import Path

import household_view as H
import reasons
import rise_world as R
from core_world import CoreWorld
from irgs_reference import InvalidEvent
from settlement_runtime import SAFE_FAILURE, execute
from test_needs_relief import _NeedsHelpers

RUNTIME = Path(reasons.__file__).resolve().parent
ENTRY_FIELDS = {'result_id', 'kind', 'result_text', 'at_seconds', 'clock', 'recorded', 'decided_by', 'because',
                'chance', 'rule', 'note'}


class _Rise(_NeedsHelpers):
    def three_days(self, **choices):
        """Three days of the first Rise as a new player might play them: the grant, the camp, the shelter,
        going short, Elin's relief, Oren's deal, the ford, foraging, rest, and asking Oren to move."""
        w = self.world(needs_profile='rise-needs-3', permission='seek', **choices)
        refused = []

        def attempt(action):
            try:
                self.act(w, action)
            except InvalidEvent as error:
                refused.append((action, error))

        def until(done, limit=80):
            for _ in range(limit):
                if done():
                    return
                attempt('wait_hour')
            self.fail('the scripted game did not reach its next step')

        for action in ('build', 'request_grant', 'accept_grant', 'accept_grant', 'walk_clearing', 'found', 'build',
                       'pause', 'resume', 'wait_hour', 'walk_commons', 'invite', 'request_relief'):
            attempt(action)
        # Away from the stores at provision time: the household goes short, and Oren later makes his offer.
        until(lambda: any(a['deficit'] > 0 and a['household'] == 'founder-home' for a in w.s['provision']['assessments'].values()))
        until(lambda: any(d['status'] == 'offered' for d in w.s['oren_deals'].values()))
        for action in ('inspect', 'accept_deal', 'request_relief', 'request_relief', 'oren_work', 'wait_hour', 'oren_work',
                       'wait_hour', 'walk_clearing', 'feed_household', 'ford_timber', 'walk_clearing', 'path_upkeep',
                       'wait_hour', 'rest', 'forage', 'walk_commons', 'invite', 'walk_clearing'):
            attempt(action)
        while w.s['elapsed_time']['seconds'] < 3 * 86400:
            attempt('forage' if w.s['needs']['founder']['hungry'] else 'wait_hour')
        return w, refused


class FirstRiseReasons(_Rise, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper = cls('three_days')
        cls.w, cls.refused = helper.three_days(clock_profile='clock-1')
        cls.view = reasons.settlement_reasons(cls.w.s, 'founder')

    def test_every_result_in_three_days_has_a_reason(self):
        results = self.view['results']
        self.assertEqual(self.view['schema'], 'fulcrum-reasons-1')
        self.assertGreaterEqual(self.w.s['elapsed_time']['seconds'], 3 * 86400)
        self.assertEqual(len(results), len(self.w.s['settlement_receipts']['founder']))
        self.assertGreater(len(results), 150)
        self.assertEqual([a for a, _ in self.refused], ['build', 'accept_grant', 'oren_work', 'oren_work', 'path_upkeep'])
        self.assertTrue(all(e.why['recorded'] for _, e in self.refused))
        for entry in results:
            self.assertEqual(set(entry), ENTRY_FIELDS)
            self.assertTrue(entry['recorded'], entry)
            self.assertTrue(entry['because'] and all(isinstance(line, str) and line for line in entry['because']), entry)
            self.assertIn(entry['decided_by']['kind'], reasons.DECIDED)
            self.assertIsNone(entry['note'])
            self.assertNotIn('{', ' '.join(entry['because']))
            self.assertIsNotNone(entry['clock'])
        # the game really did reach the decisions worth explaining
        codes = {r['why']['code'] for r in self.w.s['settlement_receipts']['founder'].values()}
        for code in ('grant.offered', 'relief.given', 'invite.declined', 'foraged', 'fed', 'rested.sheltered',
                     'waited.stopped_early', 'shelter.paused', 'shelter.resumed', 'deal.accepted', 'deal.lapsed',
                     'ford.crossed', 'relief.declined.already_given'):
            self.assertIn(code, codes)

    def test_the_first_rise_has_no_chance_and_says_so(self):
        for entry in self.view['results']:
            self.assertIs(entry['chance']['involved'], False)
            self.assertIsNone(entry['chance']['draw'])

    def test_wording_of_results_is_unchanged_and_matches_the_receipts(self):
        receipts = {r['id']: r for r in H.settlement_receipts(self.w.s, 'founder')}
        for entry in self.view['results']:
            self.assertEqual(entry['result_text'], receipts[entry['result_id']]['text'])
            self.assertEqual(entry['clock'], receipts[entry['result_id']]['clock'])
        texts = [r['text'] for r in receipts.values()]
        self.assertIn('You accept the limited grant and its obligation to preserve the seasonal footpath. No goods change hands.', texts)
        self.assertTrue(any(t.startswith('Elin lends 2 grain portions from the commons store') for t in texts))

    def test_a_character_who_decides_is_named_and_their_private_reasons_stay_private(self):
        by_id = {e['result_id']: e for e in self.view['results']}
        stored = self.w.s['settlement_receipts']['founder']
        declined = [k for k, r in stored.items() if r['why']['code'] == 'invite.declined']
        self.assertTrue(declined)
        for key in declined:
            self.assertEqual(stored[key]['why'], {'code': 'invite.declined', 'by': 'oren', 'facts': {}})
            entry = by_id[key]
            self.assertEqual(entry['decided_by'], {'kind': 'character', 'id': 'oren', 'name': 'Oren'})
            self.assertFalse(re.search(r'\d', ' '.join(entry['because'])), 'no figure of Oren\'s is told')
        # Nothing recorded for the founder names another household's stores, seed or needs.
        hidden = ('oren-home', 'steward-store', 'wild-store', 'seed_reserve')
        text = json.dumps([r['why'] for r in stored.values()])
        for word in hidden:
            self.assertNotIn(word, text)
        relief = next(e for k, e in by_id.items() if stored[k]['why']['code'] == 'relief.given')
        self.assertEqual(relief['decided_by']['id'], 'elin')

    def test_a_refusal_keeps_its_wording_changes_nothing_and_tells_what_the_character_could_know(self):
        self.assertTrue(self.refused)
        action, error = self.refused[0]
        self.assertEqual((action, str(error)), ('build', SAFE_FAILURE))
        self.assertEqual(set(error.why), ENTRY_FIELDS)
        self.assertEqual(error.why['because'], ['You need to be at the clearing.'])
        self.assertEqual(error.why['kind'], 'refusal')
        w = self.world(needs_profile='rise-needs-3')
        before = w.save()
        with self.assertRaises(InvalidEvent) as caught:
            self.act(w, 'accept_deal')
        self.assertEqual(w.save(), before)
        self.assertEqual(caught.exception.why['because'], ['Oren has made you no offer.'])
        # A cause that concerns someone else's stores is not on the list, so it is not told.
        untold = reasons.refusal(AssertionError('Oren no longer has the grain to spare'))
        self.assertFalse(untold['recorded'])
        self.assertEqual(untold['because'], [])
        self.assertEqual(untold['note'], reasons.data()['refusals']['untold'])
        self.assertFalse(reasons.refusal(KeyError('oren-move'))['recorded'])

    def test_reading_reasons_changes_nothing_and_survives_a_save(self):
        before = self.w.save()
        again = reasons.settlement_reasons(self.w.s, 'founder')
        self.assertEqual(self.w.save(), before)
        self.assertEqual(again, self.view)
        loaded = CoreWorld.load(before) if hasattr(CoreWorld, 'load') else CoreWorld(state=json.loads(json.dumps(self.w.s)))
        self.assertEqual(reasons.settlement_reasons(loaded.s, 'founder'), self.view)
        one = self.view['results'][5]
        self.assertEqual(reasons.settlement_reason(self.w.s, 'founder', one['result_id']), one)
        self.assertIsNone(reasons.settlement_reason(self.w.s, 'founder', 'no-such-result'))
        self.assertEqual(reasons.settlement_reasons(self.w.s, 'founder', limit=3)['results'], self.view['results'][-3:])
        self.assertEqual(reasons.settlement_reasons(self.w.s, 'founder', limit=3)['results_total'], len(self.view['results']))

    def test_an_old_save_loads_plays_on_and_says_plainly_that_no_reason_was_recorded(self):
        w, _ = self.three_days()
        old = json.loads(json.dumps(w.s))
        for records in old['settlement_receipts'].values():
            for record in records.values():
                record.pop('why')  # as every receipt was before reasons were kept
        world = CoreWorld(state=old)
        view = reasons.settlement_reasons(world.s, 'founder')
        self.assertTrue(view['results'])
        for entry in view['results']:
            self.assertFalse(entry['recorded'])
            self.assertEqual(entry['because'], [])
            self.assertIsNone(entry['decided_by'])
            self.assertEqual(entry['note'], reasons.data()['none_recorded'])
            self.assertIsNone(entry['clock'])  # and a game without the clock has no time of day
        execute(world, 'after-loading', 'founder', 'wait_hour', 'explicit-fixture-request')
        fresh = reasons.settlement_reason(world.s, 'founder', 'after-loading')
        self.assertTrue(fresh['recorded'])

    def test_every_reason_the_engine_records_has_its_wording(self):
        known = set(reasons.data()['settlement']) - {'note'}
        used = set()
        for name in ('settlement_runtime.py', 'settlement_setup.py', 'process_runtime.py'):
            source = (RUNTIME / name).read_text(encoding='utf-8')
            used |= set(re.findall(r"because\(\s*'([a-z_.]+)'", source))
            used |= {code for pair in re.findall(r"because\('([a-z_.]+)' if [^,]*? else '([a-z_.]+)'(?: if [^,]*? else '([a-z_.]+)')?", source)
                     for code in pair if code}
        self.assertEqual(used - known, set(), 'a recorded reason has no wording in data/reasons.json')
        self.assertEqual(known - used, set(), 'wording for a reason the engine never records')
        messages = set()
        for name in ('settlement_runtime.py',):
            messages |= set(re.findall(r"assert [^\n]*, '([^'\n]+)'\n", (RUNTIME / name).read_text(encoding='utf-8')))
        listed = set(reasons.data()['refusals']) - {'note', 'untold'}
        self.assertEqual({m for m in listed if m not in messages and '’' not in m}, set(),
                         'a listed refusal cause matches no engine check')

    def test_a_conversation_is_explained_as_words_that_settle_nothing(self):
        import test_app_contract as contract
        fixtures = contract._Fixtures()
        w = fixtures.world(needs_profile='rise-needs-3', permission='seek', clock_profile='clock-1')
        fixtures.speak(w, 'speech', 'I would like to ask about the clearing.')
        entry = reasons.settlement_reason(w.s, 'founder', 'conversation:speech')
        self.assertEqual(entry['kind'], 'conversation')
        self.assertEqual(entry['result_text'], 'I would like to ask about the clearing.')
        self.assertTrue(entry['recorded'])
        self.assertIn('settle nothing', ' '.join(entry['because']))
        self.assertEqual(entry['clock']['text'], '06:00')


class ChanceShown(unittest.TestCase):
    """What a player is told about chance is the user's rule; all four forms are built."""

    def test_each_form_tells_only_what_it_should(self):
        words = reasons.chance_line(6200, 7100, False, 'words')
        self.assertEqual(words['text'], 'The chances of that were poor.')  # it failed: 38 in 100 that it would
        self.assertEqual((words['chance_percent'], words['draw'], words['mark']), (None, None, None))
        quarters = reasons.chance_line(7400, 100, True, 'quarters')
        self.assertEqual(quarters['text'], 'That had about a 3 in 4 chance.')
        self.assertIsNone(quarters['draw'])
        numbers = reasons.chance_line(6200, 7100, False, 'numbers')
        self.assertEqual((numbers['chance_percent'], numbers['draw'], numbers['mark']), (38, 71, 62))
        self.assertIn('71', numbers['text'])
        nothing = reasons.chance_line(6200, 7100, False, 'none')
        self.assertEqual((nothing['involved'], nothing['text'], nothing['band'], nothing['draw']), (None, None, None, None))
        self.assertEqual(reasons.chance_line(9500, 0, True, 'quarters')['text'], 'That was all but certain.')

    def test_the_form_in_force_is_the_users_choice_words_only(self):
        chance = reasons.data()['chance']  # the user's choice of 14 December 2026 (decision card, option 1)
        self.assertEqual(chance['shown'], 'words')
        self.assertEqual(reasons.chance_shown(), 'words')
        self.assertIn('ADOPTED by the user', chance['status'])
        self.assertEqual(tuple(chance['shown_options']), reasons.SHOWN)  # the other forms stay built


class LivingDuchyReasons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = R.new_game({'founder_name': 'Aldith', 'company': 'sibling', 'city_people': 0, 'seed': 'reasons'})
        g = cls.game
        R.command(g, 'c1', 'wait', hours=8)
        R.command(g, 'c2', 'act', text='I gather firewood for 2 hours')
        R.command(g, 'c3', 'act', text='xyzzy plugh')
        R.command(g, 'c4', 'go', to='nowhere')
        R.command(g, 'c5', 'ask_help')
        w = g['rw']['places']['home']['world']
        pid = g['player']['pid']
        w['people']['company1']['location'] = w['people'][pid]['location']  # the two are side by side
        interpretation = {'schema': 'fulcrum-interpretation-1', 'actor': pid, 'text': 'I shove Rowan, then talk him round',
                          'speech': [], 'hopes': [],
                          'actions': [{'verb': 'shove', 'target': 'company1', 'confidence': 95},
                                      {'verb': 'persuade', 'target': 'company1', 'confidence': 95}]}
        cls.contest = R.command(g, 'c6', 'act', text=interpretation['text'], interpretation=interpretation, confirmed=True)
        cls.view = reasons.world_reasons(g)

    def test_every_command_and_attempt_has_a_reason(self):
        ids = [e['result_id'] for e in self.view['results']]
        self.assertEqual(ids, ['c1', 'c2', 'c2:attempt:0', 'c3', 'c4', 'c5', 'c6', 'c6:attempt:0', 'c6:attempt:1'])
        for entry in self.view['results']:
            self.assertEqual(set(entry), ENTRY_FIELDS)
            self.assertTrue(entry['recorded'] and entry['because'], entry)
        by_id = {e['result_id']: e for e in self.view['results']}
        self.assertIn('I did not understand', ' '.join(by_id['c3']['because']))
        self.assertIn('No settlement called nowhere.', by_id['c4']['because'])
        self.assertEqual(by_id['c1']['clock']['text'], '08:00')

    def test_a_contest_is_explained_in_the_chosen_form_and_the_numbers_stay_in_the_engine(self):
        self.assertTrue(self.contest['committed'])
        facts = [f for a in self.contest['result']['attempts'] for f in a['facts']]
        self.assertTrue(all(type(f['odds']) is int and type(f['draw']) is int for f in facts))  # the engine's record
        shoved = next(e for e in self.view['results'] if e['result_id'] == 'c6:attempt:0')
        self.assertEqual(shoved['result_text'], 'You tried to shove Rowan')
        self.assertIs(shoved['chance']['involved'], True)
        self.assertEqual(self.view['chance_shown'], 'words')
        self.assertEqual((shoved['chance']['chance_percent'], shoved['chance']['draw'], shoved['chance']['mark']), (None, None, None))
        self.assertFalse(re.search(r'\d', ' '.join(shoved['because'])), shoved['because'])
        self.assertIn('The chances of that were', shoved['because'][-1])

    def test_reading_changes_nothing_and_a_replay_gives_the_same_reasons(self):
        before = copy.deepcopy(self.game)
        reasons.world_reasons(self.game)
        self.assertEqual(self.game, before)
        self.assertEqual(reasons.world_reasons(copy.deepcopy(self.game)), self.view)


if __name__ == '__main__':
    unittest.main()
