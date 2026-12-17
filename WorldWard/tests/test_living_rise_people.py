"""The living-duchy Rise passes on the engine's people data (fulcrum-people-1) as `people_known`, unchanged."""
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import make_server  # noqa: E402
import living_rise  # noqa: E402


class LivingRisePeopleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = make_server(0, cls.tmp.name)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'
        cls.token = cls.call('/api/campaigns')['token']
        cls.made = cls.call('/api/living-rise/create', {'name': 'Synthetic people', 'founder_name': 'Aldith',
                                                        'company': 'sibling', 'request_id': 'lrp-create-1'})

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); cls.tmp.cleanup()

    @classmethod
    def call(cls, path, data=None):
        headers = {'Content-Type': 'application/json'}
        if hasattr(cls, 'token'):
            headers['X-IRGS-Token'] = cls.token
        request = Request(cls.url + path, data=None if data is None else json.dumps(data).encode(), headers=headers)
        with urlopen(request, timeout=300) as response:
            return json.loads(response.read())

    def view(self):
        return self.call('/api/living-rise/game/' + self.made['id'])

    def send(self, key, verb, args=None):
        return self.call('/api/living-rise/command', {'id': self.made['id'], 'revision': self.view()['revision'],
                                                      'request_id': key, 'verb': verb, 'args': args or {}})

    def test_1_a_new_game_lists_the_household_and_the_steward(self):
        g = self.view()
        self.assertIn('here', g['people'], 'the list of people in sight is unchanged')
        known = g['people_known']
        self.assertEqual((known['schema'], known['campaign']), ('fulcrum-people-1', 'rise-world'))
        self.assertEqual([p['name'] for p in known['people']], ['Rowan', 'Elin'])
        self.assertEqual(known['people'][0]['first_met_how_text'], 'Your household')
        self.assertEqual(known['people'][1]['relationship']['label'], 'neutral')

    def test_1b_a_new_game_starts_on_the_rules_for_new_games(self):
        self.assertEqual(self.view()['profile'], living_rise._engine().NEW_GAME_PROFILE)
        self.assertEqual(self.view()['profile'], 'rise-world-3')

    def test_2_it_is_the_engines_own_data(self):
        self.send('p-1', 'wait', {'hours': 8})
        g = self.view()
        game = living_rise._engine().load(str(Path(self.tmp.name) / 'living-rise' / (self.made['id'] + '.json.gz')))
        self.assertEqual(g['people_known'], json.loads(json.dumps(living_rise._engine().people_sheet(game))))

    def test_3_an_engine_without_the_people_data_gives_none(self):
        R = living_rise._engine()
        game = R.load(str(Path(self.tmp.name) / 'living-rise' / (self.made['id'] + '.json.gz')))
        held = R.people_sheet
        del R.people_sheet
        try:
            shown = living_rise.present(game, {'id': 'x', 'name': 'x', 'revision': 0})
        finally:
            R.people_sheet = held
        self.assertIsNone(shown['people_known'])
        self.assertIn('here', shown['people'])


if __name__ == '__main__':
    unittest.main()
