"""The engine's promises to the apps: the shape of every data set they read.

The promises are written in docs/engine/APP_CONTRACT.md. This test builds each data set from fixed
games and compares its field names and types to the stored list beside this file,
`app_contract_shapes.json`. It fails when a field is renamed, removed, added, or changes type, so
the apps cannot be broken by accident.

Nothing here changes a rule or a result: the views are read, never written.

When the test fails after a change you meant to make:

- a field ADDED to a data set is allowed under the contract. Describe it in APP_CONTRACT.md, then
  rewrite the stored list:  python3 -B FulcrumEngine/tests/test_app_contract.py --write
- a field RENAMED, REMOVED or given another TYPE or MEANING is not an edit the contract allows.
  Put the old field back, and publish the new form under a new version name
  (`fulcrum-household-2`, `fulcrum-people-2`, `fulcrum-clock-2`, a new `rise-world` profile).
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import os
import sys
import tempfile
import unittest

import clock
import communication_contract as communication
import household_view as H
import people_view as P
import reasons as Y
import place_view as PL
import reader_status as RS
import rise_world as R
import save_carry as SC
from campaign_library import initial_campaign
from historical_campaigns import historical_entry
from irgs_reference import InvalidEvent
from runtime_contracts import WorldScope
from starting_selection import initialize_player, options_for_world
from test_needs_relief import _NeedsHelpers
from test_solo_provider import AtomicTestHost

STORED = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app_contract_shapes.json')
NEEDS = 'rise-needs-3'
LIVING_OPTIONS = {'founder_name': 'Aldith', 'company': 'sibling', 'city_people': 0, 'seed': 'app-contract'}

# The version names the apps check. A new form of a data set gets a new name; these never change meaning.
NAMES = {'household sheet': H.SCHEMA, 'people': P.SCHEMA, 'places': PL.SCHEMA, 'clock': clock.SCHEMA, 'reasons': Y.SCHEMA,
         'clock profile (first Rise)': clock.PROFILE, 'living duchy profile': R.DEFAULT_PROFILE,
         'saved game between devices': SC.SCHEMA, 'saved-game identity': SC.IDENTITY_SCHEMA,
         'reader status': RS.SCHEMA}

# Objects whose keys are data, not field names (a material, a stat, a skill): only their values are checked.
MAPS = {'stock', 'seed', 'projects[].needed', 'members[].stats', 'members[].skills', 'goods',
        'ledger.opening', 'ledger.from_settlements', 'ledger.to_settlements', 'ledger.imported',
        'ledger.exported', 'pays_percent', '[].why.facts'}
# Objects checked elsewhere or not promised field by field: only their presence and type are checked.
OPAQUE = {'args', 'result', 'rules', 'people[].obligations[].terms',
          'results[].chance', 'chance'}  # the chance line has its own data set below, in all four forms

WHOLE = '(the whole value)'
_STAMP = frozenset(('day', 'hour', 'minute', 'second', 'text', 'text_seconds', 'part'))
_CLOCK_FORMS = {_STAMP: 'clock stamp',
                _STAMP | {'schema', 'profile', 'elapsed_seconds', 'second_of_day'}: 'clock reading'}
_TYPES = {type(None): 'null', bool: 'true/false', int: 'whole number', float: 'decimal number', str: 'text'}


# ---------------------------------------------------------------- reading the shape of a value

class Shape:
    """The field names and types seen in one data set, over every snapshot taken of it."""

    def __init__(self):
        self.types = {}    # path -> the kinds of value seen there
        self.seen = {}     # path -> how many times the field was present
        self.parents = {}  # path -> how many times the object holding it was seen

    def add(self, value):
        self._walk(value, '')
        return self

    def _note(self, path, kind):
        self.types.setdefault(path, set()).add(kind)

    def _walk(self, value, path):
        if isinstance(value, dict):
            named = _CLOCK_FORMS.get(frozenset(value))
            if named and path:
                # A time of day is one form everywhere: it is named here and checked field by field once.
                self._note(path, named)
                CLOCK_SHAPES[named].add(value)
            elif path in MAPS:
                self._note(path, 'table')
                for item in value.values():
                    self._walk(item, path + '{}')
            elif path in OPAQUE:
                self._note(path, 'object')
            else:
                self._note(path, 'object')
                self.parents[path] = self.parents.get(path, 0) + 1
                for key, item in value.items():
                    child = f'{path}.{key}' if path else key
                    self.seen[child] = self.seen.get(child, 0) + 1
                    self._walk(item, child)
        elif isinstance(value, (list, tuple)):
            self._note(path, 'list')
            for item in value:
                self._walk(item, path + '[]')
        else:
            self._note(path, _TYPES[type(value)])

    def listing(self):
        """{field path: 'its types'}, with a note on a field that some entries leave out."""
        found = {}
        for path in sorted(self.types):
            text = ' or '.join(sorted(self.types[path]))
            parent = path.rpartition('.')[0]
            if path in self.seen and self.seen[path] < self.parents.get(parent, 0):
                text += ' (only on some entries)'
            found[path or WHOLE] = text
        return found


CLOCK_SHAPES = {}  # 'clock stamp' / 'clock reading' -> the Shape of every one met while reading the data sets


# ---------------------------------------------------------------- the fixed games

class _Fixtures(_NeedsHelpers):
    """Fixed games, played the same way every time. `fail` is used by the helpers when a game goes astray."""

    def fail(self, message):
        raise AssertionError(message)

    def speak(self, w, key, words):
        request = communication.prepare(w, request_id=key, actor='founder', recipient='oren',
            channel_id='commons-local', command='speak', details={}, intention=words,
            source_ref='explicit-player-speech', branch_id='branch-1', restore_id='restore-1')
        with tempfile.TemporaryDirectory() as directory:
            host = AtomicTestHost(directory, w)
            scope = WorldScope(w.s['campaign_id'], 'branch-1', 'restore-1', w.checksum())
            return communication.execute(w, request, current_scope=scope, persist=host.persist, explicitly_accepted=True)

    def first_rise(self, sets, label, **choices):
        """The first Rise (Steward Elin, Oren, the clearing): the grant, a talk with Oren, a shortfall,
        Oren's deal, Elin's relief, a meal and an hour's work owed. Snapshots are taken along the way."""
        w = self.world(needs_profile=NEEDS, permission='seek', company='sibling', **choices)

        def snapshot():
            sets.setdefault('household sheet / ' + label, Shape()).add(H.settlement_household(w.s, 'founder'))
            sets.setdefault('people / ' + label, Shape()).add(P.people(w.s, 'founder', limit=None))
            sets.setdefault('places / ' + label, Shape()).add(PL.places(w.s, 'founder'))
            sets.setdefault('scene / ' + label, Shape()).add(PL.scene(w.s, 'founder'))
            sets.setdefault('receipts / ' + label, Shape()).add(H.settlement_receipts(w.s, 'founder'))
            sets.setdefault('receipts as stored / ' + label, Shape()).add(
                list(w.s['settlement_receipts'].get('founder', {}).values()))
            sets.setdefault('clock now / ' + label, Shape()).add(clock.of_settlement(w.s))
            sets.setdefault('reasons / ' + label, Shape()).add(Y.settlement_reasons(w.s, 'founder'))
            provision = H.latest_provision(w.s, 'founder-home')
            if provision is not None:
                sets.setdefault('latest provision / first Rise', Shape()).add(provision)

        snapshot()
        try:
            self.act(w, 'build')  # refused: the founder is at the commons, not the clearing
            raise AssertionError('building at the commons should be refused')
        except InvalidEvent as refused:
            sets.setdefault('reason for a refusal / first Rise', Shape()).add(refused.why)
        self.act(w, 'request_grant')
        self.act(w, 'accept_grant')
        spoken = self.speak(w, 'speech', 'I would like to ask about the clearing.')
        sets.setdefault('conversation timing / ' + label, Shape()).add(
            {key: spoken[key] for key in ('elapsed_status', 'elapsed_seconds', 'duration_seconds', 'clock') if key in spoken})
        sets.setdefault('conversation as shown / ' + label, Shape()).add(
            communication.native.presentation(w, 'founder', 'speech'))
        snapshot()
        self.until_shortfall(w)
        for _ in range(60):
            if any(d['status'] == 'offered' for d in w.s['oren_deals'].values()): break
            self.act(w, 'wait_hour')
        self.act(w, 'inspect')
        snapshot()  # Oren's offer heard, not yet answered
        self.act(w, 'accept_deal')
        self.act(w, 'request_relief')
        self.act(w, 'feed_household')
        self.act(w, 'oren_work')
        snapshot()
        saved = json.loads(json.dumps(w.s, sort_keys=True))  # as a save gives it back
        assert Y.settlement_reasons(saved, 'founder') == Y.settlement_reasons(w.s, 'founder')
        for record in saved['settlement_receipts']['founder'].values():
            record.pop('why')  # a save from before reasons were kept: each result says none was recorded
        sets.setdefault('reasons / a save from before reasons were kept', Shape()).add(Y.settlement_reasons(saved, 'founder'))
        saved = json.loads(json.dumps(w.s, sort_keys=True))
        assert H.settlement_household(saved, 'founder') == H.settlement_household(w.s, 'founder')
        assert P.people(saved, 'founder') == P.people(w.s, 'founder')
        # The pack rule (rise-needs-4): what the founder carries appears on the sheet, and its reasons are told.
        played, w = w, self.world(needs_profile='rise-needs-4', company='sibling', **choices)
        for action in ('walk_clearing', 'found', 'pack_food', 'walk_commons', None, 'walk_clearing'):
            if action: self.act(w, action)
            else: snapshot()
        snapshot()
        return played

    def dated_start(self, sets):
        """A dated start (1415, the quay): the people view where the engine keeps fewer records."""
        preview = historical_entry('hyw-1415')
        world = initial_campaign('military', 'synthetic-pack', scenario_id='hundred-years-war',
                                 entry_id='hyw-1415', snapshot_sha256=preview['snapshot_sha256'])
        options = options_for_world(world)
        world = initialize_player(world, {'kind': 'new', 'name': 'Synthetic courier', 'species': 'human',
                                          'opening_id': 'quay-contact-decision-v1'},
                                  selection_digest=options['selection_digest'], request_ref='explicit-synthetic-opening-review')
        actor = world.s['player_actor_ids'][0]
        sets.setdefault('people / dated start (1415)', Shape()).add(P.people(world.s, actor, limit=None))
        sets.setdefault('places / dated start (1415)', Shape()).add(PL.places(world.s, actor))
        # The same start with the dated-start clock (clock-2): a look, a request, and the times they carry.
        from scene_actions import execute_scene_action
        world = initial_campaign('military', 'synthetic-pack', scenario_id='hundred-years-war',
                                 entry_id='hyw-1415', snapshot_sha256=preview['snapshot_sha256'])
        options = options_for_world(world)
        sets.setdefault('start options: clock profiles of an opening', Shape()).add(
            options['playable_openings'][0]['clock_profiles']['clock-2'] | {'action_seconds': {}})
        world = initialize_player(world, {'kind': 'new', 'name': 'Synthetic courier', 'species': 'human',
                                          'opening_id': 'quay-contact-decision-v1', 'clock_profile': 'clock-2'},
                                  selection_digest=options['selection_digest'], request_ref='explicit-synthetic-opening-review')
        actor = world.s['player_actor_ids'][0]
        for key in ('look-quay', 'request-dispatch-help'):
            result = execute_scene_action(world, 'synthetic:' + key, actor, {'kind': 'scene_action', 'action_id': key},
                                          'explicit-synthetic-' + key)
            sets.setdefault('scene action outcome / dated start with the clock', Shape()).add(result['outcome'])
        sets.setdefault('clock now / dated start with the clock', Shape()).add(clock.of_game(world.s))
        sets.setdefault('people / dated start with the clock', Shape()).add(P.people(world.s, actor, limit=None))

    def living_duchy(self, sets):
        """Rise on the living duchy: a morning's work, a day's wait, a walk to the nearest neighbour."""
        game = R.new_game(LIVING_OPTIONS)

        def snapshot():
            for name, view in (('household', R.household(game)), ('household sheet', R.household_sheet(game)),
                               ('people here', R.people(game)), ('map', R.map_view(game)),
                               ('market', R.market(game)), ('council', R.council(game)),
                               ('what happened', R.what_happened(game, since_day=0)),
                               ('clock now', R.clock_now(game)), ('carrier', R.carrier_context(game))):
                sets.setdefault(name + ' / living duchy', Shape()).add(view)

        def command(key, verb, **args):
            receipt = R.command(game, key, verb, **args)
            sets.setdefault('command receipt / living duchy', Shape()).add(receipt)
            return receipt

        snapshot()
        dark = command('c1', 'act', text='I gather firewood for 2 hours')  # midnight: the engine asks first
        assert not dark['committed'] and dark['result']['status'] == 'clarify', dark
        sets.setdefault('free text not played / living duchy', Shape()).add(dark['result'])
        command('c2', 'wait', hours=8)
        played = command('c3', 'act', text='I gather firewood for 2 hours')
        assert played['committed'], played
        sets.setdefault('free text played / living duchy', Shape()).add(played['result'])
        waited = command('c4', 'wait', days=1)
        sets.setdefault('wait result / living duchy', Shape()).add(waited['result'])
        snapshot()
        nearest = min((s for s in R.map_view(game)['settlements'] if s['road_hours_from_you'] is not None),
                      key=lambda s: (s['road_hours_from_you'], s['id']))
        gone = command('c5', 'go', to=nearest['id'])
        assert gone['committed'], gone
        snapshot()
        sets.setdefault('reasons / living duchy', Shape()).add(Y.world_reasons(game))
        # The same sheet for the households of the place visited. The apps only ever get the founder's own;
        # this is how the test meets animals, wages owed and credit, which the founder does not have yet.
        world = game['rw']['places'][nearest['id']]['world']
        for hid in sorted(world['households']):
            if any(world['people'][p]['alive'] for p in world['households'][hid]['members']):
                sets['household sheet / living duchy'].add(H.world_household(world, hid, limit=5))
        # Everyone the founder knows (fulcrum-people-1), after speaking to someone and trying to sway them.
        here = R.people(game)['here']
        if here:
            command('c6', 'act', text=f'I say "Good day to you" to {here[0]["name"]}')
            command('c7', 'act', text=f'I persuade {here[0]["name"]} to help me', confirmed=True)
        sets.setdefault('people / living duchy', Shape()).add(R.people_sheet(game, limit=0))
        return game

    def records_written_by_hand(self, sets):
        """The parts of the living-duchy sheet a short game does not reach: a debt to the carrier, wages owed
        and an injury. The records are set by hand on the small cast village, in the form the rules write
        them (people.py credit, labour.py wages, contests.py injuries), and read through the same view."""
        import people
        w = people.build()
        people.advance(w, 2 * 86400)
        w['credit']['oren-home'] = {'owed': 12, 'visits_unpaid': 1, 'bad': False}
        w.setdefault('labour', {}).setdefault('owed', {})['oren-home>mira-home'] = 6000
        w['people']['oren']['injuries'] = [{'where': 'arm', 'severity': 'serious', 'heal_left_x100': 100,
                                            'days_since': 2, 'pain': 40}]
        sets['household sheet / living duchy'].add(H.world_household(w, 'oren-home', 'oren'))
        sets['household sheet / living duchy'].add(H.world_household(w, 'mira-home'))


def carried_save(sets):
    """A saved game between devices: the identity card in every state, a packed file's summary, and the
    comparison in each of its answers. The parts are stand-ins; the engine never reads inside them."""
    def parts(text):
        return {'record.json': text.encode()}
    t = ['2026-12-17T10:00:00Z', '2026-12-17T11:00:00Z', '2026-12-17T12:00:00Z']
    fresh = SC.new_identity(now=t[0], device='computer')
    base = SC.stamp(fresh, parts('day 1'), saved_at=t[0], progress_seconds=3600)
    phone = SC.received(base, device='phone')
    further = SC.stamp(base, parts('day 2'), saved_at=t[1])
    other_path = SC.stamp(phone, parts('another way'), saved_at=t[2], progress_seconds=7200)
    kept = SC.second_save(further, existing_second_saves=0)
    sets['saved-game identity'] = Shape().add([fresh, base, phone, further, other_path, kept])
    blob = SC.pack(parts('day 2'), further, name='Aldith', kind='living-rise', edition='4.1.0', packed_at=t[2])
    sets['packed save summary'] = Shape().add(SC.inspect(blob))
    sets['copy comparison'] = Shape().add([SC.compare(base, phone), SC.compare(phone, further), SC.compare(further, phone),
                                           SC.compare(further, other_path), SC.compare(other_path, kept)])


def reader_statuses(sets):
    """The reader status in each of its states: on, each kind of off, a warning, used up, and a last line
    read by each reader. Nothing is sent anywhere; the key is a stand-in."""
    import claude_reader
    key = lambda: 'synthetic-key'  # noqa: E731
    with tempfile.TemporaryDirectory() as folder:
        room = claude_reader.ReaderBudget(os.path.join(folder, 'room.json'), 5)
        spent = claude_reader.ReaderBudget(os.path.join(folder, 'spent.json'), 0)
        turns = {'left': 120, 'allowance': 400, 'renews': '1 January'}
        sets['reader status'] = Shape().add([
            RS.status(budget=room, credential_reader=key),
            RS.status(budget=room, credential_reader=key, turns=turns,
                      last={'source': 'claude', 'reason': 'read', 'model': 'claude-haiku-5-5'}),
            RS.status(budget=room, credential_reader=key, turns={**turns, 'left': 10},
                      last={'source': 'rules', 'reason': 'transport_timeout', 'model': None}),
            RS.status(budget=room, credential_reader=key, turns={'left': 0}),
            RS.status(budget=spent, credential_reader=key), RS.status(enabled=False),
            RS.status(budget=room, credential_reader=lambda: None),
            RS.status(app_reader=True, turns=turns, model='the-apps-model'), RS.status(app_reader=True)])


def observed():
    """Every data set the apps read, built from the fixed games: {data set: {field: types}}."""
    sets = {}
    CLOCK_SHAPES.clear()
    CLOCK_SHAPES.update({'clock stamp': Shape(), 'clock reading': Shape()})
    fixtures = _Fixtures()
    fixtures.first_rise(sets, 'first Rise with the clock', clock_profile='clock-1')
    fixtures.first_rise(sets, 'first Rise without the clock')
    fixtures.dated_start(sets)
    fixtures.living_duchy(sets)
    fixtures.records_written_by_hand(sets)
    carried_save(sets)
    reader_statuses(sets)
    # What a player is told about chance: the form in force is the user's rule, so all four are read.
    sets['reasons chance line'] = Shape().add([Y.chance_line(6200, 7100, False, shown) for shown in Y.SHOWN]
                                              + [Y.chance_line(6200, 100, True, shown) for shown in Y.SHOWN]
                                              + [Y._no_chance()])
    sets.update(CLOCK_SHAPES)
    return {'names': dict(NAMES), 'data_sets': {name: sets[name].listing() for name in sorted(sets)}}


def differences(stored, found):
    """Plain sentences for every way `found` differs from `stored` (the same form as `observed`)."""
    lines = []
    for key in sorted(set(stored['names']) | set(found['names'])):
        was, now = stored['names'].get(key), found['names'].get(key)
        if was != now:
            lines.append(f'version name "{key}": promised {was!r}, the engine now gives {now!r}')
    for name in sorted(set(stored['data_sets']) | set(found['data_sets'])):
        was, now = stored['data_sets'].get(name), found['data_sets'].get(name)
        if was is None:
            lines.append(f'{name}: a new data set that is not in the stored list')
            continue
        if now is None:
            lines.append(f'{name}: promised, but the engine no longer gives it')
            continue
        for field in sorted(set(was) | set(now)):
            if field not in now:
                lines.append(f'{name}: field "{field}" ({was[field]}) is promised but missing: renamed or removed?')
            elif field not in was:
                lines.append(f'{name}: field "{field}" ({now[field]}) is new and not in the stored list')
            elif was[field] != now[field]:
                lines.append(f'{name}: field "{field}" was promised as {was[field]}, and is now {now[field]}')
    return lines


def _stored():
    with open(STORED, encoding='utf-8') as f:
        return json.load(f)


class AppContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.found = observed()
        cls.stored = _stored()

    def test_every_data_set_has_the_promised_fields_and_types(self):
        lines = differences(self.stored, self.found)
        self.assertEqual(lines, [], '\n\nThe data the apps read no longer matches docs/engine/APP_CONTRACT.md:\n  '
                         + '\n  '.join(lines) + '\n\n' + __doc__.split('When the test fails', 1)[1].join(('When the test fails', '')))

    def test_a_renamed_field_is_caught(self):
        changed = copy.deepcopy(self.found)
        fields = changed['data_sets']['household sheet / first Rise with the clock']
        fields['ledger.entries[].amount'] = fields.pop('ledger.entries[].quantity')
        lines = differences(self.found, changed)
        self.assertEqual(len(lines), 2)
        self.assertIn('"ledger.entries[].quantity" (whole number) is promised but missing', lines[1])
        self.assertIn('"ledger.entries[].amount" (whole number) is new', lines[0])

    def test_a_changed_type_a_missing_data_set_and_a_changed_name_are_caught(self):
        changed = copy.deepcopy(self.found)
        changed['data_sets']['map / living duchy']['settlements[].x'] = 'text'
        del changed['data_sets']['people / dated start (1415)']
        changed['names']['people'] = 'fulcrum-people-2'
        lines = differences(self.found, changed)
        self.assertEqual(len(lines), 3)
        self.assertTrue(any('was promised as whole number, and is now text' in line for line in lines))
        self.assertTrue(any('no longer gives it' in line for line in lines))
        self.assertTrue(any("promised 'fulcrum-people-1'" in line for line in lines))

    def test_the_views_say_which_version_they_are(self):
        self.assertEqual(self.stored['names'], NAMES)
        w = _Fixtures().world(needs_profile=NEEDS, clock_profile='clock-1')
        self.assertEqual(H.settlement_household(w.s, 'founder')['schema'], 'fulcrum-household-1')
        self.assertEqual(P.people(w.s, 'founder')['schema'], 'fulcrum-people-1')
        self.assertEqual(clock.of_settlement(w.s)['schema'], 'fulcrum-clock-1')
        self.assertEqual(clock.of_settlement(w.s)['profile'], 'clock-1')

    def test_not_available_is_said_plainly_never_as_an_empty_list(self):
        plain = _Fixtures().world(needs_profile=NEEDS)  # the first Rise, started without the clock
        sheet = H.settlement_household(plain.s, 'founder')
        self.assertIsNone(sheet['clock'], 'no clock: the field is there and empty')
        self.assertIsNone(P.people(plain.s, 'founder')['clock'])
        for view in (sheet, P.people(plain.s, 'founder')):
            for name, section in view['sections'].items():
                self.assertEqual(set(section), {'available', 'note'})
                self.assertIs(type(section['available']), bool)
                if not section['available']:
                    self.assertTrue(section['note'], f'{name} is not available and says why')
        self.assertFalse(sheet['sections']['animals']['available'])
        self.assertEqual(sheet['animals'], [])
        self.assertTrue(all(m['health'] is None and m['skills'] is None for m in sheet['members']))

    def test_the_document_names_every_data_set_and_version(self):
        path = os.path.join(os.path.dirname(STORED), '..', '..', 'docs', 'engine', 'APP_CONTRACT.md')
        with open(path, encoding='utf-8') as f:
            text = f.read()
        for name in NAMES.values():
            self.assertIn(f'`{name}`', text)
        for data_set in self.stored['data_sets']:
            self.assertIn(data_set.split(' / ')[0], text.lower(), f'APP_CONTRACT.md does not describe "{data_set}"')


if __name__ == '__main__':
    if '--write' in sys.argv:
        with open(STORED, 'w', encoding='utf-8') as f:
            json.dump(observed(), f, indent=1, sort_keys=True, ensure_ascii=False)
            f.write('\n')
        print('Wrote', STORED)
    else:
        unittest.main()
