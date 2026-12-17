"""The proposed release pass/fail bars (data/release_bar.json, 4 December 2026) and tools/duchy_bar.py."""
import _engine_path  # noqa: F401
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / 'tools' / 'duchy_bar.py'
BAR = ROOT / 'FulcrumEngine' / 'data' / 'release_bar.json'
bar_tool = None
if TOOL.exists():  # the tool lives in Fulcrum-Engine's tools/, which the joined WorldWard repository does not carry
    spec = importlib.util.spec_from_file_location('duchy_bar', TOOL)
    bar_tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bar_tool)
needs_tool = unittest.skipIf(bar_tool is None, 'tools/duchy_bar.py is not in this checkout')


def _year(n, kind, alive, hunger, poor, c0, c1, hungry=0.0):
    return {'year': n, 'total': {'year_kind': kind, 'alive': alive, 'deaths_hunger': hunger, 'deaths_other': 0,
                                 'births': 0, 'moved_in': 0, 'moved_out': 0, 'poor_short_percent': poor,
                                 'poor_hungry_percent': hungry, 'coin_start': c0, 'coin_end': c1}}


class DuchyBarTest(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(BAR.read_text(encoding='utf-8'))
        self.ordinary = self.spec['ordinary_year_kinds']

    def test_data(self):
        self.assertEqual(self.spec['chosen'], 'D')  # the user's choice, 16 December 2026 (B before, 8 December)
        b, d = self.spec['bars']['B'], self.spec['bars']['D']
        self.assertEqual(b['max_poor_short_percent_any_year'], 15)  # bar B keeps its meaning
        self.assertNotIn('max_poor_hungry_percent_any_year', b)
        self.assertEqual((d['max_poor_short_percent_any_year'], d['max_poor_hungry_percent_any_year']), (None, 2))
        self.assertIn(self.spec['recommended'], self.spec['bars'])

    @needs_tool
    def test_a_calm_run_passes_every_bar(self):
        ys = [_year(i, 'ordinary', 1000, 0, 5, 100, 102) for i in range(1, 4)]
        for key, bar in self.spec['bars'].items():
            self.assertEqual(bar_tool.check(bar, ys, self.ordinary), [], key)

    @needs_tool
    def test_a_famine_year_fails(self):
        ys = [_year(1, 'ordinary', 1000, 0, 5, 100, 100), _year(2, 'bad_wet', 1000, 30, 20, 100, 100)]
        self.assertTrue(bar_tool.check(self.spec['bars']['A'], ys, self.ordinary))
        fails = bar_tool.check(self.spec['bars']['B'], ys, self.ordinary)
        self.assertTrue(any('hunger' in f for f in fails) and any('short' in f for f in fails))

    @needs_tool
    def test_bar_d_lets_the_poor_be_poor_but_not_go_hungry(self):
        # the user, 16 December 2026: "Poor people exist. It wouldn't be realistic to just erase poverty."
        d = self.spec['bars']['D']
        poor_but_fed = [_year(1, 'ordinary', 1000, 0, 40, 100, 100, hungry=0.3)]
        self.assertEqual(bar_tool.check(d, poor_but_fed, self.ordinary), [])
        self.assertTrue(bar_tool.check(self.spec['bars']['B'], poor_but_fed, self.ordinary))
        hungry = [_year(1, 'ordinary', 1000, 0, 5, 100, 100, hungry=2.0)]
        self.assertTrue(any('went hungry' in f for f in bar_tool.check(d, hungry, self.ordinary)))
        old_run = [_year(1, 'ordinary', 1000, 0, 5, 100, 100)]
        del old_run[0]['total']['poor_hungry_percent']
        self.assertTrue(any('not recorded' in f for f in bar_tool.check(d, old_run, self.ordinary)))

    @needs_tool
    def test_coin_fall_and_growth(self):
        ys = [_year(1, 'ordinary', 1000, 0, 5, 100, 85), _year(2, 'ordinary', 1000, 0, 5, 85, 300)]
        fails = bar_tool.check(self.spec['bars']['B'], ys, self.ordinary)
        self.assertTrue(any('fell' in f for f in fails) and any('grew' in f for f in fails))
        self.assertEqual(bar_tool.check(self.spec['bars']['A'], ys, self.ordinary), [])


if __name__ == '__main__':
    unittest.main()


class StagesTest(unittest.TestCase):
    """The user, 13 December 2026: the duchy test runs in stages: 5 years, then to 15, then to 20 and 25."""

    def test_stage_marks(self):
        spec = json.loads(BAR.read_text(encoding='utf-8'))
        self.assertEqual(spec['stages'], [5, 15, 20, 25])
