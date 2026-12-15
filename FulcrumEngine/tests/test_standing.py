"""Standing with the founder in the first Rise (rise-standing-1, adopted 13 December 2026).

A number from -100 to 100 for each pair, worked out from recorded events. Shown only: it decides nothing.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import json
import unittest
import people_view as P
import standing
from test_needs_relief import _NeedsHelpers
from test_rise_needs_3 import RiseNeeds3Tests

PROFILE = 'rise-needs-3'


def relation(w, who):
    return {p['id']: p for p in P.people(w.s, 'founder')['people']}[who]['relationship']


class StandingTests(_NeedsHelpers, unittest.TestCase):
    def offered(self):
        return RiseNeeds3Tests('test_declining_changes_nothing').offered()

    def work_off(self, w):
        for _ in range(2):
            if w.s['needs']['founder']['hungry']:
                w.s['stocks']['founder-home']['grain'] += 1; w.s['opening_stock']['grain'] += 1  # synthetic food
                self.act(w, 'feed_household')
            if w.s['needs']['founder']['worked_since_rest'] >= 14400 - 3600:
                self.act(w, 'rest')
            self.act(w, 'oren_work')
            while any(p['status'] == 'active' for p in w.s['projects'].values() if p['kind'] == 'labour'):
                self.act(w, 'wait_hour')

    def test_the_numbers_are_the_adopted_ones_and_live_in_the_data_file(self):
        r = standing.rules()
        self.assertEqual((r['min'], r['max'], r['start']), (-100, 100, 0))
        self.assertEqual(r['changes'], {'lent_grain': 10, 'debt_done_on_time': 10, 'debt_done_late': 5,
                                        'deal_lapsed': -20, 'upkeep_overdue': -10})
        self.assertEqual([standing.label(v) for v in (-100, -21, -20, 0, 19, 20, 59, 60, 100)],
                         ['cold', 'cold', 'neutral', 'neutral', 'neutral', 'friendly', 'friendly', 'close', 'close'])

    def test_everyone_starts_at_nought_and_the_section_is_available(self):
        w = self.world(needs_profile=PROFILE)
        view = P.people(w.s, 'founder')
        self.assertTrue(view['sections']['relationship']['available'])
        for person in view['people']:
            self.assertEqual((person['relationship']['standing'], person['relationship']['label'], person['relationship']['events']),
                             (0, 'neutral', []))
            self.assertEqual(person['relationship']['profile'], 'rise-standing-1')

    def test_a_kept_deal_makes_oren_friendly(self):
        w = self.offered()
        self.assertEqual(relation(w, 'oren')['standing'], 0, 'an offer alone changes nothing')
        self.act(w, 'accept_deal')
        self.assertEqual((relation(w, 'oren')['standing'], relation(w, 'oren')['label']), (10, 'neutral'))
        self.work_off(w)
        self.assertEqual([d['status'] for d in w.s['oren_deals'].values()], ['settled'])
        oren = relation(w, 'oren')
        self.assertEqual((oren['standing'], oren['label']), (20, 'friendly'))
        self.assertEqual([(e['event'], e['change'], e['standing_after']) for e in oren['events']],
                         [('lent_grain', 10, 10), ('debt_done_on_time', 10, 20)])
        self.assertEqual(relation(w, 'elin')['standing'], 0, 'dealings with Oren do not touch Elin')

    def test_a_lapsed_deal_costs_twenty_and_late_work_wins_back_five(self):
        w = self.offered()
        self.act(w, 'accept_deal')
        deal = next(iter(w.s['oren_deals'].values()))
        while w.s['elapsed_time']['seconds'] < deal['due_at']:
            self.act(w, 'wait_hour')
        self.assertEqual((relation(w, 'oren')['standing'], relation(w, 'oren')['label']), (-10, 'neutral'))
        self.work_off(w)
        self.assertEqual([d['status'] for d in w.s['oren_deals'].values()], ['settled_late'])
        oren = relation(w, 'oren')
        self.assertEqual([(e['event'], e['standing_after']) for e in oren['events']],
                         [('lent_grain', 10), ('deal_lapsed', -10), ('debt_done_late', -5)])
        self.assertEqual(oren['label'], 'neutral')

    def test_relief_lifts_elin_and_overdue_upkeep_lowers_her(self):
        w = self.world(needs_profile='rise-needs-2')
        self.until_shortfall(w)
        self.act(w, 'request_relief')
        self.assertEqual(relation(w, 'elin')['standing'], 10)
        for _ in range(120):
            if w.s['grants']['founding'].get('suspended_rights'): break
            self.act(w, 'wait_hour')
        self.assertEqual(w.s['grants']['founding']['suspended_rights'], ['temporary_dwelling'])
        elin = relation(w, 'elin')
        self.assertEqual([(e['event'], e['standing_after']) for e in elin['events']], [('lent_grain', 10), ('upkeep_overdue', 0)])
        # Worked off after being found overdue: late, so +5.
        state = copy.deepcopy(w.s)
        debt = next(iter(state['relief_obligations'].values()))
        debt.update(status='discharged', discharged_seconds=debt['owed_seconds'], discharged_at=state['elapsed_time']['seconds'])
        events = standing.settlement_standing(state, 'founder-home', 'founder')['elin']
        self.assertEqual((events['standing'], events['events'][-1]['event']), (5, 'debt_done_late'))
        # Worked off before any inspection found it overdue: on time, so +10.
        prompt = copy.deepcopy(state)
        prompt['settlement_receipts']['founder'] = {k: r for k, r in prompt['settlement_receipts']['founder'].items()
                                                   if not k.startswith('steward-inspection:')}
        self.assertEqual(standing.settlement_standing(prompt, 'founder-home', 'founder')['elin']['standing'], 20)

    def test_standing_is_only_shown_and_survives_a_save(self):
        w = self.offered()
        self.act(w, 'accept_deal')
        before = w.save()
        view = P.people(w.s, 'founder')
        self.assertEqual(w.save(), before, 'working out standing changes nothing')
        self.assertEqual(P.people(json.loads(json.dumps(w.s, sort_keys=True)), 'founder'), view)
        self.assertNotIn('rise-standing-1', json.dumps(w.s), 'nothing about standing is stored in the game')

    def test_the_number_stays_within_its_limits(self):
        self.assertEqual(standing.rules()['min'], -100)
        w = self.offered()
        self.act(w, 'accept_deal')
        state = copy.deepcopy(w.s)
        deal = next(iter(state['oren_deals'].values()))
        for n in range(12):
            state['oren_deals'][f'deal:synthetic-{n}'] = {**copy.deepcopy(deal), 'lapsed_at': deal['accepted_at'] + n, 'status': 'settled_late'}
        self.assertEqual(standing.settlement_standing(state, 'founder-home', 'founder')['oren']['standing'], -100)


if __name__ == '__main__':
    unittest.main()
