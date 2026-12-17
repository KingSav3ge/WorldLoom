"""Reader status (fulcrum-reader-status-1): AI on or off, why, what is left, who read the last line."""
import _engine_path  # noqa: F401
import json
import tempfile
import unittest
from pathlib import Path

import claude_reader as C
import reader_status as S

KEY = lambda: 'synthetic-key'  # noqa: E731
FIELDS = {'schema', 'ai', 'reason', 'reason_text', 'next_reader', 'model', 'requests', 'turns', 'last_line',
          'playable', 'play_text', 'notice'}


class ReaderStatusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'reader.json'

    def budget(self, limit=5, used=0):
        b = C.ReaderBudget(self.path, limit)
        for _ in range(used):
            b.reserve()
        return b

    def test_on_with_a_key_and_room_in_the_limit(self):
        s = S.status(budget=self.budget(5, 2), credential_reader=KEY)
        self.assertEqual(set(s), FIELDS)
        self.assertEqual((s['schema'], s['ai'], s['reason'], s['next_reader']), (S.SCHEMA, 'on', 'ready', 'claude'))
        self.assertEqual(s['requests'], {'limit': 5, 'used': 2, 'left': 3})
        self.assertEqual((s['model'], s['turns'], s['last_line'], s['notice']), ('claude-haiku-5-5', None, None, None))
        self.assertIs(s['playable'], True)

    def test_each_reason_for_off_in_the_order_the_reader_checks_them(self):
        room = self.budget()
        cases = [('reader_off', dict(enabled=False, budget=room, credential_reader=KEY)),
                 ('turns_spent', dict(budget=room, credential_reader=KEY, turns={'left': 0})),
                 ('model_not_reviewed', dict(budget=room, credential_reader=KEY, model='some-other-model')),
                 ('credential_unavailable', dict(budget=room, credential_reader=lambda: None)),
                 ('credential_unavailable', dict(budget=room, credential_reader=lambda: 1 / 0)),
                 ('budget_spent', dict(budget=None, credential_reader=KEY)),
                 ('budget_spent', dict(budget=C.ReaderBudget(self.path, 0), credential_reader=KEY))]
        for reason, how in cases:
            with self.subTest(reason=reason):
                s = S.status(**how)
                self.assertEqual((s['ai'], s['reason'], s['next_reader'], s['playable']), ('off', reason, 'rules', True))
                self.assertEqual(s['reason_text'], S.data()['ai_reasons'][reason])
                self.assertEqual(set(s), FIELDS)
        self.assertEqual(S.status(enabled=False, turns={'left': 0})['reason'], 'reader_off')

    def test_status_agrees_with_what_the_reader_then_does(self):
        w = {'people': {'f': {'name': 'Aldith', 'location': 'x', 'alive': True, 'household': 'h'}},
             'stocks': {'h': {}}, 'away': {}, 'rules': {'freetext': 'freetext-2', 'contests': 'contest-1-grounded'}}
        for how in (dict(enabled=False, credential_reader=KEY), dict(credential_reader=lambda: ''),
                    dict(credential_reader=KEY, model='some-other-model')):
            s = S.status(budget=self.budget(), **how)
            r = C.read(w, 'f', 'I look around', budget=self.budget(), **how)
            self.assertEqual((s['ai'], s['reason']), ('off', r.reason))
        spent = C.ReaderBudget(self.path, 0)
        self.assertEqual(C.read(w, 'f', 'I look around', budget=spent, credential_reader=KEY).reason,
                         S.status(budget=spent, credential_reader=KEY)['reason'])

    def test_an_unreadable_count_is_shown_as_spent_never_as_room(self):
        self.path.write_text('not a count', encoding='utf-8')
        s = S.status(budget=C.ReaderBudget(self.path, 9), credential_reader=KEY)
        self.assertEqual((s['ai'], s['requests']), ('off', {'limit': 9, 'used': 9, 'left': 0}))
        self.assertEqual(s['notice']['key'], 'device-out')

    def test_the_account_turns_are_reported_as_the_app_counted_them(self):
        s = S.status(budget=self.budget(), credential_reader=KEY,
                     turns={'left': 120, 'allowance': 400, 'renews': ' 1 January '})
        self.assertEqual((s['ai'], s['turns'], s['notice']),
                         ('on', {'left': 120, 'allowance': 400, 'renews': '1 January'}, None))
        for bad in (5, {}, {'left': -1}, {'left': 1.5}, {'left': True}, {'left': 3, 'allowance': 'many'},
                    {'left': 3, 'renews': ''}, {'left': 3, 'renews': 'x' * 61}):
            with self.assertRaises(ValueError):
                S.status(turns=bad)

    def test_notices_follow_the_data_file(self):
        n = S.data()['notices']
        marks = sorted(n['warn_at_turns_left'])
        self.assertTrue(marks and n['tell_when_out'], 'the designer chose warnings before the notice at zero')
        above = S.status(app_reader=True, turns={'left': marks[-1] + 1})
        self.assertEqual((above['ai'], above['notice']), ('on', None))
        for mark in marks:
            s = S.status(app_reader=True, turns={'left': mark})
            self.assertEqual((s['notice']['key'], s['notice']['level']), (f'low-{mark}', 'low'))
            self.assertIn(str(mark), s['notice']['text'])
        self.assertEqual(S.status(app_reader=True, turns={'left': 1})['notice']['key'], f'low-{marks[0]}')
        out = S.status(app_reader=True, turns={'left': 0, 'renews': '1 January'})
        self.assertEqual((out['ai'], out['reason'], out['notice']['key'], out['notice']['level']),
                         ('off', 'turns_spent', 'out', 'out'))
        self.assertIn('1 January', out['notice']['text'])
        self.assertIn('keep playing', out['notice']['text'])
        self.assertNotIn('{', out['notice']['text'] + S.status(app_reader=True, turns={'left': 0})['notice']['text'])

    def test_an_app_with_its_own_ai_service_needs_no_key_or_limit_here(self):
        s = S.status(app_reader=True, turns={'left': 300, 'allowance': 400})
        self.assertEqual((s['ai'], s['reason'], s['model'], s['requests']), ('on', 'ready', None, None))
        self.assertEqual(S.status(app_reader=True, enabled=False)['reason'], 'reader_off')
        self.assertEqual(S.status(app_reader=True, model='the-apps-model')['model'], 'the-apps-model')

    def test_who_read_the_last_line(self):
        read = C.Reading({'actions': []}, 'claude', 'read', model='claude-haiku-5-5', request_id='req_1',
                         usage={'input_tokens': 9})
        s = S.status(budget=self.budget(), credential_reader=KEY, last=read)
        self.assertEqual(s['last_line'], {'reader': 'claude', 'reason': 'read', 'model': 'claude-haiku-5-5',
                                          'reason_text': S.data()['line_reasons']['read']})
        slow = S.status(last={'source': 'rules', 'reason': 'transport_timeout', 'model': 'claude-haiku-5-5'})
        self.assertEqual((slow['last_line']['reader'], slow['last_line']['model']), ('rules', None))
        self.assertIn('too long', slow['last_line']['reason_text'])
        odd = S.status(last={'source': 'rules', 'reason': 'a_code_from_a_later_edition', 'model': None})
        self.assertEqual(odd['last_line']['reason_text'], S.data()['line_reasons']['other'])
        for bad in ('claude', {'source': 'someone'}, {'source': 'rules'}):
            with self.assertRaises(ValueError):
                S.status(last=bad)

    def test_nothing_secret_and_nothing_written(self):
        secret = 'SYNTHETIC-SERVER-SECRET'
        b = self.budget(5, 1)
        before = self.path.read_text(encoding='utf-8')
        s = S.status(budget=b, credential_reader=lambda: secret)
        self.assertNotIn(secret, json.dumps(s))
        self.assertEqual(self.path.read_text(encoding='utf-8'), before)
        self.assertEqual(s, S.status(budget=b, credential_reader=lambda: secret))

    def test_every_reader_reason_has_words(self):
        import inspect
        import re
        codes = set(re.findall(r"_rules\('([a-z_]+)'", inspect.getsource(C.read)))
        codes |= set(re.findall(r"'([a-z_]+)' if ", inspect.getsource(C.read)))
        codes |= set(re.findall(r"else '([a-z_]+)'", inspect.getsource(C.read)))
        texts = S.data()['line_reasons']
        generic = {'output_limit', 'route_mismatch', 'incomplete_output', 'malformed_output'}
        self.assertEqual({c for c in codes if c not in texts}, generic, 'these four share the general sentence')
        for text in list(texts.values())[1:] + list(S.data()['ai_reasons'].values())[1:]:
            self.assertNotRegex(text, r'[_{}]|token|API|budget')


if __name__ == '__main__':
    unittest.main()
