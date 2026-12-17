"""The optional free-text reader in living Rise, through the local host, with a stand-in for Claude."""
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import make_server  # noqa: E402
import _engine_tests  # noqa: F401,E402  (Engine on the path)
import operator_setup  # noqa: E402

try:
    import claude_reader
    from openai_proposals import HTTPReply
except ImportError:
    claude_reader = None

BLANK = {'target': '', 'instrument': '', 'intent': 'none', 'sneak': False, 'confidence': 90, 'what': '',
         'area': '', 'project': '', 'quantity': 0, 'all': False, 'hours': 0, 'until': ''}
ODD = 'We are low on kindling so I head out to pick up whatever dry sticks lie about'


@unittest.skipIf(claude_reader is None, 'the pinned Engine has no Claude reader')
class LivingRiseReaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.private = self.root / 'private'
        self.private.mkdir(mode=0o700)
        self.profile = self.private / 'reader.json'
        self.profile.write_text(json.dumps({'schema_version': 1, 'enabled': True, 'model': 'claude-haiku-5-5',
                                            'budget_requests': 2, 'private_dir': str(self.private / 'technical')}))
        self.profile.chmod(0o600)
        self.sent = []
        self.answer = {'speech': [], 'actions': [{'verb': 'gather', **BLANK, 'what': 'brush'}], 'hopes': [],
                       'unrecognised': []}
        for target, value in (('claude_reader._http_post', self.fake_post),):
            p = patch(target, side_effect=value); p.start(); self.addCleanup(p.stop)
        env = patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'SYNTHETIC-SECRET-NEVER-DISPLAY'})
        env.start(); self.addCleanup(env.stop)

    def fake_post(self, request, *, timeout):
        self.sent.append(json.loads(request.data))
        body = {'id': 'msg_x', 'type': 'message', 'role': 'assistant', 'model': 'claude-haiku-5-5',
                'stop_reason': 'end_turn', 'usage': {'input_tokens': 1, 'output_tokens': 1},
                'content': [{'type': 'text', 'text': json.dumps(self.answer)}]}
        return HTTPReply(200, json.dumps(body).encode(), 'req_x')

    def start(self, wait=8, **options):
        self.server = make_server(0, self.root / 'saves', **options)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), self.thread.join()))
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.token = self.call('/api/campaigns')['token']
        self.made = self.call('/api/living-rise/create', {'name': 'Reader', 'founder_name': 'Aldith',
                                                          'company': 'sibling', 'request_id': 'lr-create-1'})
        if wait:
            self.send('w', 'wait', {'hours': wait})  # work needs daylight

    def call(self, path, data=None):
        headers = {'Content-Type': 'application/json'}
        if hasattr(self, 'token'): headers['X-IRGS-Token'] = self.token
        request = Request(self.url + path, data=None if data is None else json.dumps(data).encode(), headers=headers)
        with urlopen(request, timeout=300) as response:
            return json.load(response)

    def send(self, request, verb, args):
        revision = self.call('/api/living-rise/game/' + self.made['id'])['revision']
        return self.call('/api/living-rise/command', {'id': self.made['id'], 'request_id': request, 'verb': verb,
                                                      'args': args, 'revision': revision})

    @unittest.skipIf(os.name == 'nt', 'POSIX ownership checks')
    def test_claude_reads_words_the_word_list_cannot_and_the_engine_plays_them(self):
        self.start(rise_reader_config_path=self.profile)
        first = self.send('a-1', 'act', {'text': ODD})
        self.assertEqual(first['reader'], {'source': 'claude', 'reason': 'read', 'model': 'claude-haiku-5-5'})
        self.assertTrue(first['receipt']['committed'])
        self.assertEqual(first['receipt']['result']['attempts'][0]['verb'], 'gather')
        self.assertEqual(len(self.sent), 1)
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps([first, self.sent]))
        # A retry of the same request is the same receipt and does not ask Claude again.
        again = self.send('a-1', 'act', {'text': ODD})
        self.assertTrue(again['replayed'])
        self.assertEqual(again['receipt'], first['receipt'])
        self.assertEqual(len(self.sent), 1)
        # The request ceiling (2 here) is hard; past it the Engine's own word list reads.
        self.send('a-2', 'act', {'text': ODD})
        third = self.send('a-3', 'act', {'text': 'I gather firewood'})
        self.assertEqual(third['reader']['source'], 'rules')
        self.assertEqual(third['reader']['reason'], 'budget_spent')
        self.assertTrue(third['receipt']['committed'])
        self.assertEqual(len(self.sent), 2)
        self.assertEqual(json.loads((self.private / 'technical' / 'rise-reader.json').read_text())['requests'], 2)

    @unittest.skipIf(os.name == 'nt', 'POSIX ownership checks')
    def test_confirming_a_warning_reuses_the_reading_instead_of_paying_twice(self):
        self.start(wait=0, rise_reader_config_path=self.profile)  # at midnight the household is at home
        self.answer = {'speech': [], 'hopes': [], 'unrecognised': [], 'actions': []}
        text = 'I punch my brother in the mouth'
        def post(request, *, timeout):
            shown = json.loads(json.loads(request.data)['messages'][0]['content'])
            self.answer['actions'] = [{'verb': 'strike', **BLANK, 'target': shown['people_here'][0]['id'],
                                       'intent': 'hurt'}]
            return self.fake_post(request, timeout=timeout)
        with patch('claude_reader._http_post', side_effect=post):
            warned = self.send('p-1', 'act', {'text': text})
            self.assertEqual(warned['receipt']['result']['status'], 'confirm', (warned, self.sent))
            done = self.send('p-2', 'act', {'text': text, 'confirmed': True})
        self.assertTrue(done['receipt']['committed'])
        self.assertEqual(done['reader']['source'], 'claude')
        self.assertEqual(len(self.sent), 1)

    def test_without_a_profile_or_with_a_bad_one_nothing_changes(self):
        self.profile.write_text(json.dumps({'schema_version': 1, 'enabled': True, 'model': 'unreviewed',
                                            'budget_requests': 2, 'private_dir': str(self.private / 'technical'),
                                            'api_key': 'PRIVATE-LEAK-ATTEMPT'}))
        with self.assertRaises(ValueError):
            operator_setup.load_reader_configuration(self.profile, self.root / 'saves')
        self.start(rise_reader_config_path=self.profile)
        played = self.send('a-1', 'act', {'text': 'I gather firewood'})
        self.assertNotIn('reader', played)
        self.assertTrue(played['receipt']['committed'])
        self.assertEqual(self.sent, [])


if __name__ == '__main__':
    unittest.main()
