"""The first-half-hour check (tools/first_half_hour.py): it plays, it replays, and its checks catch faults.

The check's own verdict on the current game is NOT asserted here: it is a report for the release, and
the faults it lists are fixed in their own work. What is asserted is that the tool runs to the end of
its script in good time, gives the same report twice, plays only as a player can, leaves the played
game alone when it probes, and that each check finds a fault planted for it. The findings that must
never appear (stock not conserved, a view that changes over a save, a record without its time) are
asserted, because those hold today and must go on holding.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import importlib.util
import json
import time
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / 'tools' / 'first_half_hour.py'
if not TOOL.exists():
    # The joined WorldLoom repository carries the engine without its tools/ folder.
    raise unittest.SkipTest('tools/first_half_hour.py is not in this copy of the engine')
_spec = importlib.util.spec_from_file_location('first_half_hour', TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def _kinds(findings):
    return {f['kind'] for f in findings.listing()}


class FirstHalfHourRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        started = time.time()
        cls.report = tool.play()
        cls.seconds = time.time() - started

    def test_the_script_runs_to_its_end_well_inside_two_minutes(self):
        self.assertTrue(self.report['script_finished'], [f for f in self.report['findings'] if f['kind'] == 'script_stopped'])
        self.assertGreaterEqual(self.report['steps_played'], 30)
        self.assertLess(self.seconds, 120)
        self.assertEqual(self.report['game_time']['from']['text'], '06:00', 'the first Rise opens at dawn under clock-1')

    def test_the_same_script_gives_the_same_report(self):
        again = tool.play()
        self.assertEqual(json.dumps(again, sort_keys=True), json.dumps(self.report, sort_keys=True))
        self.assertEqual(tool.render(again), tool.render(self.report))

    def test_the_report_gives_a_verdict_and_lists_every_finding(self):
        text = tool.render(self.report)
        faults = [f for f in self.report['findings'] if f['severity'] == 'fault']
        self.assertEqual(self.report['verdict'], 'FAIL' if faults else 'PASS')
        self.assertIn(f'**Result: {self.report["verdict"]}.**', text)
        for finding in self.report['findings']:
            self.assertIn(finding['what'], text)
        for step in self.report['steps']:
            self.assertIn(f'| {step["step"]} | ', text)

    def test_stock_is_conserved_views_survive_a_save_and_records_keep_their_times(self):
        kinds = {f['kind'] for f in self.report['findings']}
        self.assertFalse(kinds & {'not_conserved', 'save_changes_view', 'missing_time'},
                         [f for f in self.report['findings'] if f['kind'] in ('not_conserved', 'save_changes_view', 'missing_time')])

    def test_every_kind_of_finding_has_a_severity_and_a_heading(self):
        severity = tool.config()['checks']['severity']
        self.assertEqual(set(severity), set(tool.HEADINGS))
        self.assertTrue(set(severity.values()) <= {'fault', 'note'})


class PlaysOnlyAsAPlayer(unittest.TestCase):
    def setUp(self):
        self.game = tool.Game(tool.config()['setup'])

    def test_only_listed_actions_and_speech_reach_the_game(self):
        before = len(self.game.s['journal'])
        self.assertEqual(self.game.do('request_grant')[0], True)
        accepted, shown, result = self.game.say('Good morning.', 'elin')
        self.assertTrue(accepted)
        self.assertEqual(result['duration_seconds'], 4, 'two words at 2 seconds a word')
        ops = {event['op'] for event in self.game.s['journal'][before:]}
        self.assertEqual(ops, {'execute_settlement_action', 'execute_local_communication'})
        self.assertIn('request_grant', [key for key, _, _ in self.game.offered()])

    def test_a_refusal_changes_nothing_and_is_reported_as_the_player_sees_it(self):
        before = self.game.world.checksum()
        accepted, shown = self.game.do('found')  # no grant, and not at the clearing
        self.assertFalse(accepted)
        self.assertTrue(shown)
        self.assertEqual(self.game.world.checksum(), before)

    def test_probing_the_offered_actions_leaves_the_played_game_alone(self):
        before = self.game.world.checksum()
        answers = {key: self.game.would_accept(key) for key, _, _ in self.game.offered()}
        self.assertEqual(self.game.world.checksum(), before)
        self.assertTrue(answers['request_grant'] and answers['inspect'])
        self.assertFalse(answers['found'])

    def test_a_step_that_must_work_and_is_refused_stops_the_script_and_fails(self):
        cfg = tool.config()
        cfg['script'] = [{'do': 'found', 'why': 'planted: the camp cannot be set up from the commons'},
                         {'do': 'inspect', 'why': 'never reached'}]
        report = tool.play(cfg)
        self.assertEqual(report['verdict'], 'FAIL')
        self.assertFalse(report['script_finished'])
        self.assertEqual(report['steps_played'], 1)
        self.assertIn('script_stopped', {f['kind'] for f in report['findings']})

    def test_a_wait_that_never_ends_stops_the_script(self):
        cfg = tool.config()
        cfg['script'] = [{'do': 'inspect', 'until_debt': {'to': 'oren', 'status': 'offered'}, 'at_most': 3,
                          'why': 'planted: looking around never brings an offer'}]
        report = tool.play(cfg)
        self.assertFalse(report['script_finished'])
        self.assertEqual(report['steps_played'], 3)


class ChecksCatchPlantedFaults(unittest.TestCase):
    def setUp(self):
        self.cfg = tool.config()
        self.checks = self.cfg['checks']
        self.found = tool.Findings(self.checks['severity'])
        self.game = tool.Game(self.cfg['setup'])

    def test_raw_labels_and_engine_wording_are_found_and_plain_prose_is_not(self):
        names = ['founder-home', 'founder']
        tool.check_wording(self.found, self.checks, names, 'a result', 'You arrive at the commons. The founder speaks to Oren at 06:00.', 1)
        self.assertEqual(self.found.listing(), [])
        for text in ('You are at route:commons-clearing.', 'It is a footpath_upkeep debt.', '3600 elapsed seconds pass.',
                     'The project is held (0/43200 seconds worked).', 'Testimony from founder: hello',
                     'Grain moves to founder-home.'):
            found = tool.Findings(self.checks['severity'])
            tool.check_wording(found, self.checks, names, 'a result', text, 1)
            self.assertTrue(_kinds(found) & {'raw_label', 'engine_wording'}, text)

    def test_wording_inside_a_view_is_checked_and_codes_are_listed_as_notes(self):
        views = self.game.views()
        views['scene']['title'] = 'commons_square'
        tool.check_view_wording(self.found, self.checks, [], views, 1)
        self.assertIn('raw_label', _kinds(self.found))
        found = tool.Findings(self.checks['severity'])
        tool.check_view_wording(found, self.checks, [], {'household sheet': {'ledger': {'debts': [{'kind': 'footpath_upkeep'}]}}}, 1)
        self.assertEqual([(f['kind'], f['severity']) for f in found.listing()], [('code_field', 'note')])

    def test_a_record_without_its_time_is_found(self):
        views = self.game.views()
        tool.check_times(self.found, views, 1)
        self.assertEqual(self.found.listing(), [])
        views['receipts'][0]['clock'] = None
        views['people']['people'][0]['known'][0]['at_clock'] = None
        tool.check_times(self.found, views, 1)
        self.assertEqual(len([f for f in self.found.listing() if f['kind'] == 'missing_time']), 2)

    def test_stock_that_appears_or_vanishes_is_found(self):
        self.assertEqual(tool.conserved(self.game.s), [])
        state = copy.deepcopy(self.game.s)
        state['stocks']['founder-home']['grain'] -= 1
        self.assertEqual(len(tool.conserved(state)), 1)
        state['stocks']['founder-home']['grain'] += 3
        self.assertIn('+2', tool.conserved(state)[0])

    def test_a_store_change_missing_from_the_ledger_is_found(self):
        sheet = self.game.views()['household sheet']
        before = self.game.stores()
        after = copy.deepcopy(before)
        self.assertEqual(tool.check_ledger(self.found, 'founder-home', before, after, sheet, sheet, 1), [])
        self.assertEqual(self.found.listing(), [])
        after['founder-home']['grain'] -= 2
        tool.check_ledger(self.found, 'founder-home', before, after, sheet, sheet, 1)
        self.assertIn('contradiction', _kinds(self.found))

    def test_an_amount_in_the_words_that_the_ledger_does_not_show_is_found(self):
        entry = {'material': 'grain', 'direction': 'in', 'quantity': 4}
        tool.check_claims(self.found, self.checks, 'Elin lends 4 grain portions from the commons store.', [entry], 1)
        self.assertEqual(self.found.listing(), [])
        tool.check_claims(self.found, self.checks, 'Elin lends 6 grain portions from the commons store.', [entry], 1)
        self.assertIn('contradiction', _kinds(self.found))

    def test_words_about_hunger_or_a_debt_that_disagree_with_the_sheet_are_found(self):
        sheet = self.game.views()['household sheet']
        tool.check_status_words(self.found, 'Ari: fed and rested (0 of 240 work minutes since rest).', sheet, 1)
        self.assertEqual(self.found.listing(), [])
        tool.check_status_words(self.found, 'Ari: hungry (0 of 240 work minutes since rest).', sheet, 1)
        tool.check_status_words(self.found, 'You owe Steward Elin 60 minutes of footpath upkeep for relief grain.', sheet, 1)
        self.assertEqual(len([f for f in self.found.listing() if f['kind'] == 'contradiction']), 2)


if __name__ == '__main__':
    unittest.main()
