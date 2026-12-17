"""The Claude reader with made-up HTTP replies: no live request, no measure of reading quality."""
import _engine_path  # noqa: F401
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import urllib.error

import claude_reader as C
import freetext
import rise_world as R
from claude_proposals import API_VERSION, ENDPOINT
from openai_proposals import HTTPReply
from test_everyday import OPTIONS, morning

MODEL = 'claude-haiku-5-5'
SECRET = 'SYNTHETIC-SERVER-SECRET'
W = {'people': {'f': {'name': 'Aldith', 'location': 'x', 'alive': True, 'household': 'h'},
                'j': {'name': 'Jory Smith', 'location': 'x', 'alive': True, 'household': 'h2'},
                'far': {'name': 'Mira Far', 'location': 'elsewhere', 'alive': True, 'household': 'h3'}},
     'stocks': {'h': {'knife': 1}}, 'away': {},
     'rules': {'freetext': 'freetext-2', 'contests': 'contest-1-grounded'}}
BLANK = {'target': '', 'instrument': '', 'intent': 'none', 'sneak': False, 'confidence': 90, 'what': '',
         'area': '', 'project': '', 'quantity': 0, 'all': False, 'hours': 0, 'until': ''}


def action(verb, **more):
    return {'verb': verb, **BLANK, **more}


def reply(actions=(), speech=(), hopes=(), unrecognised=(), **changes):
    body = {'speech': list(speech), 'actions': list(actions), 'hopes': list(hopes),
            'unrecognised': list(unrecognised)}
    data = {'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': MODEL,
            'stop_reason': 'end_turn', 'usage': {'input_tokens': 700, 'output_tokens': 90},
            'content': [{'type': 'thinking', 'thinking': '', 'signature': 's'},
                        {'type': 'text', 'text': json.dumps(body)}]}
    data.update(changes)
    return HTTPReply(200, json.dumps(data).encode(), 'req_synthetic')


class ReaderCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.budget = C.ReaderBudget(Path(self.temp.name) / 'private' / 'reader.json', 3)

    def read(self, text, http_reply=None, *, w=W, exception=None, key=SECRET, **more):
        self.post = Mock(return_value=http_reply, side_effect=exception)
        return C.read(w, 'f', text, budget=self.budget, http_post=self.post,
                      credential_reader=lambda: key, **more)


class ReadingTests(ReaderCase):
    def test_one_bounded_request_carries_only_what_the_character_perceives(self):
        text = '"You thieving rat!" I punch Jory in the mouth, sending his teeth flying'
        r = self.read(text, reply([action('strike', target='j', intent='hurt')],
                                  [{'words': 'You thieving rat!', 'to': 'j'}], ['sending his teeth flying']))
        self.assertEqual((r.source, r.reason, r.model), ('claude', 'read', MODEL))
        self.assertEqual(r.usage, {'input_tokens': 700, 'output_tokens': 90})
        self.assertEqual(self.post.call_count, 1)
        sent = self.post.call_args.args[0]
        self.assertEqual(sent.full_url, ENDPOINT)
        self.assertEqual(sent.get_header('X-api-key'), SECRET)
        self.assertEqual(sent.get_header('Anthropic-version'), API_VERSION)
        self.assertNotIn(SECRET, sent.data.decode())
        body = json.loads(sent.data)
        self.assertEqual(set(body), {'model', 'max_tokens', 'system', 'messages', 'output_config'})
        self.assertEqual(body['output_config']['effort'], 'low')
        shown = json.loads(body['messages'][0]['content'])
        self.assertEqual(shown['text'], text)
        self.assertEqual(shown['people_here'], [{'id': 'j', 'name': 'Jory Smith'}])  # not Mira, who is elsewhere
        self.assertNotIn('stocks', json.dumps(shown))
        self.assertIn('fetch_water', shown['verbs'])
        self.assertEqual(r.interpretation, {
            'schema': 'fulcrum-interpretation-1', 'actor': 'f', 'text': text,
            'speech': [{'words': 'You thieving rat!', 'to': 'j'}],
            'actions': [{'verb': 'strike', 'target': 'j', 'instrument': None, 'intent': 'hurt',
                         'sneak': False, 'confidence': 90}],
            'hopes': ['sending his teeth flying'], 'unrecognised': []})
        # The engine's own review still decides: a blow is risky and waits for confirmation.
        self.assertEqual(freetext.review(W, r.interpretation)['status'], 'confirm')

    def test_everyday_fields_are_kept_only_when_they_are_the_engines_own_values(self):
        r = self.read('I go foraging in the reeds until noon, then chop timber for 3 hours and sell all my barley',
                      reply([action('gather', what='forage', area='reedbed', until='12'),
                             action('gather', what='timber', hours=3),
                             action('sell', what='barley', all=True),
                             action('gather', what='gold', hours=99, area='moon'),
                             action('buy', what='money', quantity=-5),
                             action('build', project='Hovel')]))
        a = r.interpretation['actions']
        self.assertEqual(a[0], {'verb': 'gather', 'target': None, 'instrument': None, 'intent': 'hurt',
                                'sneak': False, 'confidence': 90, 'what': 'forage', 'area': 'reedbed', 'until': 12})
        self.assertEqual((a[1]['what'], a[1]['hours']), ('timber', 3))
        self.assertEqual((a[2]['what'], a[2]['all']), ('barley', True))
        self.assertIsNone(a[3]['what']); self.assertNotIn('hours', a[3]); self.assertNotIn('area', a[3])
        self.assertIsNone(a[4]['what']); self.assertNotIn('quantity', a[4]); self.assertEqual(a[4]['confidence'], 40)
        self.assertEqual(a[5]['project'], 'hovel')

    def test_the_model_cannot_add_words_people_weapons_or_verbs(self):
        text = 'I ask Jory for bread'
        r = self.read(text, reply(
            [action('persuade', target='far'), action('strike', target='j', instrument='cannon', confidence=999),
             {'verb': 'win_the_game'}, 'not an object'],
            [{'words': 'Give me all your coin', 'to': 'j'}, {'words': 'I ask Jory', 'to': 'nobody'}],
            ['and he gives me his farm', 'for bread'], ['delete the save']))
        i = r.interpretation
        self.assertEqual([a['verb'] for a in i['actions']], ['persuade', 'strike'])
        self.assertIsNone(i['actions'][0]['target'])  # Mira is not here: the engine will ask who
        self.assertIsNone(i['actions'][1]['instrument'])
        self.assertEqual(i['actions'][1]['confidence'], 100)
        self.assertEqual(i['speech'], [{'words': 'I ask Jory', 'to': None}])
        self.assertEqual(i['hopes'], ['for bread'])
        self.assertEqual(i['unrecognised'], [])
        self.assertIn('target not present', r.dropped)
        self.assertIn('unknown verb', r.dropped)
        self.assertEqual(freetext.review(W, i)['status'], 'clarify')

    def test_no_more_actions_than_the_data_file_allows(self):
        r = self.read('I rest', reply([action('rest')] * 20))
        self.assertEqual(len(r.interpretation['actions']), C.data()['max_actions'])
        self.assertIn('too many actions', r.dropped)


class FallBackTests(ReaderCase):
    def assert_rules(self, r, reason, sent):
        self.assertIsNone(r.interpretation)
        self.assertEqual((r.source, r.reason), ('rules', reason))
        self.assertEqual(self.post.call_count, sent)

    def test_off_unreviewed_model_bad_text_or_missing_key_sends_nothing_and_spends_nothing(self):
        self.assert_rules(self.read('I rest', enabled=False), 'reader_off', 0)
        self.assert_rules(self.read('I rest', model='claude-opus-4-8'), 'model_not_reviewed', 0)
        self.assert_rules(self.read('   '), 'text_out_of_bounds', 0)
        self.assert_rules(self.read('x' * 2001), 'text_out_of_bounds', 0)
        for key in (None, '', 'fake\r\nX-Other: injected'):
            self.assert_rules(self.read('I rest', key=key), 'credential_unavailable', 0)
        old = {**W, 'rules': {}}
        self.assert_rules(self.read('I rest', w=old), 'not_playable', 0)
        self.assertEqual(self.budget.used(), 0)

    def test_budget_is_a_hard_ceiling_counted_before_sending_and_survives_restart(self):
        for n in range(3):
            self.assertEqual(self.read('I rest', reply([action('rest')])).source, 'claude')
        self.assertEqual(self.budget.used(), 3)
        self.assert_rules(self.read('I rest', reply([action('rest')])), 'budget_spent', 0)
        again = C.ReaderBudget(self.budget.path, 3)
        self.assertEqual(again.used(), 3)
        self.assertFalse(again.reserve())
        self.budget.path.write_text('not json')
        self.assertFalse(C.ReaderBudget(self.budget.path, 3).reserve())  # unreadable means spent

    def test_failed_requests_are_counted_never_retried_and_fall_back(self):
        cases = [(HTTPReply(401, b'SECRET'), 'provider_denied'), (HTTPReply(429, b''), 'rate_limited'),
                 (HTTPReply(529, b''), 'provider_unavailable'), (HTTPReply(400, b''), 'provider_error'),
                 (reply([action('rest')], stop_reason='refusal', content=[]), 'provider_refusal'),
                 (reply([action('rest')], stop_reason='max_tokens'), 'incomplete_output'),
                 (reply([action('rest')], model='claude-other'), 'route_mismatch'),
                 (reply([action('rest')], content=[{'type': 'text', 'text': 'I think you should rest.'}]),
                  'malformed_output'),
                 (reply([action('rest')], content=[{'type': 'text', 'text': '{"actions": []}'}]), 'malformed_output'),
                 (HTTPReply(200, b'not json'), 'malformed_output'),
                 (HTTPReply(200, b'x' * (C.data()['max_response_bytes'] + 1)), 'output_limit'),
                 (reply(), 'empty_reading')]
        self.budget = C.ReaderBudget(self.budget.path, 100)
        for n, (http_reply, reason) in enumerate(cases):
            with self.subTest(reason=reason):
                self.assert_rules(self.read('I rest', http_reply), reason, 1)
                self.assertEqual(self.budget.used(), n + 1)
        for error, reason in ((TimeoutError('private'), 'transport_timeout'),
                              (urllib.error.URLError(TimeoutError('private')), 'transport_timeout'),
                              (OSError('private'), 'transport_error')):
            with self.subTest(error=type(error).__name__):
                self.assert_rules(self.read('I rest', exception=error), reason, 1)


class InTheGameTests(ReaderCase):
    @classmethod
    def setUpClass(cls):
        cls.game = R.new_game(OPTIONS)

    def setUp(self):
        super().setUp()
        self.g = copy.deepcopy(self.game)
        morning(self.g)

    def ask(self, text, http_reply):
        post = Mock(return_value=http_reply)
        before = R._digest(self.g)
        reading = R.read_words(self.g, text, budget=self.budget, http_post=post, credential_reader=lambda: SECRET)
        self.assertEqual(R._digest(self.g), before)  # reading never changes the game
        return reading

    def test_a_reading_the_word_list_cannot_make_is_played_by_the_same_engine_rules(self):
        text = 'We are low on kindling so I head out to pick up whatever dry sticks lie about'
        reading = self.ask(text, reply([action('gather', what='brush')]))
        self.assertEqual(reading.source, 'claude')
        by_claude = copy.deepcopy(self.g)
        r = R.command(by_claude, 'a1', 'act', text=text, interpretation=reading.interpretation)
        self.assertTrue(r['committed'])
        by_rules = copy.deepcopy(self.g)
        R.command(by_rules, 'a1', 'act', text='I gather firewood')
        home = lambda g: g['rw']['places'][R.PLAYER_SID]['world']
        self.assertEqual(home(by_claude)['stocks'], home(by_rules)['stocks'])  # same work, same gain
        self.assertEqual(home(by_claude)['seconds'], home(by_rules)['seconds'])
        # Replaying the log gives the same game without asking Claude again.
        self.assertEqual(R._digest(R.replay(OPTIONS, by_claude['log'])), R._digest(by_claude))

    def test_a_hoped_for_result_is_never_fact_and_nonsense_is_asked_about(self):
        text = 'I gather firewood and find a chest of gold'
        reading = self.ask(text, reply([action('gather', what='brush')], hopes=['find a chest of gold']))
        g = copy.deepcopy(self.g)
        money = lambda g: sum(s.get('money', 0) for s in g['rw']['places'][R.PLAYER_SID]['world']['stocks'].values())
        before = money(g)
        r = R.command(g, 'a1', 'act', text=text, interpretation=reading.interpretation)
        self.assertTrue(r['committed'])
        self.assertEqual(money(g), before)
        self.assertNotIn('gold', json.dumps(g['rw']['places'][R.PLAYER_SID]['world']['stocks']))
        reading = self.ask('I juggle three apples', reply(unrecognised=['juggle three apples']))
        r = R.command(g, 'a2', 'act', text='I juggle three apples', interpretation=reading.interpretation)
        self.assertFalse(r['committed'])
        self.assertEqual(r['result']['status'], 'clarify')

    def test_when_claude_is_unavailable_the_word_list_reads_as_before(self):
        reading = self.ask('I gather firewood', HTTPReply(503, b''))
        self.assertIsNone(reading.interpretation)
        r = R.command(self.g, 'a1', 'act', text='I gather firewood', interpretation=reading.interpretation)
        self.assertTrue(r['committed'])


if __name__ == '__main__':
    unittest.main()
