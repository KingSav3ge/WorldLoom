"""freetext-3 (17 December 2026): the rule-based reader also knows move, take, give, trade, make, work and
promise. Opt-in (rise-world-3). It adds words, not effects, and leaves every phrase already known as it was."""
import _engine_path  # noqa: F401
import copy
import unittest

import everyday
import freetext
import rise_world as R

W2 = {'people': {'f': {'name': 'Aldith', 'location': 'x', 'alive': True, 'household': 'h'},
                 'j': {'name': 'Hale Smith', 'location': 'x', 'alive': True, 'household': 'h2'}},
      'stocks': {'h': {'knife': 1}}, 'away': {},
      'rules': {'freetext': 'freetext-2', 'contests': 'contest-1-grounded'}}
W3 = copy.deepcopy(W2)
W3['rules']['freetext'] = 'freetext-3'
LINES = {'move': 'I walk to the door', 'take': 'I take the knife', 'give': 'I give Hale some bread',
         'trade': 'I trade with Hale', 'make': 'I make a basket', 'work': 'I work',
         'promise': 'I promise Hale a day of work'}


def verbs(w, text):
    return [a['verb'] for a in freetext.parse(w, 'f', text)['actions']]


class Freetext3Tests(unittest.TestCase):
    def test_the_profiles_and_what_each_keeps(self):
        self.assertTrue(freetext.enabled(W3) and everyday.enabled(W3))
        self.assertFalse(freetext.enabled({**W3, 'rules': {**W3['rules'], 'freetext': 'freetext-3_note'}}))
        self.assertEqual(R.DEFAULT_PROFILE, 'rise-world-2', 'the new reader is opt-in')
        self.assertEqual(R.spec('rise-world-2')['rules']['freetext'], 'freetext-2')
        three = R.spec('rise-world-3')
        self.assertEqual(three['rules'], {**R.spec('rise-world-2')['rules'], 'freetext': 'freetext-3'})
        # rise-world-3 also carries the other addition of 17 December 2026 (people remember the founder
        # between visits); everything else is rise-world-2.
        own = ('rules', 'rules_note', 'label', 'based_on', 'visits')
        self.assertEqual({k: v for k, v in three.items() if k not in own},
                         {k: v for k, v in R.spec('rise-world-2').items() if k not in own})
        self.assertTrue(three['visits']['regard_remembered'])
        self.assertNotIn('visits', R.spec('rise-world-2'))

    def test_the_seven_verbs_are_read_only_under_the_new_profile(self):
        self.assertEqual(set(LINES), set(freetext.data()['parser']['more_verbs']))
        for verb, text in LINES.items():
            with self.subTest(verb=verb):
                old = freetext.parse(W2, 'f', text)
                self.assertEqual((old['actions'], old['unrecognised']), ([], [text]))
                new = freetext.parse(W3, 'f', text)
                self.assertEqual(([a['verb'] for a in new['actions']], new['unrecognised']), ([verb], []))
        self.assertEqual(freetext.parse(W3, 'f', 'I give Hale some bread')['actions'][0]['target'], 'j')

    def test_someone_must_be_named_where_the_verb_needs_it(self):
        for text in ('I give some bread', 'I promise a day of work'):
            a = freetext.parse(W3, 'f', text)['actions'][0]
            self.assertEqual((a['target'], a['confidence']), (None, 40))

    def test_no_effect_is_invented(self):
        """The answer is the one the engine already gives when the AI reader names these verbs."""
        for verb, text in LINES.items():
            with self.subTest(verb=verb):
                w = copy.deepcopy(W3)
                rv = freetext.review(w, freetext.parse(w, 'f', text))
                self.assertEqual(rv['status'], 'rejected')
                self.assertEqual(rv['actions'][0]['status'], 'rejected')
                self.assertTrue(rv['actions'][0]['reason'])
                named = dict(freetext.parse(W2, 'f', 'I look around'), unrecognised=[],
                             actions=[{'verb': verb, 'target': 'j', 'confidence': 90}])
                self.assertEqual(freetext.review(copy.deepcopy(W2), named)['actions'][0]['reason'],
                                 rv['actions'][0]['reason'])
                self.assertEqual(w, W3)

    def test_every_phrase_already_known_reads_as_before(self):
        known = [p for words in everyday.data()['parser']['phrases'].values() for p in words]
        known += [p for words in freetext.data()['parser']['verbs'].values() for p in words]
        for phrase in known:
            for text in (f'I {phrase}', f'I {phrase} Hale', f'I {phrase} for 2 hours',
                         f'I {phrase} the grain, then I {phrase} him', f'"Hold still," I {phrase} her'):
                self.assertEqual(freetext.parse(W2, 'f', text), freetext.parse(W3, 'f', text), text)

    def test_speech_before_an_everyday_action_is_read(self):
        """Found on 17 December 2026: this line stopped the rule-based reader under freetext-2 as well."""
        for w in (W2, W3):
            r = freetext.parse(w, 'f', '"Back soon," I fetch water')
            self.assertEqual(([a['verb'] for a in r['actions']], [s['words'] for s in r['speech']]),
                             (['fetch_water'], ['Back soon,']))

    def test_everyday_phrases_still_win_over_the_new_words(self):
        for text, verb in (('I work on the hovel for 1 hour', 'build'), ('I work the fields', 'farm'),
                           ('I go to the well', 'fetch_water'), ('I make a meal', 'cook'),
                           ('I take a rest', 'rest')):
            with self.subTest(text=text):
                self.assertEqual(verbs(W3, text), verbs(W2, text))
                self.assertEqual(verbs(W3, text), [verb])


if __name__ == '__main__':
    unittest.main()
