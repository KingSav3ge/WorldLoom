"""The People tab's data (fulcrum-people-1): who the founder knows, how, and what is owed between them.

A view only: nothing here changes a rule. See docs/engine/RISE_WORLD_API.md ("People view").
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import tempfile
import unittest
import communication_contract as communication
import household_view as H
import people_view as P
from campaign_library import initial_campaign
from historical_campaigns import historical_entry
from runtime_contracts import WorldScope
from scene_actions import execute_scene_action
from starting_selection import initialize_player, options_for_world
from test_needs_relief import _NeedsHelpers
from test_solo_provider import AtomicTestHost

PROFILE = 'rise-needs-3'


def reloaded(state):
    """A state as a host save gives it back: keys sorted as text."""
    return json.loads(json.dumps(state, sort_keys=True))


def by_id(view):
    return {p['id']: p for p in view['people']}


class RisePeopleTests(_NeedsHelpers, unittest.TestCase):
    def w3(self, **overrides):
        return self.world(needs_profile=PROFILE, **overrides)

    def until_offer(self, w):
        self.until_shortfall(w)
        for _ in range(60):
            if any(d['status'] == 'offered' for d in w.s['oren_deals'].values()): return
            self.act(w, 'wait_hour')
        self.fail('Oren made no offer')

    def test_a_new_game_knows_only_those_who_introduced_themselves(self):
        w = self.w3(company='two_households')
        self.assertIn('mira', w.s['actors'], 'the fixture has a person the founder has not met')
        before = w.save()
        view = P.people(w.s, 'founder')
        self.assertEqual(w.save(), before, 'the view changes nothing')
        self.assertEqual(view['schema'], 'fulcrum-people-1')
        self.assertEqual(view['campaign'], 'rise-settlement')
        self.assertEqual([p['id'] for p in view['people']], ['elin', 'oren'])
        self.assertNotIn('mira', json.dumps(view).lower())
        elin = by_id(view)['elin']
        self.assertEqual((elin['name'], elin['role'], elin['in_household'], elin['here']), ('Steward Elin', 'steward', False, True))
        self.assertEqual((elin['first_met_seconds'], elin['first_met_at_start'], elin['first_met_how']), (0, True, 'introduced'))
        self.assertEqual([(k['text'], k['source'], k['kind']) for k in elin['known']], [('I am Steward Elin.', 'told', 'words')])
        self.assertEqual([o['kind'] for o in elin['obligations']], ['grant'], 'this start already holds the grant')
        self.assertEqual(by_id(view)['oren']['obligations'], [])
        self.assertIsNone(by_id(view)['oren']['role'])

    def test_relationship_is_not_available_where_no_rule_applies(self):
        view = P.people(self.world().s, 'founder')  # the first Rise without its needs rules: nothing to judge by
        self.assertFalse(view['sections']['relationship']['available'])
        self.assertTrue(view['sections']['relationship']['note'])
        self.assertTrue(view['sections']['known']['available'] and view['sections']['obligations']['available'])
        self.assertTrue(all(p['relationship'] is None for p in view['people']))
        self.assertTrue(P.people(self.w3().s, 'founder')['sections']['relationship']['available'])  # see test_standing

    def test_deeds_are_kept_apart_from_words(self):
        w = self.w3(permission='seek')
        self.act(w, 'request_grant'); self.act(w, 'accept_grant')
        self.until_offer(w)
        self.act(w, 'inspect'); self.act(w, 'accept_deal'); self.act(w, 'request_relief')
        people = by_id(P.people(w.s, 'founder', limit=None))
        elin = {k['text']: k for k in people['elin']['known']}
        lends = next(k for t, k in elin.items() if t.startswith('Elin lends '))
        self.assertEqual((lends['source'], lends['kind']), ('seen', 'deed'))
        self.assertTrue(lends['text'].endswith('your household stores.'), 'the deed line holds the deed only')
        terms = next(k for t, k in elin.items() if t.startswith('You owe '))
        self.assertEqual((terms['source'], terms['kind']), ('told', 'words'))
        offer = next(k for t, k in elin.items() if t.startswith('Elin offers camp'))
        self.assertEqual((offer['source'], offer['kind'], offer['at_seconds']), ('told', 'words', 0))
        oren = people['oren']['known']
        gives = next(k for k in oren if k['text'].startswith('Oren gives you'))
        self.assertEqual((gives['source'], gives['kind']), ('seen', 'deed'))
        self.assertEqual(gives['at_seconds'], w.s['oren_deals'][people['oren']['obligations'][0]['id']]['accepted_at'])
        for person in people.values():
            for entry in person['known']:
                self.assertIn((entry['source'], entry['kind']), (('told', 'words'), ('seen', 'deed'), ('reported', 'record')))
        # The receipts' wording is unchanged: their lines still join to the text.
        for receipt in H.settlement_receipts(w.s, 'founder'):
            self.assertEqual(' '.join(l['text'] for l in receipt['lines']), receipt['text'])

    def test_a_restated_offer_is_one_entry_with_a_count(self):
        w = self.w3()
        self.until_offer(w)
        unheard = copy.deepcopy(w.s)  # the offer exists in Oren's mind before the founder hears it
        for deal in unheard['oren_deals'].values(): deal['told'] = False
        self.assertEqual(by_id(P.people(unheard, 'founder'))['oren']['obligations'], [], 'an offer not yet heard is not known')
        self.act(w, 'inspect'); self.act(w, 'inspect')
        oren = by_id(P.people(w.s, 'founder'))['oren']
        offers = [k for k in oren['known'] if k['text'].startswith('Oren offers you')]
        self.assertEqual(len(offers), 1)
        self.assertGreaterEqual(offers[0]['times'], 2)
        self.assertGreater(offers[0]['last_at_sequence'], offers[0]['at_sequence'])
        self.assertEqual([(o['kind'], o['status'], o['direction'], o['open']) for o in oren['obligations']],
                         [('labour', 'offered', 'they_offered', True)])

    def test_obligations_match_the_household_ledger_and_add_the_grant(self):
        w = self.w3(permission='seek')
        self.act(w, 'request_grant')
        grant = by_id(P.people(w.s, 'founder'))['elin']['obligations']
        self.assertEqual([(o['kind'], o['status'], o['open']) for o in grant], [('grant', 'offered', True)])
        self.act(w, 'accept_grant')
        self.until_offer(w)
        self.act(w, 'inspect'); self.act(w, 'accept_deal'); self.act(w, 'request_relief')
        people = by_id(P.people(w.s, 'founder'))
        debts = {d['id']: d for d in H.settlement_household(w.s, 'founder')['ledger']['debts']}
        self.assertEqual(len(debts), 2)
        seen = {}
        for person in people.values():
            for o in person['obligations']:
                self.assertEqual(o['to'], person['id'])
                if o['id'] in debts:
                    seen[o['id']] = {k: v for k, v in o.items() if k not in ('direction', 'direction_text', 'open')}
        self.assertEqual(seen, debts)
        elin = {o['kind']: o for o in people['elin']['obligations']}
        self.assertEqual(elin['grant']['status'], 'accepted')
        self.assertEqual(elin['grant']['rights'], ['camp', 'temporary_dwelling'])
        self.assertTrue(elin['footpath_upkeep']['open'])

    def test_household_members_are_known_from_the_start(self):
        w = self.w3(company='sibling')
        rowan = by_id(P.people(w.s, 'founder'))['rowan']
        self.assertEqual((rowan['role'], rowan['in_household'], rowan['first_met_how'], rowan['first_met_seconds']),
                         ('household', True, 'household', 0))

    def test_someone_out_of_sight_is_not_located(self):
        w = self.w3()
        self.act(w, 'walk_clearing')
        people = by_id(P.people(w.s, 'founder'))
        self.assertEqual((people['elin']['here'], people['oren']['here']), (False, False))
        self.assertNotIn('commons', json.dumps([people['elin']['here'], people['oren']['here']]))

    def test_the_view_is_the_same_after_a_save_and_respects_its_limit(self):
        w = self.w3(permission='seek')
        self.act(w, 'request_grant'); self.act(w, 'accept_grant')
        self.until_offer(w)
        self.act(w, 'inspect'); self.act(w, 'accept_deal'); self.act(w, 'request_relief')
        self.assertEqual(P.people(reloaded(w.s), 'founder'), P.people(w.s, 'founder'))
        short = by_id(P.people(w.s, 'founder', limit=1))['elin']
        full = by_id(P.people(w.s, 'founder', limit=None))['elin']
        self.assertEqual(short['known'], full['known'][-1:])
        self.assertEqual(short['known_total'], len(full['known']))
        self.assertGreater(short['known_total'], 1)

    def test_the_founders_own_words_are_kept_apart_from_what_they_know(self):
        w = self.w3()
        request = communication.prepare(w, request_id='speech', actor='founder', recipient='oren',
            channel_id='commons-local', command='speak', details={}, intention='I would like to ask about the clearing.',
            source_ref='explicit-player-speech', branch_id='branch-1', restore_id='restore-1')
        with tempfile.TemporaryDirectory() as directory:
            host = AtomicTestHost(directory, w)
            scope = WorldScope(w.s['campaign_id'], 'branch-1', 'restore-1', w.checksum())
            communication.execute(w, request, current_scope=scope, persist=host.persist, explicitly_accepted=True)
        oren = by_id(P.people(w.s, 'founder'))['oren']
        self.assertEqual([e['text'] for e in oren['said_to']], ['I would like to ask about the clearing.'])
        self.assertEqual(oren['said_to'][0]['at_seconds'], 0, 'spoken before any time had passed')
        self.assertEqual([k['text'] for k in oren['known']], ['I am Oren.'])
        self.assertEqual(by_id(P.people(w.s, 'founder'))['elin']['said_to'], [])

    def test_a_person_without_a_household_still_has_a_view(self):
        w = self.w3()
        view = P.people(w.s, 'elin')  # the steward keeps no household in this Rise
        self.assertEqual(view['people'], [], 'no one has yet spoken to her')
        self.assertTrue(view['sections']['known']['available'])

    def test_older_saves_give_the_view_with_what_they_have(self):
        w = self.w3(permission='seek')
        self.act(w, 'request_grant')
        old = copy.deepcopy(w.s)
        for receipt in old['settlement_receipts']['founder'].values():
            receipt.pop('lines', None)  # receipts from before speakers were labelled
        people = by_id(P.people(old, 'founder'))
        self.assertEqual([k['text'] for k in people['elin']['known']], ['I am Steward Elin.'])
        bare = {'actors': copy.deepcopy(w.s['actors']), 'clock': 5}  # no records at all
        view = P.people(bare, 'founder')
        self.assertEqual(view['people'], [])
        self.assertEqual([view['sections'][k]['available'] for k in P.SECTIONS], [False, False, False])
        self.assertTrue(all(view['sections'][k]['note'] for k in P.SECTIONS))
        # Without the needs profile there are no debts or deals, and the view still works.
        plain = self.world()
        self.assertEqual([p['id'] for p in P.people(plain.s, 'founder')['people']], ['elin', 'oren'])


class DatedStartPeopleTests(unittest.TestCase):
    def create(self, opening):
        preview = historical_entry('hyw-1415')
        world = initial_campaign('military', 'synthetic-pack', scenario_id='hundred-years-war',
                                 entry_id='hyw-1415', snapshot_sha256=preview['snapshot_sha256'])
        options = options_for_world(world)
        world = initialize_player(world, {'kind': 'new', 'name': 'Synthetic courier', 'species': 'human', 'opening_id': opening},
                                  selection_digest=options['selection_digest'], request_ref='explicit-synthetic-opening-review')
        return world, world.s['player_actor_ids'][0]

    def test_1415_lists_the_quay_worker_and_none_of_the_template(self):
        world, actor = self.create('quay-contact-decision-v1')
        before = world.save()
        view = P.people(world.s, actor)
        self.assertEqual(world.save(), before)
        self.assertEqual(view['campaign'], 'core')
        self.assertEqual([p['id'] for p in view['people']], ['FICTIONAL-QUAY-CONTACT'])
        self.assertNotIn('HYW-', json.dumps(view), 'kings in the template are not people the courier knows')
        contact = view['people'][0]
        self.assertEqual((contact['first_met_how'], contact['first_met_at_start'], contact['first_met_seconds']), ('introduced', True, 0))
        self.assertEqual([(k['text'], k['source'], k['kind']) for k in contact['known']],
                         [('I am a worker here on the quay.', 'told', 'words')])
        self.assertIsNone(contact['here'])
        self.assertIsNone(contact['relationship'])
        self.assertFalse(view['sections']['relationship']['available'])
        self.assertEqual(P.people(reloaded(world.s), actor), view)

    def test_1415_alone_on_the_quay_knows_no_one(self):
        world, actor = self.create('quay-delivery-v1')
        for key in ('look-quay', 'quay-passage', 'passage-desk', 'deliver-dispatch'):
            execute_scene_action(world, 'synthetic:' + key, actor, {'kind': 'scene_action', 'action_id': key}, 'explicit-synthetic-' + key)
        view = P.people(world.s, actor)
        self.assertEqual(view['people'], [])
        self.assertTrue(view['sections']['known']['available'])
        self.assertFalse(view['sections']['obligations']['available'])
        self.assertEqual(view['elapsed_seconds'], world.s['elapsed_time']['seconds'])


if __name__ == '__main__':
    unittest.main()
