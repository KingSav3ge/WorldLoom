"""Important relationships for the Personal tab (chronicle-tabs-1, adopted 13 December 2026)."""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import copy
import unittest
import chronicle_view as C
from test_needs_relief import _NeedsHelpers


def view(**standings):
    return {'people': [{'id': key, 'relationship': None if value is None else {'standing': value}}
                       for key, value in standings.items()]}


class ImportantPeopleTests(_NeedsHelpers, unittest.TestCase):
    def test_the_mark_is_the_adopted_seventy_and_comes_from_the_data_file(self):
        self.assertEqual(C.rules()['important_relationship_standing'], 70)
        self.assertEqual(C.rules()['source_ref'], 'adopted-user-rule:chronicle-tabs-1:2026-12-13')

    def test_seventy_and_above_is_important_and_sixty_nine_is_not(self):
        self.assertEqual(C.important_people({}, 'founder', view(elin=70, oren=69, mira=100, rowan=-80)), ['elin', 'mira'])

    def test_no_relationship_rule_means_no_one_is_important(self):
        self.assertEqual(C.important_people({}, 'founder', view(elin=None, oren=None)), [])
        self.assertEqual(C.important_people({}, 'founder', {'people': [{'id': 'elin'}]}), [])

    def test_a_real_new_game_reads_only_and_has_no_one_important_yet(self):
        w = self.world()
        before = copy.deepcopy(w.s)
        self.assertEqual(C.important_people(w.s, 'founder'), [])
        self.assertEqual(w.s, before)


if __name__ == '__main__':
    unittest.main()
