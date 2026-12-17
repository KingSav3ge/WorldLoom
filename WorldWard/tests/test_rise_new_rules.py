"""A new first Rise started from this app plays by the current rule sets; earlier games are unchanged."""
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import make_server
from rise_campaigns import NEW_GAME_PROFILES, new_game_choices
from settlement_runtime import ACTIONS

BASE = {'template_id': 'R00', 'founder_name': 'Ari', 'household_name': 'Ari household',
        'settlement_name': 'Willow Camp', 'region_name': 'Greywater Reach', 'date_label': 'Spring, Year 1',
        'company': 'solo', 'permission': 'held', 'supplies': 'basic'}


class RiseNewRulesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server = make_server(0, self.tmp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.token = self.call('/api/campaigns')['token']

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(); self.tmp.cleanup()

    def call(self, path, data=None):
        headers = {'Content-Type': 'application/json', 'X-IRGS-Token': getattr(self, 'token', '')}
        request = Request(self.url + path, data=None if data is None else json.dumps(data).encode(), headers=headers)
        with urlopen(request, timeout=15) as response: return json.load(response)

    def begin(self, request='new-rules', new_game=True, **overrides):
        body = {'choices': {**BASE, **overrides}}
        if new_game: body['new_game'] = True
        review = self.call('/api/rise/preview', body)
        saved = self.call('/api/rise/create', {'name': 'New rules fixture', 'choices': review['choices'],
            'review_digest': review['review_digest'], 'request_id': request})
        return review, saved

    def act(self, saved, selected):
        result = self.call('/api/rise/action', {'id': saved['id'], 'revision': saved['revision'], 'actor': 'founder',
            'action': selected, 'request_id': f'action-{saved["revision"]}'})
        saved['revision'] = result['revision']
        return result

    def settlement(self, saved):
        return self.call('/api/playthrough/' + saved['id'])['settlement']

    def test_the_current_rule_sets_are_the_ones_the_engine_offers(self):
        self.assertEqual(NEW_GAME_PROFILES, {'needs_profile': 'rise-needs-4', 'clock_profile': 'clock-1',
            'reply_profile': 'rise-replies-2', 'wording_profile': 'rise-words-1'})
        filled = new_game_choices(dict(BASE))
        self.assertEqual({key: filled[key] for key in NEW_GAME_PROFILES}, NEW_GAME_PROFILES)
        self.assertEqual(BASE, {key: filled[key] for key in BASE})
        # The player's own choices stand: an earlier needs set, or none at all.
        self.assertEqual(new_game_choices({**BASE, 'needs_profile': 'rise-needs-2'})['needs_profile'], 'rise-needs-2')
        without = new_game_choices({**BASE, 'needs_profile': ''})
        self.assertNotIn('needs_profile', without)
        self.assertEqual(without['clock_profile'], 'clock-1')
        self.assertEqual(new_game_choices(None), None)

    def test_a_new_game_is_reviewed_and_started_with_all_four_rule_sets(self):
        review, saved = self.begin()
        for key, profile in NEW_GAME_PROFILES.items():
            self.assertEqual(review['choices'][key], profile)
        for part in ('needs_setup', 'clock_setup', 'reply_setup', 'wording_setup'):
            self.assertIn(part, review)
        view = self.settlement(saved)
        self.assertEqual(view['clock']['schema'], 'fulcrum-clock-1')
        self.assertEqual((view['clock']['text'], view['clock']['day'], view['clock']['part']), ('06:00', 0, 'morning'))
        self.assertEqual(view['household']['clock'], view['clock'])

    def test_a_plain_request_is_reviewed_exactly_as_sent_and_an_old_style_game_is_unchanged(self):
        review, saved = self.begin(request='old-style', new_game=False)
        self.assertFalse(set(NEW_GAME_PROFILES) & set(review['choices']))
        view = self.settlement(saved)
        self.assertIsNone(view['clock'])
        self.assertEqual(view['actions'], [{'id': key, 'title': title, 'description': text} for key, title, text in ACTIONS])
        self.act(saved, 'walk_clearing')
        result = self.act(saved, 'found')
        self.assertIn('You establish Willow Camp', result['narrative'])

    def test_the_action_list_uses_the_plain_words_and_keeps_ids_and_titles(self):
        _, saved = self.begin()
        listed = self.settlement(saved)['actions']
        self.assertEqual([(a['id'], a['title']) for a in listed], [(key, title) for key, title, _ in ACTIONS])
        self.assertNotEqual([a['description'] for a in listed], [text for _, _, text in ACTIONS])
        self.assertFalse([a for a in listed if 'selected fictional travel model' in a['description']])

    def test_the_household_sheet_shows_the_stores_the_pack_and_readable_labels(self):
        _, saved = self.begin()
        stores = self.settlement(saved)['household']['stores']
        self.assertEqual(stores['site_name'], 'The commons')
        grain = next(item for item in stores['items'] if item['material'] == 'grain')
        self.assertEqual((grain['quantity'], grain['text'], grain['free']), (12, '12 portions', 10))
        self.assertEqual(grain['set_aside'][0]['why_text'], 'kept as seed')
        self.assertEqual(stores['carried'][0]['items'], [])
        packed = self.act(saved, 'pack_food')
        self.assertIn('You pack 4 grain portion(s)', packed['narrative'])
        sheet = self.settlement(saved)['household']
        self.assertEqual(sheet['stores']['carried'][0]['items'][0]['text'], '4 portions')
        self.assertEqual(next(i for i in sheet['stores']['items'] if i['material'] == 'grain')['quantity'], 8)
        self.act(saved, 'walk_clearing'); self.act(saved, 'found'); self.act(saved, 'build'); self.act(saved, 'wait_hour')
        sheet = self.settlement(saved)['household']
        entry = sheet['ledger']['entries'][-1]
        self.assertEqual((entry['direction'], entry['direction_text']), ('used', 'Used'))
        self.assertRegex(entry['at_clock']['text'], r'^\d\d:\d\d$')
        self.assertFalse(sheet['sections']['age']['available'])
        self.assertTrue(sheet['sections']['age']['note'])

    def test_a_refused_attempt_says_why_and_the_clock_moves_with_play(self):
        _, saved = self.begin()
        with self.assertRaises(HTTPError) as refused:
            self.act(saved, 'found')
        message = json.load(refused.exception)['error']
        self.assertEqual(message, 'You need to be at the clearing. Nothing changed and no time passed.')
        self.assertEqual(self.settlement(saved)['clock']['text'], '06:00')
        self.act(saved, 'walk_clearing')
        self.assertEqual(self.settlement(saved)['clock']['text'], '06:05')
        waited = self.act(saved, 'wait_hour')
        self.assertIn('It is now 07:05.', waited['narrative'])

    def test_the_latest_meal_time_carries_a_clock_stamp_only_in_a_clocked_game(self):
        _, saved = self.begin()
        for _ in range(8):
            self.act(saved, 'wait_hour')
        provision = self.settlement(saved)['provision']
        self.assertEqual(provision['at_clock']['text'], '12:00')
        _, old = self.begin(request='old-meal', new_game=False, needs_profile='rise-needs-3')
        for _ in range(8):
            self.act(old, 'wait_hour')
        self.assertIsNone(self.settlement(old)['provision']['at_clock'])

    def test_the_setup_screen_asks_for_a_new_game_and_reads_the_sheet(self):
        script = (Path(__file__).resolve().parents[1] / 'static' / 'rise.js').read_text(encoding='utf-8')
        self.assertIn("api('rise/preview',{choices,new_game:true}", script)
        self.assertIn("needs_profile:'rise-needs-4'", script)
        for name in ('riseHouseholdMarkup', 'riseClockLabel', 'direction_text', 'status_text', 'kind_text', 'why_text'):
            self.assertIn(name, script)


if __name__ == '__main__':
    unittest.main()
