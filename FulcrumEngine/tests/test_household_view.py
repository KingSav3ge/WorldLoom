"""The Household tab's data (fulcrum-household-1), speaker labels on receipts, and the latest provision.

Views only: nothing here changes a rule. See docs/engine/RISE_WORLD_API.md.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import unittest
import household_view as H
from test_needs_relief import _NeedsHelpers

PROFILE = 'rise-needs-3'


def reloaded(state):
    """A state as a host save gives it back: keys sorted as text."""
    return json.loads(json.dumps(state, sort_keys=True))


class SettlementViewTests(_NeedsHelpers, unittest.TestCase):
    def w3(self, **overrides):
        return self.world(needs_profile=PROFILE, **overrides)

    def test_latest_provision_advances_each_day_even_after_a_save(self):
        w = self.w3()
        seen = []
        for _ in range(60):
            self.act(w, 'wait_hour')
            latest = H.latest_provision(reloaded(w.s), 'founder-home')
            if latest and (not seen or latest['at'] != seen[-1]):
                seen.append(latest['at'])
        self.assertGreaterEqual(len(seen), 5)
        self.assertEqual(seen, sorted(seen))
        self.assertGreater(seen[-1], 86400, 'the view moves past the first day')
        saved = reloaded(w.s)
        naive = [a for a in saved['provision']['assessments'].values() if a['household'] == 'founder-home'][-1]
        self.assertNotEqual(naive['at'], seen[-1], 'the last dictionary entry is not the newest after a save')
        self.assertEqual(H.latest_provision(saved, 'founder-home'), H.latest_provision(w.s, 'founder-home'))
        self.assertIsNone(H.latest_provision(self.w3().s, 'founder-home'))

    def test_lines_join_to_the_text_and_name_elin_and_oren(self):
        w = self.w3(permission='seek')
        self.act(w, 'request_grant')
        grant = w.s['settlement_receipts']['founder']['action-1']
        self.assertEqual([(l['speaker'], l['speaker_name'], l['kind']) for l in grant['lines']],
                         [('elin', 'Steward Elin', 'reported'), (None, None, 'narration')])
        self.assertEqual(grant['lines'][1]['text'], 'You have not accepted.')
        self.act(w, 'request_relief')  # no shortfall yet: Elin declines
        self.assertEqual(H.receipt_lines(w.s['settlement_receipts']['founder']['action-2'])[0]['speaker'], 'elin')
        self.until_shortfall(w)
        for _ in range(60):
            if any(d['status'] == 'offered' for d in w.s['oren_deals'].values()): break
            self.act(w, 'wait_hour')
        self.act(w, 'inspect')
        self.act(w, 'accept_deal')
        speakers = set()
        for receipt in H.settlement_receipts(w.s, 'founder'):
            self.assertEqual(' '.join(l['text'] for l in receipt['lines']), receipt['text'])
            for line in receipt['lines']:
                self.assertIn(line['kind'], ('reported', 'deed') if line['speaker'] else ('narration',))
                speakers.add(line['speaker'])
                if line['speaker'] is None:
                    self.assertFalse(line['text'].startswith(('Elin ', 'Steward Elin ', 'Oren offers', 'Oren gives', 'Oren thanks')))
        self.assertEqual(speakers, {None, 'elin', 'oren'})
        offers = [l for r in H.settlement_receipts(w.s, 'founder') for l in r['lines'] if l['text'].startswith('Oren offers you')]
        self.assertTrue(offers and all(l['speaker'] == 'oren' for l in offers))

    def test_receipts_keep_their_order_through_a_save_and_old_receipts_read_as_narration(self):
        w = self.w3(permission='seek')
        for action in ('request_grant', 'accept_grant', 'walk_clearing', 'found', 'wait_hour', 'wait_hour'):
            self.act(w, action)
        before = H.settlement_receipts(w.s, 'founder')
        self.assertEqual(H.settlement_receipts(reloaded(w.s), 'founder'), before)
        self.assertEqual([r['id'] for r in before][2:4], ['action-1', 'action-1:inspection'])
        old = {'text': 'Elin declines. The commons relief store is empty.', 'recorded_at': 3, 'elapsed_seconds': 0}
        self.assertEqual(H.receipt_lines(old), [{'text': old['text'], 'speaker': None, 'speaker_name': None, 'kind': 'narration'}])

    def test_household_sheet_shows_needs_debts_and_goods_and_says_what_this_rise_lacks(self):
        w = self.w3(company='sibling')
        sheet = H.settlement_household(w.s, 'founder')
        self.assertEqual(sheet['schema'], 'fulcrum-household-1')
        self.assertEqual([m['name'] for m in sheet['members']], ['Ari', 'Rowan'])
        self.assertEqual(sheet['members'][0]['needs']['hungry'], False)
        self.assertEqual({k: v['available'] for k, v in sheet['sections'].items()},
                         {'health': False, 'skills': False, 'ledger': True, 'animals': False,
                          'stores': True, 'age': False, 'job': False})
        self.assertEqual((sheet['ledger']['debts'], sheet['ledger']['entries'], sheet['animals']), ([], [], []))
        self.until_shortfall(w)
        self.act(w, 'request_relief')
        before = copy.deepcopy(w.s)
        sheet = H.settlement_household(w.s, 'founder')
        self.assertEqual(w.s, before, 'a view changes nothing')
        [debt] = sheet['ledger']['debts']
        self.assertEqual((debt['to'], debt['to_name'], debt['kind'], debt['status']), ('elin', 'Steward Elin', 'footpath_upkeep', 'open'))
        self.assertEqual(debt['left_seconds'], debt['owed_seconds'])
        came_in = [e for e in sheet['ledger']['entries'] if e['direction'] == 'in']
        self.assertEqual([(e['material'], e['quantity'], e['with_name']) for e in came_in], [('grain', debt['for']['quantity'], 'the commons store')])
        used = sum(e['quantity'] for e in sheet['ledger']['entries'] if e['direction'] == 'used' and e['material'] == 'grain')
        stock = w.s['stocks']['founder-home']['grain']
        start = self.w3(company='sibling').s['stocks']['founder-home']['grain']
        self.assertEqual(start - used + came_in[0]['quantity'], stock, 'the ledger accounts for every portion')
        self.assertEqual(sheet['ledger']['entries'], sorted(sheet['ledger']['entries'], key=lambda e: e['at_seconds']))
        self.assertEqual(len(H.settlement_household(w.s, 'founder', limit=2)['ledger']['entries']), 2)
        self.assertEqual(H.settlement_household(reloaded(w.s), 'founder'), sheet)
        json.dumps(sheet)

    def test_the_sheet_shows_what_the_household_holds_and_what_is_set_aside(self):
        w = self.w3(company='sibling')
        sheet = H.settlement_household(w.s, 'founder')
        held = {i['material']: i for i in sheet['stores']['items']}
        self.assertEqual({m: i['quantity'] for m, i in held.items()}, w.s['stocks']['founder-home'])
        self.assertEqual((held['grain']['set_aside'], held['grain']['free']),
                         ([{'why': 'seed', 'why_text': 'kept as seed', 'quantity': 2, 'text': '2 portions'}], held['grain']['quantity'] - 2))
        self.assertEqual((held['axe']['text'], held['timber']['set_aside']), ('1 serviceable tool', []))
        self.assertEqual((sheet['stores']['site'], sheet['stores']['site_name'], sheet['stores']['founder_here']),
                         ('commons', 'The commons', True))
        for action in ('walk_clearing', 'found', 'build'):
            self.act(w, action)
        before = copy.deepcopy(w.s)
        sheet = H.settlement_household(w.s, 'founder')
        self.assertEqual(w.s, before, 'a view changes nothing')
        held = {i['material']: i for i in sheet['stores']['items']}
        self.assertEqual(held['timber']['set_aside'], [{'why': 'work', 'why_text': 'in use for work under way', 'quantity': 3, 'text': '3 prepared bundles'}])
        self.assertEqual((held['timber']['free'], held['axe']['free']), (held['timber']['quantity'] - 3, 0))
        self.act(w, 'wait_hour')
        self.act(w, 'walk_commons')
        sheet = H.settlement_household(w.s, 'founder')
        self.assertEqual((sheet['stores']['site'], sheet['stores']['founder_here'], sheet['stores']['carried']), ('clearing', False, []))
        for item in sheet['stores']['items']:
            self.assertEqual(item['free'] + sum(p['quantity'] for p in item['set_aside']), item['quantity'])
        # Age and job: this Rise keeps neither, and the sheet says so instead of showing a bare blank.
        self.assertEqual({(m['age'], m['job']) for m in sheet['members']}, {(None, None)})
        for name in ('age', 'job'):
            self.assertIn('keeps no record', sheet['sections'][name]['note'])

    def test_an_unheard_offer_and_an_absent_member_are_not_shown(self):
        w = self.w3(company='sibling', permission='seek')
        for action in ('request_grant', 'accept_grant', 'walk_clearing', 'found', 'walk_commons'):
            self.act(w, action)
        rowan = [m for m in H.settlement_household(w.s, 'founder')['members'] if m['id'] == 'rowan'][0]
        self.assertEqual((rowan['here'], rowan['needs']), (False, None))
        w.s['oren_deals']['deal:x'] = {'status': 'offered', 'grain': 2, 'labour_seconds': 7200, 'worked_seconds': 0,
                                       'offered_at': 0, 'told': False, 'creditor': 'oren-home', 'debtor': 'founder-home', 'source_ref': 'x'}
        self.assertEqual(H.settlement_household(w.s, 'founder')['ledger']['debts'], [])
        w.s['oren_deals']['deal:x']['told'] = True
        self.assertEqual(H.settlement_household(w.s, 'founder')['ledger']['debts'][0]['status'], 'offered')

    def test_without_the_needs_profile_the_sheet_still_works(self):
        sheet = H.settlement_household(self.world().s, 'founder')
        self.assertIsNone(sheet['members'][0]['needs'])
        self.assertEqual(sheet['ledger']['debts'], [])


class WorldHouseholdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import rise_world
        cls.R = rise_world
        cls.game = rise_world.new_game({'city_people': 0, 'company': 'family', 'seed': 'household-sheet'})

    def test_living_rise_sheet_has_health_skills_ledger_and_animals(self):
        game = self.game
        self.R.command(game, 'r1', 'wait', days=3)
        w = game['rw']['places'][game['player']['sid']]['world']
        before = self.R._digest(game)
        sheet = self.R.household_sheet(game)
        self.assertEqual(self.R._digest(game), before, 'a view changes nothing')
        self.assertEqual((sheet['schema'], sheet['campaign']), ('fulcrum-household-1', 'rise-world'))
        self.assertTrue(all(s['available'] for s in sheet['sections'].values()))
        founder = [m for m in sheet['members'] if m['player']][0]
        self.assertEqual(founder['health'], {'state': 'well', 'injuries': []})
        self.assertIn('farming', founder['skills'])
        self.assertIn('strength', founder['stats'])
        self.assertEqual(sheet['ledger']['money']['coins'], w['stocks']['founder-home'].get('money', 0))
        for e in sheet['ledger']['entries']:
            self.assertIn(e['direction'], ('in', 'out'))
            self.assertTrue(e['why'] and e['text'])
        self.assertLessEqual(len(sheet['ledger']['entries']), 30)
        self.assertEqual(len(self.R.household_sheet(game, limit=0)['ledger']['entries']), sheet['ledger']['entries_total'])
        self.assertEqual(sheet['animals'], [{'kind': k, 'count': len(h['born']), 'adults': a, 'young': len(h['born']) - a}
                                            for k, h in sorted(w['herds'].get('founder-home', {}).items()) if h['born']
                                            for a in [len(__import__('animals')._adults(w, h, __import__('animals').species()[k]))]])
        json.dumps(sheet)

    def test_injuries_debts_and_herds_appear_when_the_world_has_them(self):
        import animals
        game = self.R.new_game({'city_people': 0, 'seed': 'household-sheet-2'})
        w = game['rw']['places'][game['player']['sid']]['world']
        pid = game['player']['pid']
        w['people'][pid]['injuries'] = [{'id': 'x', 'severity': 'minor', 'where': 'arm', 'weapon': 'none', 'by': 'p', 'pain': 5,
                                         'heal_left_x100': 300, 'days_since': 2, 'digest': 'd', 'crisis_done': True}]
        w['credit']['founder-home'] = {'owed': 30, 'visits_unpaid': 0, 'bad': False}
        kind = sorted(animals.species())[0]
        w['herds']['founder-home'] = {kind: {'born': [w['seconds'] - 10 * 365 * 86400, w['seconds']], 'births_milli': 0, 'milk_until': 0, 'underfed_days': 0}}
        sheet = self.R.household_sheet(game)
        self.assertEqual(sheet['members'][0]['health']['injuries'], [{'where': 'arm', 'severity': 'minor', 'healing': True, 'days_since': 2}])
        self.assertEqual([(d['kind'], d['owed_coins'], d['status']) for d in sheet['ledger']['debts']], [('credit', 30, 'open')])
        self.assertEqual(sheet['animals'], [{'kind': kind, 'count': 2, 'adults': 1, 'young': 1}])


if __name__ == '__main__':
    unittest.main()
