"""The engine's one 24-hour clock (fulcrum-clock-1): the hour and minute of the day, and timed conversations.

See docs/engine/RISE_WORLD_API.md ("The 24-hour clock"). The clock reads a game's own seconds; it decides nothing.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import tempfile
import unittest
from unittest.mock import patch

import clock
import communication_contract as communication
import household_view as H
import people_view as P
import rise_world as R
from core_world import CoreWorld
from runtime_contracts import WorldScope
from settlement_setup import preview
from test_needs_relief import _NeedsHelpers
from test_settlement import choices
from test_solo_provider import AtomicTestHost

NEEDS = 'rise-needs-3'


def with_rules(**changes):
    """The clock-1 rules with some numbers changed, as if the data file were edited later."""
    rules = clock.rules()
    for key, value in changes.items():
        rules[key] = {**rules[key], **value} if isinstance(rules[key], dict) else value
    return patch.object(clock, 'profiles', lambda: {'clock-1': rules})


class ClockReadingTests(unittest.TestCase):
    def test_a_reading_is_the_day_hour_and_minute(self):
        self.assertEqual(clock.stamp(0), {'day': 0, 'hour': 0, 'minute': 0, 'second': 0, 'text': '00:00',
                                          'text_seconds': '00:00:00', 'part': None})
        self.assertEqual(clock.stamp(14 * 3600 + 5 * 60 + 9)['text_seconds'], '14:05:09')
        self.assertEqual(clock.stamp(45, 6 * 3600)['text_seconds'], '06:00:45', 'under a minute is still told apart')
        self.assertEqual(clock.stamp(86400 + 14 * 3600 + 5 * 60 + 9)['text'], '14:05')
        late = clock.stamp(86399)
        self.assertEqual((late['day'], late['hour'], late['minute'], late['second']), (0, 23, 59, 59))
        self.assertEqual(clock.stamp(86400)['day'], 1)

    def test_the_start_hour_shifts_the_time_of_day_and_the_day_turns_at_midnight(self):
        self.assertEqual(clock.stamp(0, 6 * 3600)['text'], '06:00')
        turned = clock.stamp(18 * 3600, 6 * 3600)
        self.assertEqual((turned['day'], turned['text']), (1, '00:00'))

    def test_parts_of_the_day_are_named_only_when_the_rules_name_them(self):
        parts = [{'name': 'day', 'from_hour': 6}, {'name': 'night', 'from_hour': 21}]
        self.assertEqual([clock.part_of_day(h, parts) for h in (0, 5, 6, 20, 21, 23)],
                         ['night', 'night', 'day', 'day', 'night', 'night'])
        self.assertIsNone(clock.part_of_day(3, []))

    def test_nothing_is_read_from_a_missing_time(self):
        self.assertIsNone(clock.stamp(None))
        self.assertIsNone(clock.reading(None))

    def test_the_data_holds_the_rules_ian_chose(self):
        rules = clock.rules()
        self.assertEqual(rules['start_second_of_day'], 6 * 3600, 'the first Rise opens at dawn')
        self.assertEqual(rules['conversation'], {'seconds_per_word': 2})
        self.assertEqual([(p['name'], p['from_hour']) for p in rules['day_parts']],
                         [('morning', 6), ('afternoon', 12), ('evening', 18), ('night', 22)])
        self.assertEqual(clock.data()['day_parts'], rules['day_parts'], 'one set of names for every game')
        self.assertEqual(clock.data()['living_world']['start_second_of_day'], 0)
        self.assertEqual([clock.world_stamp(h * 3600)['part'] for h in (5, 6, 11, 12, 17, 18, 21, 22)],
                         ['night', 'morning', 'morning', 'afternoon', 'afternoon', 'evening', 'evening', 'night'])

    def test_talk_is_counted_by_the_second_two_seconds_a_word(self):
        s = {'day_clock': clock.rules()}
        words = lambda n: ' '.join(['word'] * n)
        self.assertEqual([clock.conversation_seconds(s, words(n)) for n in (1, 5, 30, 45, 300)],
                         [2, 10, 60, 90, 600])
        self.assertEqual(clock.conversation_seconds({}, words(300)), 0, 'a game without a clock: talk takes no time')


class FirstRiseClockTests(_NeedsHelpers, unittest.TestCase):
    def speak(self, w, key='speech', to='oren', words='I would like to ask about the clearing.'):
        request = communication.prepare(w, request_id=key, actor='founder', recipient=to,
            channel_id='commons-local', command='speak', details={}, intention=words,
            source_ref='explicit-player-speech', branch_id='branch-1', restore_id='restore-1')
        with tempfile.TemporaryDirectory() as directory:
            host = AtomicTestHost(directory, w)
            scope = WorldScope(w.s['campaign_id'], 'branch-1', 'restore-1', w.checksum())
            return communication.execute(w, request, current_scope=scope, persist=host.persist, explicitly_accepted=True)

    def test_a_game_started_without_a_clock_keeps_its_meaning(self):
        c = choices(needs_profile=NEEDS)
        self.assertNotIn('clock_setup', preview(c))
        w = self.world(needs_profile=NEEDS)
        self.assertNotIn('day_clock', w.s)
        self.act(w, 'wait_hour')
        result = self.speak(w)
        self.assertEqual(result['elapsed_status'], 'not_resolved')
        self.assertNotIn('elapsed_seconds', result)
        self.assertNotIn('elapsed_seconds', w.s['communication_results']['speech'])
        self.assertIsNone(clock.of_settlement(w.s))
        sheet = H.settlement_household(w.s, 'founder')
        self.assertIsNone(sheet['clock'])
        self.assertTrue(all(r['clock'] is None for r in H.settlement_receipts(w.s, 'founder')))
        # The conversation is still placed in time by its order: after the hour that had passed.
        view = P.people(w.s, 'founder')
        self.assertIsNone(view['clock'])
        said = {p['id']: p for p in view['people']}['oren']['said_to'][0]
        self.assertEqual((said['at_seconds'], said['at_clock']), (3600, None))
        with self.assertRaises(ValueError):
            preview(choices(clock_profile='clock-0'))

    def test_a_clocked_game_tells_the_time_and_stamps_what_happens(self):
        c = choices(needs_profile=NEEDS, clock_profile='clock-1')
        self.assertEqual(preview(c)['clock_setup']['start_second_of_day'], 6 * 3600)
        w = self.world(needs_profile=NEEDS, clock_profile='clock-1')
        opening = clock.of_settlement(w.s)
        self.assertEqual((opening['text'], opening['part']), ('06:00', 'morning'))
        self.act(w, 'walk_clearing')
        now = clock.of_settlement(w.s)
        self.assertEqual((now['schema'], now['profile'], now['day'], now['text'], now['elapsed_seconds']),
                         ('fulcrum-clock-1', 'clock-1', 0, '06:05', 300))
        self.act(w, 'walk_commons')
        self.act(w, 'wait_hour')
        result = self.speak(w)  # eight words: sixteen seconds
        self.assertEqual((result['elapsed_status'], result['elapsed_seconds'], result['duration_seconds']), ('clocked', 4200, 16))
        self.assertEqual(result['clock']['text'], '07:10')
        self.assertEqual(w.s['elapsed_time']['seconds'], 4216)
        self.assertEqual(communication.native.presentation(w, 'founder', 'speech')['clock']['text'], '07:10')
        receipts = H.settlement_receipts(w.s, 'founder')
        self.assertEqual(receipts[-1]['clock']['text'], '07:10', 'the last thing the founder did ended at 07:10')
        sheet = H.settlement_household(w.s, 'founder')
        self.assertEqual(sheet['clock']['text_seconds'], '07:10:16')
        view = P.people(w.s, 'founder')
        self.assertEqual(view['clock']['text_seconds'], '07:10:16')
        oren = {p['id']: p for p in view['people']}['oren']
        self.assertEqual((oren['said_to'][0]['at_seconds'], oren['said_to'][0]['at_clock']['text']), (4200, '07:10'))
        self.assertEqual(oren['first_met_clock']['text'], '06:00')
        self.assertEqual(oren['known'][0]['at_clock']['text'], '06:00')
        # The rules the game began with stay in the save, whatever the data file says later.
        loaded = CoreWorld.load(w.save())
        with with_rules(start_second_of_day=0):
            self.assertEqual(clock.of_settlement(loaded.s), clock.of_settlement(w.s))
        self.assertEqual(P.people(json.loads(json.dumps(w.s, sort_keys=True)), 'founder'), view)

    def test_the_world_carries_on_while_people_talk(self):
        w = self.world(needs_profile=NEEDS, clock_profile='clock-1')
        for _ in range(5):
            self.act(w, 'wait_hour')
        self.assertEqual(w.s['elapsed_time']['seconds'], 5 * 3600)
        speech = ' '.join(['word'] * 150)  # five minutes
        for index in range(12):
            result = self.speak(w, key=f'speech-{index}', words=f'{speech} {index}'[5:])
            self.assertEqual((result['elapsed_seconds'], result['duration_seconds']), (5 * 3600 + 300 * index, 300))
        self.assertEqual(w.s['elapsed_time']['seconds'], 6 * 3600)
        self.assertEqual(clock.of_settlement(w.s)['text'], '12:00')
        self.assertIn('21600:founder-home', w.s['provision']['assessments'], 'the meal fell due while they talked')
        self.assertEqual(w.s['provision']['next_at'], 12 * 3600)
        said = {p['id']: p for p in P.people(w.s, 'founder')['people']}['oren']['said_to']
        self.assertEqual([e['at_seconds'] for e in said], [5 * 3600 + 300 * i for i in range(12)])
        self.assertEqual((said[-1]['at_clock']['text'], said[-1]['at_clock']['part']), ('11:55', 'morning'))
        again = self.speak(w, key='speech-3', words=f'{speech} 3'[5:])
        self.assertEqual(w.s['elapsed_time']['seconds'], 6 * 3600, 'a repeated request passes no more time')
        self.assertEqual(again['elapsed_seconds'], 5 * 3600 + 900)

    def test_the_grant_and_a_neighbours_agreement_carry_the_time_they_were_spoken(self):
        def elin_and_oren(state):
            people = {p['id']: p for p in P.people(state, 'founder')['people']}
            return people['elin']['obligations'][0], [o for o in people['oren']['obligations'] if o['kind'] == 'move_to_camp']
        w = self.world(permission='seek', clock_profile='clock-1')
        self.act(w, 'wait_hour')
        self.act(w, 'request_grant')
        asked = w.s['elapsed_time']['seconds']
        self.assertGreater(asked, 0)
        grant, moves = elin_and_oren(w.s)
        self.assertEqual((grant['status'], grant['since_seconds'], grant['since_clock']['text']), ('offered', asked, clock.settlement_stamp(w.s, asked)['text']))
        self.assertEqual(moves, [])
        self.act(w, 'wait_hour')
        self.act(w, 'accept_grant')
        accepted = w.s['elapsed_time']['seconds']
        self.act(w, 'walk_clearing'); self.act(w, 'found'); self.act(w, 'walk_commons'); self.act(w, 'wait_hour')
        self.act(w, 'invite')
        invited = w.s['elapsed_time']['seconds']
        self.act(w, 'wait_hour')
        grant, moves = elin_and_oren(w.s)
        self.assertEqual((grant['status'], grant['since_seconds'], grant['since_clock']['text']), ('accepted', accepted, clock.settlement_stamp(w.s, accepted)['text']))
        self.assertGreater(accepted, asked)
        self.assertEqual(w.s['migrations']['oren-move']['status'], 'agreed')
        self.assertEqual((moves[0]['since_seconds'], moves[0]['since_clock']), (invited, clock.settlement_stamp(w.s, invited)))
        self.assertGreater(invited, accepted)
        # A game without a clock is placed by the same seconds and has no time of day.
        plain = self.world(permission='seek')
        self.act(plain, 'wait_hour'); self.act(plain, 'request_grant')
        grant, _ = elin_and_oren(plain.s)
        self.assertEqual((grant['since_seconds'], grant['since_clock']), (plain.s['elapsed_time']['seconds'], None))
        # A grant held from the opening dates from the opening.
        held = self.world(permission='held', clock_profile='clock-1')
        grant, _ = elin_and_oren(held.s)
        self.assertEqual((grant['since_seconds'], grant['since_clock']['text']), (0, '06:00'))
        # A save that kept no receipt for the talk still loads, and leaves the time empty as before.
        old = copy.deepcopy(w.s)
        old['settlement_receipts']['founder'] = {}
        grant, moves = elin_and_oren(old)
        self.assertEqual((grant['since_seconds'], grant['since_clock'], moves[0]['since_seconds']), (None, None, None))

    def test_unstamped_conversations_are_placed_by_their_order(self):
        w = self.world(needs_profile=NEEDS)
        self.speak(w, key='first')
        self.act(w, 'wait_hour')
        self.act(w, 'wait_hour')
        self.speak(w, key='second')
        results = w.s['communication_results']
        self.assertEqual(clock.conversation_time(w.s, results['first']), (0, 0))
        self.assertEqual(clock.conversation_time(w.s, results['second']), (7200, 0))


class LivingWorldClockTests(unittest.TestCase):
    def test_the_living_duchy_reads_the_same_clock(self):
        game = R.new_game({'seed': 7})
        self.assertEqual(R.clock_now(game)['text'], '00:00')
        receipt = R.command(game, 'w1', 'wait', hours=14)
        self.assertTrue(receipt['committed'], receipt)
        self.assertEqual((receipt['began']['text'], receipt['clock']['text']), ('00:00', '14:00'))
        home = R.household(game)
        self.assertEqual((home['clock']['hour'], home['clock']['profile']), (home['hour'], 'living-world'))
        self.assertEqual(home['clock']['day'], home['day'])
        sheet = R.household_sheet(game, limit=0)
        self.assertEqual(sheet['clock'], R.clock_now(game))
        for entry in sheet['ledger']['entries']:
            self.assertEqual(entry['at_clock'], clock.world_stamp(entry['at_seconds']))
            self.assertEqual(entry['at_clock']['day'], entry['day'])


if __name__ == '__main__':
    unittest.main()
