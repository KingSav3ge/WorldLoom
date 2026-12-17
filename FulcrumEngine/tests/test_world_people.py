"""The People tab's data for Rise on the living duchy (fulcrum-people-1 from rise_world.people_sheet).

A view only: nothing here changes a rule. See docs/engine/RISE_WORLD_API.md ("People view on the living duchy").
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import os
import tempfile
import unittest
import people as P
import people_view
import rise_world as R

OPTIONS = {'founder_name': 'Aldith', 'company': 'sibling', 'city_people': 0, 'seed': 'world-people'}
NEW_FIELDS = ('seq', 'about', 'to', 'words')


def by_id(view):
    return {p['id']: p for p in view['people']}


class WorldPeopleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fresh = R.new_game(OPTIONS)
        game = cls.game = copy.deepcopy(cls.fresh)
        R.relink(game)
        R.command(game, 'w1', 'wait', hours=8)
        assert R.command(game, 'go1', 'go', to=R.REACH_SID)['committed']
        cls.at_reach = {}
        for key, text in (('say', 'I say "Good day to you" to Oren'), ('persuade', 'I persuade Oren to help me'),
                          ('shove', 'I shove Tam')):
            receipt = R.command(game, key, 'act', text=text, confirmed=True)
            assert receipt['committed'], receipt
            cls.at_reach[key] = receipt['result']
        cls.visiting = R.people_sheet(game)
        cls.visitor = game['player']['visitor_pid']
        assert R.command(game, 'go2', 'go', to=R.PLAYER_SID)['committed']

    def test_a_new_game_knows_the_household_and_the_steward_it_was_told_of(self):
        game = copy.deepcopy(self.fresh)
        before = json.dumps(game, sort_keys=True)
        view = R.people_sheet(game)
        self.assertEqual(json.dumps(game, sort_keys=True), before, 'the view changes nothing')
        self.assertEqual((view['schema'], view['campaign'], view['actor']), ('fulcrum-people-1', 'rise-world', 'founder'))
        self.assertEqual([p['id'] for p in view['people']], ['company1@home', 'elin@reach'])
        self.assertEqual(view['clock'], R.clock_now(game))
        mate, elin = view['people']
        self.assertEqual((mate['role'], mate['in_household'], mate['here'], mate['first_met_how'], mate['first_met_at_start'],
                          mate['first_met_how_text']), ('household', True, True, 'household', True, 'Your household'))
        self.assertEqual((elin['local_id'], elin['settlement'], elin['settlement_name']), ('elin', 'reach', 'Greywater Reach'))
        self.assertEqual((elin['role'], elin['here'], elin['first_met_how'], elin['first_met_seconds']), (None, False, 'reported', 0))
        self.assertEqual([(k['source'], k['kind'], k['from']) for k in elin['known']], [('reported', 'record', None)])
        self.assertIn('Steward Elin keeps it', elin['known'][0]['text'])
        self.assertTrue(view['sections']['known']['available'])
        self.assertIsNone(view['sections']['known']['note'])
        self.assertFalse(view['sections']['obligations']['available'])
        self.assertTrue(view['sections']['obligations']['note'])
        self.assertTrue(view['sections']['relationship']['available'])

    def test_only_people_the_founder_has_a_record_of_are_listed(self):
        reach = self.game['rw']['places'][R.REACH_SID]['world']
        self.assertGreater(len(reach['people']), 20)
        listed = {p['id'] for p in self.visiting['people']}
        self.assertIn('oren@reach', listed)
        self.assertIn('tam@reach', listed)
        self.assertNotIn('mira@reach', listed, 'Mira was in sight but the founder had no dealings with her')
        self.assertNotIn('mira', json.dumps(self.visiting).lower())
        self.assertFalse(any('visitor' in p['id'] or p['id'] == 'founder@home' for p in self.visiting['people']))
        self.assertLess(len(listed), 12)

    def test_words_said_and_attempts_made_are_kept_apart(self):
        oren = by_id(self.visiting)['oren@reach']
        self.assertEqual([(s['text'], s['at_clock']['text']) for s in oren['said_to']],
                         [('Good day to you', oren['first_met_clock']['text'])])
        self.assertEqual((oren['first_met_how'], oren['first_met_how_text']), ('spoke_to', 'You spoke to them'))
        self.assertEqual([(k['text'], k['source'], k['kind'], k['from'], k['from_name']) for k in oren['known']],
                         [(f'You tried to persuade Oren: {self.at_reach["persuade"]["attempts"][0]["status"]}.',
                           'seen', 'deed', 'oren@reach', 'Oren')])
        tam = by_id(self.visiting)['tam@reach']
        self.assertEqual(tam['first_met_how'], 'seen')
        self.assertTrue(tam['known'][0]['text'].startswith('You tried to shove Tam'))
        self.assertEqual(tam['known'][0]['at_clock'], tam['first_met_clock'], 'timed by the clock of the founder\'s home')
        # Someone who took a hand in the attempt is named by it too.
        hands = {f['who'] for f in self.at_reach['shove']['attempts'][0]['facts'] if f.get('who') not in (None, 'tam', self.visitor)}
        for who in hands:
            self.assertIn(tam['known'][0]['text'], [k['text'] for k in by_id(self.visiting)[who + '@reach']['known']])

    def test_work_is_shown_only_while_the_person_is_in_sight(self):
        there, home = by_id(self.visiting), by_id(R.people_sheet(self.game))
        self.assertEqual((there['oren@reach']['here'], there['oren@reach']['role']), (True, 'woodcutter'))
        self.assertEqual((home['oren@reach']['here'], home['oren@reach']['role']), (False, None))
        self.assertEqual((there['company1@home']['here'], there['company1@home']['role']), (False, 'household'))

    def test_standing_is_the_living_worlds_own_number(self):
        reach = self.game['rw']['places'][R.REACH_SID]['world']
        for view in (self.visiting, R.people_sheet(self.game)):  # while there, and after walking home
            for pid in ('oren', 'tam', 'elin'):
                rel = by_id(view)[pid + '@reach']['relationship']
                self.assertEqual(rel['standing'], reach['affinity'][pid].get(self.visitor, 0))
                self.assertEqual((rel['profile'], rel['min'], rel['max'], rel['events']), ('rise-standing-1', -100, 100, []))
        tam = by_id(self.visiting)['tam@reach']['relationship']
        self.assertLess(tam['standing'], 0, 'being shoved lowers how Tam regards the founder')
        import standing
        self.assertEqual(tam['label'], standing.label(tam['standing']))
        reach['affinity']['tam'][self.visitor] = 60
        try:
            self.assertEqual(by_id(R.people_sheet(self.game))['tam@reach']['relationship']['label'], 'close')
        finally:
            reach['affinity']['tam'][self.visitor] = tam['standing']
        self.assertEqual(by_id(self.visiting)['company1@home']['relationship']['standing'], 0)

    def test_notices_the_founder_receives_name_people(self):
        game = copy.deepcopy(self.game)
        R.relink(game)
        home = game['rw']['places'][R.PLAYER_SID]['world']
        P._notice(home, 'company1', 'weak', 'Rowan is weak from hunger and cannot do heavy work.')
        P._notice(home, 'founder', 'weak', 'Aldith is weak from hunger and cannot do heavy work.')
        R._absorb_notices(game)
        view = R.people_sheet(game)
        mate = by_id(view)['company1@home']
        self.assertEqual([(k['text'], k['source'], k['kind']) for k in mate['known']],
                         [('Rowan is weak from hunger and cannot do heavy work.', 'reported', 'record')])
        self.assertEqual(mate['first_met_how'], 'household')
        self.assertNotIn('Aldith is weak', json.dumps(view['people']), 'a notice about the founder names nobody else')

    def test_a_save_and_a_replay_give_the_same_people(self):
        want = R.people_sheet(self.game, limit=0)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'game.json.gz')
            R.save(self.game, path)
            self.assertEqual(R.people_sheet(R.load(path), limit=0), want)
        self.assertEqual(R.people_sheet(R.replay(OPTIONS, self.game['log']), limit=0), want)

    def test_a_game_saved_before_the_records_named_people_still_gives_the_view(self):
        game = copy.deepcopy(self.game)
        R.relink(game)
        for fact in game['knowledge']['founder']:
            for key in NEW_FIELDS:
                fact.pop(key, None)
            if fact['kind'] not in R.PUBLIC:
                fact.pop('at_seconds', None)
        view = R.people_sheet(game)
        self.assertEqual([p['id'] for p in view['people']], ['company1@home'])
        self.assertTrue(view['sections']['known']['available'])
        self.assertIn('begun before', view['sections']['known']['note'])
        # What the founder learns from then on is recorded and listed.
        P._notice(game['rw']['places'][R.PLAYER_SID]['world'], 'company1', 'recovered', 'Rowan has recovered.')
        R._absorb_notices(game)
        fact = game['knowledge']['founder'][-1]
        self.assertEqual(fact['seq'], len(game['knowledge']['founder']) - 1)
        again = R.people_sheet(game)
        self.assertEqual([k['text'] for k in by_id(again)['company1@home']['known']], ['Rowan has recovered.'])
        self.assertIsNone(again['sections']['known']['note'])

    def test_the_newest_entries_are_kept_when_limited(self):
        game = copy.deepcopy(self.game)
        R.relink(game)
        home = game['rw']['places'][R.PLAYER_SID]['world']
        for n in range(5):
            P._notice(home, 'company1', 'weak', f'Rowan note {n}.')
        R._absorb_notices(game)
        mate = by_id(R.people_sheet(game, limit=2))['company1@home']
        self.assertEqual((mate['known_total'], [k['text'] for k in mate['known']]), (5, ['Rowan note 3.', 'Rowan note 4.']))
        self.assertEqual(len(by_id(people_view.world_people(game, limit=None))['company1@home']['known']), 5)


class RememberedBetweenVisitsTests(unittest.TestCase):
    """rise-world-3 (the user, 17 December 2026): a settlement's people remember the founder between visits."""

    def visit_twice(self, profile):
        game = R.new_game({**OPTIONS, **({'profile': profile} if profile else {})})
        R.command(game, 'w1', 'wait', hours=8)
        assert R.command(game, 'go1', 'go', to=R.REACH_SID)['committed']
        assert R.command(game, 'shove', 'act', text='I shove Tam', confirmed=True)['committed']
        first = game['player']['visitor_pid']
        reach = game['rw']['places'][R.REACH_SID]['world']
        held = {q: v[first] for q, v in reach['affinity'].items() if first in v}
        assert R.command(game, 'go2', 'go', to=R.PLAYER_SID)['committed']
        assert R.command(game, 'go3', 'go', to=R.REACH_SID)['committed']
        return game, first, held

    def test_the_default_rules_keep_their_meaning(self):
        self.assertEqual(R.DEFAULT_PROFILE, 'rise-world-2')
        self.assertNotIn('visits', R.spec('rise-world-2'))
        game, first, held = self.visit_twice(None)
        second = game['player']['visitor_pid']
        reach = game['rw']['places'][R.REACH_SID]['world']
        self.assertLess(held['tam'], 0)
        self.assertNotEqual(second, first)
        self.assertEqual(reach['affinity']['tam'].get(second, 0), 0, 'as before: each visit starts again')
        self.assertEqual(by_id(R.people_sheet(game))['tam@reach']['relationship']['standing'], 0)

    def test_people_remember_the_founder_on_the_next_visit(self):
        self.assertEqual(R.NEW_GAME_PROFILE, 'rise-world-3')
        game, first, held = self.visit_twice('rise-world-3')
        second = game['player']['visitor_pid']
        reach = game['rw']['places'][R.REACH_SID]['world']
        self.assertNotEqual(second, first)
        self.assertLess(held['tam'], 0)
        for who, value in held.items():
            if reach['people'][who]['alive']:
                self.assertEqual(reach['affinity'][who][second], value, who)
        self.assertEqual(reach['affinity'][second], {q: v for q, v in reach['affinity'][first].items() if reach['people'][q]['alive']})
        tam = by_id(R.people_sheet(game))['tam@reach']['relationship']
        self.assertEqual((tam['standing'], tam['label']), (held['tam'], 'cold'))
        P.validate(reach)
        again = R.replay(game['options'], game['log'])
        self.assertEqual(again['rw']['places'][R.REACH_SID]['world']['affinity']['tam'][second], held['tam'])


if __name__ == '__main__':
    unittest.main()
