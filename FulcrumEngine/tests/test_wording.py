"""Plain words for the first Rise (profile rise-words-1): opt-in, words only, old games unchanged."""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'runtime'))

import reasons
import wording
from core_world import CoreWorld
from irgs_reference import InvalidEvent
from settlement_runtime import ACTIONS, SAFE_FAILURE, actions_for, execute
from settlement_setup import initialize, preview

BASE = {'template_id': 'R00', 'founder_name': 'Ari', 'household_name': 'Ari household',
        'settlement_name': 'Willow Camp', 'region_name': 'Greywater Reach', 'date_label': 'Spring, Year 1',
        'company': 'sibling', 'permission': 'seek', 'supplies': 'basic',
        'needs_profile': 'rise-needs-3', 'clock_profile': 'clock-1', 'reply_profile': 'rise-replies-2'}
BARE_SECONDS = re.compile(r'\b\d+(?:/\d+)? (?:elapsed )?seconds\b')
ENGINE_WORDS = ('process boundary', 'Testimony from', 'committed facts', 'local records', 'settlement action', 'founder')


def start(plain, campaign='wording-test', **extra):
    choices = dict(BASE, **extra)
    if plain:
        choices['wording_profile'] = 'rise-words-1'
    return initialize(choices, preview(choices)['review_digest'], campaign)


def play(world, actions):
    shown = []
    for number, action in enumerate(actions):
        try:
            shown.append(execute(world, f'step-{number}', 'founder', action, 'wording-test')['presentation']['text'])
        except InvalidEvent as refused:
            shown.append(str(refused))
    return shown


OPENING = ['inspect', 'found', 'request_grant', 'accept_grant', 'invite', 'walk_clearing', 'found', 'build',
           'wait_hour', 'forage', 'rest', 'walk_commons', 'wait_hour', 'wait_hour', 'feed_household',
           'walk_commons', 'inspect']


class WordingTest(unittest.TestCase):
    def test_data_is_complete(self):
        rules = wording.rules()
        self.assertEqual(rules['id'], 'rise-words-1')
        self.assertEqual(set(rules['actions']), {key for key, _, _ in ACTIONS})
        text = json.dumps(wording.data()['profiles'], ensure_ascii=False)
        self.assertIsNone(BARE_SECONDS.search(text))
        for word in ENGINE_WORDS:
            self.assertNotIn(word, text)

    def test_unknown_profile_is_refused_at_setup(self):
        with self.assertRaises(ValueError):
            preview(dict(BASE, wording_profile='rise-words-0'))

    def test_a_game_without_the_choice_is_unchanged(self):
        world = start(False)
        self.assertNotIn('wording_rules', world.s)
        self.assertNotIn('wording_setup', preview(BASE))
        self.assertEqual(actions_for(world.s), list(ACTIONS))
        shown = play(world, OPENING)
        self.assertEqual(shown[1], SAFE_FAILURE)
        self.assertIn('seconds worked', shown[0])
        self.assertIn('elapsed seconds pass. You retain control at this process boundary.', shown[8])

    def test_plain_game_uses_no_bare_seconds_or_engine_words(self):
        world = start(True)
        shown = play(world, OPENING)
        for key, title, description in actions_for(world.s):
            shown.append(title + '. ' + description)
        for text in shown:
            self.assertIsNone(BARE_SECONDS.search(text), text)
            for word in ENGINE_WORDS:
                self.assertNotIn(word, text)
        self.assertIn('An hour passes. It is now 07:05.', shown[8])

    def test_refusals_say_why_and_change_nothing(self):
        world = start(True)
        before = world.checksum()
        with self.assertRaises(InvalidEvent) as caught:
            execute(world, 'early', 'founder', 'found', 'wording-test')
        self.assertEqual(str(caught.exception), 'You need to be at the clearing. Nothing changed and no time passed.')
        self.assertTrue(caught.exception.why['recorded'])
        self.assertEqual(caught.exception.why['because'], ['You need to be at the clearing.'])
        self.assertEqual(world.checksum(), before)

    def test_every_published_refusal_reason_fits_the_sentence(self):
        rules = wording.rules()
        for cause, line in reasons.data()['refusals'].items():
            if cause in ('note', 'untold'):
                continue
            text = wording.refusal(rules, line)
            self.assertTrue(text.startswith(line) and text.endswith('no time passed.'))
        self.assertEqual(wording.refusal(rules, None), rules['refusal']['without_reason'])

    def test_same_outcomes_with_and_without_plain_words(self):
        plain, old = start(True, 'same'), start(False, 'same')
        play(plain, OPENING), play(old, OPENING)
        for key in ('stocks', 'projects', 'needs', 'elapsed_time', 'grants', 'settlements', 'material_flows'):
            self.assertEqual(plain.s[key], old.s[key], key)
        self.assertEqual(set(plain.s['settlement_receipts']['founder']), set(old.s['settlement_receipts']['founder']))

    def test_stored_receipts_keep_their_text(self):
        world = start(True)
        play(world, OPENING[:9])
        kept = copy.deepcopy(world.s['settlement_receipts'])
        again = CoreWorld(state=copy.deepcopy(world.s))
        play(again, ['inspect'])
        for key, record in kept['founder'].items():
            self.assertEqual(again.s['settlement_receipts']['founder'][key], record)

    def test_spans(self):
        rules = wording.rules()
        self.assertEqual(wording.span(rules, 43200), '12 hours')
        self.assertEqual(wording.span(rules, 5700), '1 hour 35 minutes')
        self.assertEqual(wording.span(rules, 60), '1 minute')
        self.assertEqual(wording.span(rules, 59), 'less than a minute')
        self.assertEqual(wording.waited(rules, 2952, 3600, '12:00'),
                         '49 minutes pass, and then time stops because something has come due. It is now 12:00.')
        self.assertEqual(wording.waited(rules, 60, 3600), '1 minute passes, and then time stops because something has come due.')
        self.assertEqual(wording.waited(rules, 20, 3600), 'Less than a minute passes, and then time stops because something has come due.')
        self.assertEqual(wording.waited(rules, 0, 3600), 'No time passes: something is already due.')
        self.assertEqual(wording.waited(rules, 3600, 3600), 'An hour passes.')

    def test_speech_names_the_speaker(self):
        rules = wording.rules()
        world = start(True)
        self.assertEqual(wording.speaker_line(rules, world.s, 'founder', 'founder'), 'You say:')
        self.assertEqual(wording.speaker_line(rules, world.s, 'oren', 'founder'), 'Oren says:')


if __name__ == '__main__':
    unittest.main()
