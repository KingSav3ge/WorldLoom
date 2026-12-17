"""Plain words beside the code values in the household sheet and the people data (view-words-1).

The words are labels: each code field keeps its code and gains a sibling ending in `_text`. These
tests check that every code the first Rise's opening produces has words in the data file, that the
codes themselves are unchanged, that an unknown code still reads as words, and that the living
duchy's sheet carries the same fields.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import importlib.util
import unittest
from pathlib import Path

import household_view
import people_view
import view_words

TOOL = Path(__file__).resolve().parents[2] / 'tools' / 'first_half_hour.py'

# (list of entries to read, code field, text field, group in data/view_words.json)
def _pairs(sheet, people):
    rows = [(sheet['ledger']['debts'], 'kind', 'kind_text', 'kind'),
            (sheet['ledger']['debts'], 'status', 'status_text', 'status'),
            (sheet['ledger']['entries'], 'direction', 'direction_text', 'ledger_direction'),
            (people['people'], 'first_met_how', 'first_met_how_text', 'first_met_how')]
    for person in people['people']:
        rows += [(person['obligations'], 'kind', 'kind_text', 'kind'),
                 (person['obligations'], 'status', 'status_text', 'status'),
                 (person['obligations'], 'direction', 'direction_text', 'obligation_direction'),
                 ((person['relationship'] or {}).get('events', []), 'event', 'event_text', 'standing_event')]
    return rows


class ViewWords(unittest.TestCase):
    def test_an_unknown_code_still_reads_as_words_and_no_code_is_no_words(self):
        self.assertEqual(view_words.text('kind', 'some_new_kind'), 'some new kind')
        self.assertIsNone(view_words.text('kind', None))
        self.assertEqual(view_words.texts('right', ['camp', 'temporary_dwelling']), ['Camp', 'Temporary dwelling'])

    def test_no_wording_in_the_file_is_itself_a_code(self):
        for group, words in view_words.data()['words'].items():
            for code, text in words.items():
                self.assertNotIn('_', text, (group, code))
                self.assertTrue(text.strip() and text[0].isupper(), (group, code))

    def test_the_standing_events_all_have_words(self):
        import standing
        self.assertEqual(set(standing.rules()['changes']), set(view_words.data()['words']['standing_event']))

    @unittest.skipUnless(TOOL.exists(), 'tools/first_half_hour.py is not in this copy of the engine')
    def test_every_code_in_the_first_rise_opening_has_words_from_the_file(self):
        spec = importlib.util.spec_from_file_location('first_half_hour_for_words', TOOL)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        games = []
        original = tool.Game.__init__

        def remember(game, setup):
            original(game, setup)
            games.append(game)
        tool.Game.__init__ = remember
        try:
            tool.play()
        finally:
            tool.Game.__init__ = original
        state = games[0].s
        sheet = household_view.settlement_household(state, 'founder', limit=None)
        people = people_view.people(state, 'founder', limit=None)
        words = view_words.data()['words']
        seen = 0
        for entries, code, text, group in _pairs(sheet, people):
            for entry in entries:
                self.assertIn(entry[code], words[group], f'{group}: {entry[code]} has no words')
                self.assertEqual(entry[text], words[group][entry[code]])
                seen += 1
        self.assertGreater(seen, 20)
        grants = [o for p in people['people'] for o in p['obligations'] if o['kind'] == 'grant']
        self.assertTrue(grants)
        for grant in grants:
            self.assertEqual(grant['rights'], ['camp', 'temporary_dwelling'])  # the codes are untouched
            self.assertEqual(grant['rights_text'], ['Camp', 'Temporary dwelling'])
            self.assertEqual(len(grant['suspended_rights_text']), len(grant['suspended_rights']))
        # The people data's debts and the sheet's debts are the same records with the same words.
        by_id = {d['id']: d for d in sheet['ledger']['debts']}
        for person in people['people']:
            for o in person['obligations']:
                if o['id'] in by_id:
                    self.assertEqual((o['kind_text'], o['status_text']),
                                     (by_id[o['id']]['kind_text'], by_id[o['id']]['status_text']))

    def test_the_living_duchy_sheet_carries_the_same_fields(self):
        import people
        w = people.build()
        people.advance(w, 2 * 86400)
        w['credit']['oren-home'] = {'owed': 12, 'visits_unpaid': 1, 'bad': False}
        w.setdefault('labour', {}).setdefault('owed', {})['oren-home>mira-home'] = 6000
        sheet = household_view.world_household(w, 'oren-home', 'oren')
        self.assertEqual([(d['kind'], d['kind_text'], d['status_text']) for d in sheet['ledger']['debts']],
                         [('credit', 'Credit with the carrier', 'Open'), ('wages_owed_by_us', 'Wages we owe', 'Open')])
        for entry in sheet['ledger']['entries']:
            self.assertIn(entry['direction_text'], ('Came in', 'Went out'))


if __name__ == '__main__':
    unittest.main()
