"""The Places list's data (fulcrum-places-1) and readable scene titles.

A view only: nothing here changes a rule. See docs/engine/RISE_WORLD_API.md ("Places view").
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import unittest
import place_view as V
from campaign_library import initial_campaign
from historical_campaigns import historical_entry
from scene_actions import execute_scene_action
from starting_selection import initialize_player, options_for_world
from test_needs_relief import _NeedsHelpers


def titles(view):
    return [place['title'] for place in view['places']]


class RisePlaceTests(_NeedsHelpers, unittest.TestCase):
    def test_a_new_game_lists_only_the_commons_with_a_readable_name(self):
        w = self.world()
        view = V.places(w.s, 'founder')
        self.assertEqual((view['schema'], view['campaign'], view['available'], view['here']),
                         ('fulcrum-places-1', 'rise-settlement', True, 'commons'))
        # The clearing has been named to the founder, but they hold no record of the place itself.
        self.assertEqual(titles(view), ['The commons'])
        commons = view['places'][0]
        self.assertEqual([(r['key'], r['relation']) for r in commons['records']],
                         [('setup', 'about'), ('setup-inspection', 'about')])
        self.assertEqual(commons['description']['value'], w.s['settlement_receipts']['founder']['setup-inspection']['text'])

    def test_receipts_are_stamped_with_where_they_were_recorded_and_wording_is_unchanged(self):
        w = self.world()
        self.act(w, 'walk_clearing'); self.act(w, 'found')
        receipts = w.s['settlement_receipts']['founder']
        self.assertTrue(all(set(r) <= {'text', 'recorded_at', 'elapsed_seconds', 'lines', 'site', 'about_site', 'at_clock', 'why'}
                            for r in receipts.values()))
        founded = next(r for r in receipts.values() if r['text'].startswith('You establish'))
        self.assertEqual((founded['site'], founded.get('about_site')), ('clearing', None))
        arrival = next(r for r in receipts.values() if r['text'] == 'You arrive at the clearing.')
        self.assertEqual((arrival['site'], arrival['about_site']), ('clearing', True))
        view = V.places(w.s, 'founder')
        self.assertEqual([(p['title'], p['here']) for p in view['places']], [('The commons', False), ('The clearing', True)])
        self.assertEqual(sum(p['record_count'] for p in view['places']), len(receipts))
        self.assertNotIn('route', json.dumps(view))

    def test_the_scene_has_a_readable_title_and_one_description_shape(self):
        w = self.world()
        scene = V.scene(w.s, 'founder')
        self.assertEqual((scene['location'], scene['title']), ('commons', 'The commons'))
        self.assertEqual(scene['description'], {'value': w.s['settlement_receipts']['founder']['setup-inspection']['text'],
                                                'evidence_id': 'settlement-receipt:setup-inspection', 'at': 0})

    def test_the_view_reads_only_and_another_persons_receipts_are_not_shown(self):
        w = self.world()
        self.act(w, 'walk_clearing'); self.act(w, 'found')
        self.act(w, 'walk_commons'); self.act(w, 'invite')
        before = copy.deepcopy(w.s)
        founder, oren = V.places(w.s, 'founder'), V.places(w.s, 'oren')
        V.scene(w.s, 'founder')
        self.assertEqual(w.s, before)
        self.assertEqual(titles(oren), ['The commons'])
        self.assertNotIn('invites your household', json.dumps(founder))
        self.assertEqual(V.places(json.loads(json.dumps(w.s, sort_keys=True)), 'founder'), founder)

    def test_an_older_save_without_stamps_lists_no_places_and_still_names_the_scene(self):
        w = self.world()
        for receipt in w.s['settlement_receipts']['founder'].values():
            receipt.pop('site', None); receipt.pop('about_site', None)
        view = V.places(w.s, 'founder')
        self.assertEqual((view['available'], view['places'], view['here']), (True, [], None))
        scene = V.scene(w.s, 'founder')
        self.assertEqual(scene['title'], 'The commons')
        self.assertEqual(scene['description'], {'value': V.NO_SCENE, 'evidence_id': None, 'at': None})
        self.act(w, 'inspect')
        self.assertEqual(titles(V.places(w.s, 'founder')), ['The commons'])

    def test_names_come_from_the_data_file(self):
        named = V.data()['rise_settlement']['places']
        self.assertEqual(named['clearing']['title'], 'The clearing')
        w = self.world()
        self.assertIsNone(V.title(w.s, 'somewhere-unnamed'))
        self.assertIsNone(V.title(w.s, None))


class DatedStartPlaceTests(unittest.TestCase):
    def create(self, opening='quay-delivery-v1'):
        preview = historical_entry('hyw-1415')
        world = initial_campaign('military', 'synthetic-pack', scenario_id='hundred-years-war',
                                 entry_id='hyw-1415', snapshot_sha256=preview['snapshot_sha256'])
        options = options_for_world(world)
        character = {'kind': 'new', 'name': 'Synthetic courier', 'species': 'human'}
        if opening: character['opening_id'] = opening
        world = initialize_player(world, character, selection_digest=options['selection_digest'],
                                  request_ref='explicit-synthetic-opening-review')
        return world, world.s['player_actor_ids'][0]

    def do(self, world, actor, key):
        n = len(world.s.get('scene_action_results', {}))
        return execute_scene_action(world, f'synthetic:{n}', actor, {'kind': 'scene_action', 'action_id': key}, f'explicit-synthetic-{n}')

    def test_1415_lists_a_place_only_once_the_character_has_a_record_of_it(self):
        world, actor = self.create()
        view = V.places(world.s, actor)
        self.assertEqual((view['campaign'], view['here'], titles(view)), ('core', 'quay', ['Embarkation quay']))
        self.assertEqual([(r['key'], r['relation']) for r in view['places'][0]['records']],
                         [('setup:scene-location', 'about'), ('setup:scene-activity', 'about')])
        self.assertNotIn('Receiving desk', json.dumps(view))
        self.do(world, actor, 'look-quay'); self.do(world, actor, 'quay-shortcut'); self.do(world, actor, 'quay-passage')
        view = V.places(world.s, actor)
        self.assertEqual([(p['title'], p['here']) for p in view['places']], [('Embarkation quay', False), ('Covered passage', True)])
        passage = view['places'][1]
        self.assertEqual(passage['description']['value'], world.s['scene_rules']['places']['passage']['description'])
        self.assertEqual(passage['description']['key'], 'scene:synthetic:2:arrival')
        # The gate was blocked: the attempt is a quay record and opens no new place.
        self.assertIn(('scene_action', 'synthetic:1', 'at'), [(r['source'], r['key'], r['relation']) for r in view['places'][0]['records']])
        self.assertNotIn('Receiving desk', json.dumps(view))

    def test_1415_scene_keeps_its_authored_title_and_confirmed_description(self):
        world, actor = self.create()
        scene = V.scene(world.s, actor)
        self.assertEqual((scene['location'], scene['title']), ('quay', 'Embarkation quay'))
        self.assertEqual(scene['description']['evidence_id'], 'setup:scene-activity')
        self.assertEqual(set(scene['description']), {'value', 'evidence_id', 'at'})

    def test_an_unplaced_start_and_another_character_have_no_places(self):
        world, actor = self.create(opening=None)
        view = V.places(world.s, actor)
        self.assertEqual((view['available'], view['places']), (False, []))
        self.assertIsNotNone(view['note'])
        self.assertEqual(V.scene(world.s, actor), {'location': None, 'title': None,
                         'description': {'value': V.NO_SCENE, 'evidence_id': None, 'at': None}})
        placed, courier = self.create()
        other = next(key for key in placed.s['actors'] if key != courier)
        self.assertEqual(V.places(placed.s, other)['places'], [])


if __name__ == '__main__':
    unittest.main()
