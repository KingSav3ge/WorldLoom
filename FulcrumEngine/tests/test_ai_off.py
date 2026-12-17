"""A game stays fully playable with the AI off (batch 5 task S, 17 December 2026).

Every test here runs with no AI key in the environment and with the network shut: any attempt to open a
connection fails the test. Under that:

- the first Rise: every listed action is pressed and accepted at least once, and the founder speaks to
  Elin and to Oren;
- the living Rise: every command is played, and one typed line for every verb the engine knows is read by
  the engine's own reader and played or answered plainly;
- however the AI reader is off (switched off, no key, limit spent, service out of reach), the game it
  leaves is the same game, to the last digit, as one that never had a reader.

What this does not show: how well the engine's own reader understands free wording compared with the AI
reader. Under rise-world-2, seven verbs (NOT_READ below) have no words in the rule-based reader; a line
using one gets a plain question, never a silent nothing. Under the opt-in rise-world-3 (freetext-3,
17 December 2026) the reader knows them and answers as the engine does when the AI reader names them.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import os
import socket
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import claude_proposals
import claude_reader
import communication_contract as communication
import everyday
import freetext
import openai_proposals
import reader_status
import rise_world as R
from core_world import CoreWorld
from irgs_reference import InvalidEvent
from runtime_contracts import WorldScope
from settlement_runtime import ACTIONS, execute
from settlement_setup import initialize, preview
from test_everyday import OPTIONS, morning

KEYS = ('ANTHROPIC_API_KEY', 'OPENAI_API_KEY')


class NoAI(unittest.TestCase):
    """No key, no network. A call that reaches for either fails the test that made it."""
    calls = []

    @classmethod
    def setUpClass(cls):
        def shut(*args, **kwargs):
            NoAI.calls.append(args[:1])
            raise OSError('the network is shut for this test')
        cls._patches = [mock.patch.dict(os.environ)] + [mock.patch.object(owner, name, shut) for owner, name in (
            (socket.socket, 'connect'), (socket.socket, 'connect_ex'), (socket, 'create_connection'),
            (socket, 'getaddrinfo'), (urllib.request, 'urlopen'), (urllib.request.OpenerDirector, 'open'),
            (claude_proposals, '_http_post'), (openai_proposals, '_http_post'))]
        for p in cls._patches:
            p.start()
            cls.addClassCleanup(p.stop)
        for key in KEYS:
            os.environ.pop(key, None)

    def setUp(self):
        NoAI.calls.clear()
        self.addCleanup(lambda: self.assertEqual(NoAI.calls, [], 'the game reached for the network'))


# ---------------------------------------------------------------- the first Rise

BASE = dict(template_id='R00', founder_name='Ari', household_name='Ari household', settlement_name='Willow Camp',
            region_name='Greywater Reach', date_label='Spring, Year 1', supplies='basic')
# The first Rise as the apps start it today (the adopted needs rules, clock, replies and plain wording).
NEW_RULES = dict(company='sibling', permission='seek', needs_profile='rise-needs-4', clock_profile='clock-1',
                 reply_profile='rise-replies-2', wording_profile='rise-words-1')
NEW_ROUTE = ['inspect', 'request_grant', 'accept_grant', 'walk_clearing', 'found', 'delegate', 'pause', 'resume',
             'forage', 'rest', 'pack_food', 'walk_commons', 'decline_deal', 'accept_deal', 'oren_work',
             'request_relief', 'walk_clearing', 'feed_household', 'path_upkeep', 'ford_timber']
# The first Rise on its oldest rules, where Oren can be asked to move.
OLD_RULES = dict(company='solo', permission='held')
OLD_ROUTE = ['walk_clearing', 'found', 'build', 'walk_commons', 'wait_hour', 'invite', 'arrange_departure']


class FirstRise:
    def __init__(self, **choices):
        choices = {**BASE, **choices}
        self.world = initialize(choices, preview(choices)['review_digest'], 'ai-off')
        self.count = 0

    def press(self, action):
        self.count += 1
        try:
            execute(self.world, f'ai-off-{self.count}', 'founder', action, 'ai-off-test')
        except InvalidEvent as refusal:
            return False, str(refusal)
        return True, ''

    def would_accept(self, action):
        try:
            execute(CoreWorld(state=self.world.s), 'ai-off-probe', 'founder', action, 'ai-off-probe')
        except InvalidEvent:
            return False
        return True

    def play(self, route, most_waits=80):
        """Press each action in turn, letting hours pass until the game will take it. Returns those accepted."""
        accepted = set()
        for action in route:
            waits = 0
            while not self.would_accept(action):
                ok, why = self.press('wait_hour')
                assert ok, f'waiting was refused before {action}: {why}'
                accepted.add('wait_hour')
                waits += 1
                assert waits <= most_waits, f'{action} was never accepted'
            ok, why = self.press(action)
            assert ok, f'{action}: {why}'
            accepted.add(action)
        return accepted

    def say(self, words, to):
        self.count += 1
        w = self.world
        view = communication.actor_view(w, 'founder', branch_id='branch-1', restore_id='restore-1')
        channel = next(c['channel_id'] for c in view['channels']
                       if any(p['actor_id'] == to and 'speak' in p['supported_commands'] for p in c['participants']))
        request = communication.prepare(w, request_id=f'ai-off-{self.count}', actor='founder', recipient=to,
            channel_id=channel, command='speak', details={}, intention=words,
            source_ref='explicit-player-speech', branch_id='branch-1', restore_id='restore-1')
        scope = WorldScope(w.s['campaign_id'], 'branch-1', 'restore-1', w.checksum())
        return communication.execute(w, request, current_scope=scope, persist=lambda *_: None,
                                     explicitly_accepted=True)


class FirstRiseWithTheAIOff(NoAI):
    def test_every_listed_action_is_accepted_at_least_once(self):
        accepted = FirstRise(**NEW_RULES).play(NEW_ROUTE) | FirstRise(**OLD_RULES).play(OLD_ROUTE)
        self.assertEqual({key for key, _, _ in ACTIONS} - accepted, set())

    def test_the_founder_can_speak_to_elin_and_to_oren(self):
        game = FirstRise(**NEW_RULES)
        for to in ('elin', 'oren'):
            result = game.say('Good morning. How do things stand with you?', to)
            self.assertTrue(result['presentation']['text'])


# ---------------------------------------------------------------- the living Rise

def lines(name):
    """One typed line for every verb the engine knows (the free-text verbs and the everyday verbs)."""
    return {'speak': f'"Good morning," I say to {name}', 'look': 'I look around', 'strike': f'I punch {name}',
            'shove': f'I shove {name}', 'grapple': f'I wrestle {name} to the ground',
            'threaten': f'I threaten {name}', 'persuade': f'I persuade {name} to help me',
            'deceive': f'I lie to {name} about the grain', 'flee': 'I run away', 'move': 'I walk to the door',
            'take': 'I take the knife', 'give': f'I give {name} some bread', 'trade': f'I trade with {name}',
            'eat': 'I eat', 'make': 'I make a basket', 'gather': 'I gather firewood for 1 hour',
            'build': 'I work on the hovel for 1 hour', 'work': 'I work', 'rest': 'I rest for 1 hour',
            'promise': f'I promise {name} a day of work', 'fetch_water': 'I fetch water',
            'sow': 'I sow the field for 1 hour', 'tend': 'I tend the crops for 1 hour',
            'harvest': 'I harvest for 1 hour', 'farm': 'I work the fields for 1 hour', 'cook': 'I cook a meal',
            'buy': 'I buy 1 kg of salt', 'sell': 'I sell 1 kg of grain'}


# Verbs the rule-based reader has no words for today. The engine records these attempts without inventing
# an effect even when the AI reader names them, so nothing in the world is lost; the player gets a question.
NOT_READ = {'move', 'take', 'give', 'trade', 'make', 'work', 'promise'}


class LivingRiseWithTheAIOff(NoAI):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.game = R.new_game(OPTIONS)
        morning(cls.game)
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)

    def g(self):
        return copy.deepcopy(self.game)

    def act(self, g, text, key='a'):
        r = R.command(g, key, 'act', text=text)
        if r.get('result', {}).get('status') == 'confirm':
            r = R.command(g, key + '-yes', 'act', text=text, confirmed=True)
        return r

    def test_a_line_for_every_verb_is_played_or_answered_plainly(self):
        w, pid = R._world_at(self.game), R._pid_at(self.game)
        name = w['people'][freetext.present(w, pid)[0]]['name'].split()[0]
        known = (set(freetext.data()['verbs']) - {'note'}) | set(everyday.verbs())
        typed = lines(name)
        self.assertEqual(set(typed), known, 'a line for every verb the engine knows, and no other')
        asked = set()
        for verb, text in typed.items():
            with self.subTest(verb=verb):
                r = self.act(self.g(), text)
                self.assertIn('result', r, f'the engine failed on: {text}: {r.get("reason")}')
                result = r['result']
                if r['committed']:
                    if verb == 'speak':
                        self.assertEqual([s['words'] for s in result['said']], ['Good morning,'])
                    else:
                        self.assertEqual([a['verb'] for a in result['attempts']], [verb])
                        self.assertTrue(all(a['status'] for a in result['attempts']))
                elif result['status'] == 'clarify':
                    self.assertTrue(result['question'])
                    asked.add(verb)
                else:
                    self.assertEqual(result['status'], 'rejected')
                    self.assertTrue(result['reason'])
        self.assertEqual(asked - {'sell'}, NOT_READ)  # 'sell' asks which goods only when none is named clearly

    def test_under_the_newer_rules_the_seven_verbs_are_read_too(self):
        g = R.new_game({**OPTIONS, 'profile': 'rise-world-3'})
        morning(g)
        w, pid = R._world_at(g), R._pid_at(g)
        typed = lines(w['people'][freetext.present(w, pid)[0]]['name'].split()[0])
        for verb in sorted(NOT_READ):
            with self.subTest(verb=verb):
                r = R.command(g, verb, 'act', text=typed[verb])
                self.assertEqual((r['committed'], r['result']['status']), (False, 'rejected'))
                self.assertEqual([a['verb'] for a in r['result']['actions']], [verb])
                self.assertTrue(r['result']['reason'])
                self.assertNotIn('did not understand', r['result']['reason'])
        r = R.command(g, 'said-and-did', 'act', text='"Back soon," I fetch water')
        self.assertTrue(r['committed'], r.get('reason'))

    def test_every_command_is_played(self):
        g = self.g()
        for key, verb, args in (('w', 'wait', {'hours': 2}), ('r', 'routine', {'follow': False}),
                                ('g', 'go', {'to': R.REACH_SID}), ('h', 'ask_help', {}),
                                ('a', 'act', {'text': '"Good day, Steward Elin."'}),
                                ('b', 'go', {'to': R.PLAYER_SID})):
            r = R.command(g, key, verb, **args)
            self.assertTrue(r['committed'], f'{verb}: {r.get("reason")}')
        self.assertEqual({e['verb'] for e in g['log']}, R.VERBS)
        self.assertEqual(R.replay(OPTIONS, g['log'])['log'][-1]['digest'], g['log'][-1]['digest'])

    def test_however_the_reader_is_off_the_game_is_the_same_game(self):
        text = 'I gather firewood for 1 hour'
        plain = self.g()
        want = R.command(plain, 'a', 'act', text=text)
        self.assertTrue(want['committed'])
        folder = Path(self.temp.name)
        spent = claude_reader.ReaderBudget(folder / 'spent.json', 0)
        room = claude_reader.ReaderBudget(folder / 'room.json', 5)
        ways = {'reader_off': dict(budget=room, enabled=False, credential_reader=lambda: 'synthetic-key'),
                'credential_unavailable': dict(budget=room),
                'budget_spent': dict(budget=spent, credential_reader=lambda: 'synthetic-key'),
                'transport_error': dict(budget=room, credential_reader=lambda: 'synthetic-key',
                                        http_post=mock.Mock(side_effect=OSError('out of reach')))}
        for reason, how in ways.items():
            with self.subTest(reason=reason):
                g = self.g()
                reading = R.read_words(g, text, **how)
                self.assertEqual((reading.interpretation, reading.source, reading.reason), (None, 'rules', reason))
                got = R.command(g, 'a', 'act', text=text, interpretation=reading.interpretation)
                self.assertEqual(got['digest'], want['digest'])
                self.assertEqual(got['result'], want['result'])
                shown = reader_status.status(last=reading, **{k: v for k, v in how.items() if k != 'http_post'})
                self.assertEqual((shown['last_line']['reader'], shown['playable']), ('rules', True))
        self.assertEqual(room.used(), 1, 'only the request that left for the service was counted')


if __name__ == '__main__':
    unittest.main()
