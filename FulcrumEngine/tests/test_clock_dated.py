"""The clock in dated starts such as 1415 (opt-in profile clock-2).

Ian's rules: speech at the Rise pace, 2 seconds a word (13 December 2026); other actions by size, minor 2,
standard 4, major 6 seconds, with travel and work at their real length (14 December 2026). Which size
each action is, and the opening hour, are Claude's until he reviews them (data/clock.json).
"""
import _engine_path  # noqa: F401
import json
import tempfile
import unittest
import clock
import communication_contract as communication
import people_view as P
import process_runtime
from campaign_library import initial_campaign
from core_world import CoreWorld
from historical_campaigns import historical_entry
from runtime_contracts import WorldScope
from scene_actions import execute_scene_action
from starting_selection import initialize_player, options_for_world


def create(opening, clock_profile=None, entry='hyw-1415', character=None):
    preview = historical_entry(entry)
    world = initial_campaign('military', 'synthetic-pack', scenario_id='hundred-years-war',
                             entry_id=entry, snapshot_sha256=preview['snapshot_sha256'])
    options = options_for_world(world)
    character = dict(character or {'kind': 'new', 'name': 'Synthetic courier', 'species': 'human'}, opening_id=opening)
    if clock_profile:
        character['clock_profile'] = clock_profile
    world = initialize_player(world, character, selection_digest=options['selection_digest'],
                              request_ref='explicit-synthetic-opening-review')
    return world, world.s['player_actor_ids'][0]


def act(world, actor, key, tag=''):
    return execute_scene_action(world, 'synthetic:' + key + tag, actor, {'kind': 'scene_action', 'action_id': key},
                                'explicit-synthetic-' + key + tag)


def speak(world, actor, words, tag='1'):
    scope = WorldScope(world.s['campaign_id'], 'main', 'restore-0', world.checksum())
    request = communication.prepare(world, request_id='say-' + tag, actor=actor, recipient='FICTIONAL-QUAY-CONTACT',
        channel_id='quay-local', command='speak', details={}, intention=words, source_ref='explicit-synthetic-speech-' + tag,
        branch_id='main', restore_id='restore-0')
    return communication.execute(world, request, current_scope=scope, persist=lambda *a: None, explicitly_accepted=True)


class DatedClockTests(unittest.TestCase):
    def test_the_rules_are_ians_numbers_and_clock_1_is_untouched(self):
        rules = clock.rules('clock-2')
        self.assertEqual(rules['action_sizes'], {'minor': 2, 'standard': 4, 'major': 6})
        self.assertEqual(rules['conversation'], {'seconds_per_word': 2})
        self.assertEqual(clock.applies_to('clock-2'), 'dated-start')
        self.assertEqual(clock.profiles_for('first-rise'), ['clock-1'])
        self.assertEqual(set(clock.rules('clock-1')), {'id', 'source_ref', 'summary', 'start_second_of_day', 'start_note',
                                                      'day_parts', 'conversation', 'conversation_note'})

    def test_a_game_started_without_the_clock_is_unchanged(self):
        world, actor = create('quay-delivery-v1')
        self.assertNotIn('day_clock', world.s)
        self.assertIsNone(clock.of_game(world.s))
        for key in ('look-quay', 'quay-passage', 'passage-desk', 'deliver-dispatch'):
            result = act(world, actor, key)
            self.assertNotIn('clock', result['outcome'])
        self.assertEqual(world.s['elapsed_time']['seconds'], 20 + 45 + 45 + 10)
        self.assertEqual(world.s['scene_rules']['actions']['look-quay']['text'], 'Look around the quay for 20 seconds.')
        self.assertIsNone(P.people(world.s, actor)['clock'])

    def test_a_clocked_1415_game_opens_at_the_start_hour_and_actions_take_their_size(self):
        world, actor = create('quay-delivery-v1', 'clock-2')
        opened = clock.of_game(world.s)
        self.assertEqual((opened['schema'], opened['profile'], opened['text_seconds'], opened['part'], opened['day']),
                         ('fulcrum-clock-1', 'clock-2', '06:00:00', 'morning', 0))
        looked = act(world, actor, 'look-quay')['outcome']
        self.assertEqual((looked['elapsed_seconds'], looked['began_clock']['text_seconds'], looked['clock']['text_seconds']),
                         (4, '06:00:00', '06:00:04'))  # standard
        walked = act(world, actor, 'quay-passage')['outcome']
        self.assertEqual((walked['elapsed_seconds'], walked['clock']['text_seconds']), (45, '06:00:49'))  # travel: real length
        act(world, actor, 'passage-desk')
        handed = act(world, actor, 'deliver-dispatch')
        self.assertEqual(handed['status'], 'completed_successfully')
        self.assertEqual((handed['outcome']['elapsed_seconds'], handed['outcome']['clock']['text_seconds']), (2, '06:01:36'))  # minor
        self.assertEqual(world.s['elapsed_time']['seconds'], 4 + 45 + 45 + 2)
        self.assertEqual(clock.of_game(world.s)['text_seconds'], '06:01:36')
        self.assertEqual(world.s['stocks']['clerk-tray']['sealed_dispatch'], 1)
        CoreWorld.load(world.save())  # the save is valid and loads

    def test_the_wording_never_names_a_length_the_action_does_not_take(self):
        world, _ = create('quay-contact-decision-v1', 'clock-2')
        actions = world.s['scene_rules']['actions']
        self.assertEqual(actions['look-quay']['text'], 'Look around the quay for 4 seconds.')
        self.assertEqual(actions['deliver-dispatch']['text'],
                         "Place the entrusted sealed dispatch in the receiving clerk's tray over 2 seconds.")
        self.assertEqual(actions['quay-passage']['text'], 'Walk from the quay into the covered passage over 45 seconds.')
        for action in actions.values():
            for value in action.values():
                if isinstance(value, str) and ' seconds' in value and action['kind'] != 'deliver':
                    self.assertIn('%d seconds' % action['duration_seconds'], value)

    def test_a_shut_gate_still_costs_the_time_of_the_attempt(self):
        world, actor = create('quay-delivery-v1', 'clock-2')
        tried = act(world, actor, 'quay-shortcut')
        self.assertEqual((tried['status'], tried['outcome']['elapsed_seconds']), ('completed_unsuccessfully', 30))

    def test_asking_the_worker_is_speech_timed_by_its_words(self):
        world, actor = create('quay-contact-decision-v1', 'clock-2')
        action = world.s['scene_rules']['actions']['request-dispatch-help']
        self.assertEqual(len(action['text'].split()), 9)
        asked = act(world, actor, 'request-dispatch-help')['outcome']
        self.assertEqual((asked['elapsed_seconds'], asked['clock']['text_seconds']), (18, '06:00:18'))

    def test_speech_takes_two_seconds_a_word_and_is_stamped(self):
        world, actor = create('quay-contact-v1', 'clock-2')
        act(world, actor, 'look-quay')
        said = speak(world, actor, 'Good morning to you, friend.')  # 5 words
        self.assertEqual((said['elapsed_status'], said['elapsed_seconds'], said['duration_seconds']), ('clocked', 4, 10))
        self.assertEqual(world.s['elapsed_time']['seconds'], 14)
        shown = communication.presentation(world, actor, 'say-1') if hasattr(communication, 'presentation') else None
        if shown: self.assertEqual(shown['clock']['text_seconds'], '06:00:04')
        plain, other = create('quay-contact-v1')
        quiet = speak(plain, other, 'Good morning to you, friend.')
        self.assertEqual(quiet['elapsed_status'], 'not_resolved')
        self.assertNotIn('elapsed_seconds', quiet)
        self.assertEqual(plain.s['elapsed_time']['seconds'], 0)

    def test_people_data_carries_times(self):
        world, actor = create('quay-contact-decision-v1', 'clock-2')
        act(world, actor, 'look-quay')
        speak(world, actor, 'Good morning to you, friend.')
        act(world, actor, 'request-dispatch-help')
        view = P.people(world.s, actor)
        self.assertEqual(view['clock']['text_seconds'], '06:00:32')
        worker = view['people'][0]
        self.assertEqual(worker['first_met_clock']['text_seconds'], '06:00:00')
        self.assertEqual([(e['text'], e['at_seconds'], e['at_clock']['text_seconds']) for e in worker['said_to']],
                         [('Good morning to you, friend.', 4, '06:00:04')])
        refusal = next(k for k in worker['known'] if k['text'] == 'I will not carry the dispatch.')
        self.assertEqual((refusal['at_seconds'], refusal['at_clock']['text_seconds']), (32, '06:00:32'))
        self.assertEqual(P.people(json.loads(json.dumps(world.s, sort_keys=True)), actor), view)
        plain, other = create('quay-contact-decision-v1')
        act(plain, other, 'request-dispatch-help')
        unclocked = P.people(plain.s, other)['people'][0]
        self.assertTrue(all(k['at_clock'] is None for k in unclocked['known']))
        self.assertIsNone(next(k for k in unclocked['known'] if not k['at_start'])['at_seconds'], 'as before the clock')

    def test_the_deadline_opening_keeps_its_180_seconds(self):
        world, actor = create('quay-deadline-v1', 'clock-2')
        self.assertEqual(world.s['scene_rules']['actions']['deliver-dispatch']['deadline_seconds'], 180)
        for index in range(23): act(world, actor, 'look-quay', str(index))  # 92 s
        act(world, actor, 'quay-passage'); act(world, actor, 'passage-desk')  # 182 s
        late = act(world, actor, 'deliver-dispatch')
        self.assertEqual(late['status'], 'completed_unsuccessfully')
        self.assertEqual(world.s['stocks'][actor]['sealed_dispatch'], 1)

    def test_a_timed_look_runs_its_sized_length(self):
        world, actor = create('quay-delivery-v1', 'clock-2')
        world.apply('process:p1', world.s['clock'] + 1, process_runtime.OPERATION, campaign_id=world.s['campaign_id'],
            source_ref='explicit-synthetic-process', instruction_ref='look', actor=actor, process_id='look-1',
            phase_id='p1', phase_index=0, command='start', details={'kind': 'observation', 'action_id': 'look-quay'},
            intention='look')
        world.apply('process:p2', world.s['clock'] + 1, process_runtime.OPERATION, campaign_id=world.s['campaign_id'],
            source_ref='explicit-synthetic-process', instruction_ref='look', actor=actor, process_id='look-1',
            phase_id='p2', phase_index=1, command='advance', details={'seconds': 60}, intention='look')
        receipt = world.s['process_phase_receipts']['p2']
        self.assertEqual((receipt['status'], receipt['elapsed_seconds'], world.s['elapsed_time']['seconds']), ('completed', 4, 4))

    def test_other_dated_starts_and_henry_take_the_clock_too(self):
        world, actor = create('coc-1346-delivery-v1', 'clock-2', entry='hyw-1346')
        self.assertEqual(act(world, actor, 'look-yard')['outcome']['clock']['text_seconds'], '06:00:04')
        world, actor = create('henry-1415-embarkation-v1', 'clock-2', character={'kind': 'existing', 'actor_id': 'HYW-HENRY-V'})
        looked = act(world, actor, 'observe-embarkation')['outcome']
        self.assertEqual((looked['elapsed_seconds'], looked['clock']['text_seconds']), (4, '06:00:04'))
        self.assertIn('4 seconds', world.s['scene_rules']['actions']['observe-embarkation']['description'])

    def test_wrong_choices_are_refused(self):
        with self.assertRaises(ValueError): create('quay-delivery-v1', 'clock-1')  # the first Rise's profile
        with self.assertRaises(ValueError): create('quay-delivery-v1', 'clock-9')
        with self.assertRaises(ValueError): create(None, 'clock-2')  # no opening, so nothing counts time
        import settlement_setup
        self.assertNotIn('clock-2', clock.profiles_for(clock.FIRST_RISE))

    def test_the_options_say_what_the_clock_would_do(self):
        preview = historical_entry('hyw-1415')
        world = initial_campaign('military', 'synthetic-pack', scenario_id='hundred-years-war',
                                 entry_id='hyw-1415', snapshot_sha256=preview['snapshot_sha256'])
        row = next(r for r in options_for_world(world)['playable_openings'] if r['id'] == 'quay-contact-decision-v1')
        self.assertEqual(row['durations']['observation_seconds'], 20)
        shown = row['clock_profiles']['clock-2']
        self.assertEqual((shown['opens_at'], shown['seconds_per_word']), ('06:00', 2))
        self.assertEqual({shown['action_seconds'][k] for k in ('look-quay', 'quay-passage', 'quay-shortcut', 'deliver-dispatch',
                                                             'request-dispatch-help')}, {4, 45, 30, 2, 18})

    def test_replay_gives_the_same_game(self):
        def play():
            world, actor = create('quay-contact-decision-v1', 'clock-2')
            act(world, actor, 'look-quay'); speak(world, actor, 'Good morning.'); act(world, actor, 'request-dispatch-help')
            return json.loads(world.save())
        first, second = play(), play()
        for state in (first, second):  # the campaign id is drawn fresh for every new game
            state.pop('campaign_id', None)
        self.assertEqual(first['elapsed_time'], second['elapsed_time'])
        self.assertEqual(first['scene_action_results'], second['scene_action_results'])


if __name__ == '__main__':
    unittest.main()
