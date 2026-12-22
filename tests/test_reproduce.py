"""Run with: python -m unittest discover -s tests -v (no pytest needed)."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'analysis'))
import reproduce as rep

class TestResearchLogic(unittest.TestCase):
    def test_category_cleaning(self):
        self.assertEqual(rep.selected_categories(' Risk management ; DATA GOVERNANCE ; risk management '), {'risk management','data governance'})
        self.assertEqual(rep.selected_categories(None), set())

    def test_cell_normalization(self):
        self.assertEqual(rep.cell_text(' x '), 'x')
        self.assertEqual(rep.cell_text(None), '')
        self.assertEqual(rep.cell_text(True), 'True')

    def test_rounding_half_up(self):
        self.assertEqual(rep.round_half_up_percent(1, 8), 13)
        self.assertEqual(rep.round_half_up_percent(1, 40), 3)
        self.assertEqual(rep.round_half_up_percent(54, 220), 25)

    def test_equal_patterns_are_sector_specific(self):
        def row(sec, num, vals):
            return {'sector':sec,'row':num,'values':tuple(vals),'categories':{'risk management'}}
        records = [row('A',2,['x','y']),row('A',3,['x','y']),row('B',2,['x','y']),row('A',4,['x','z'])]
        equal = rep.find_equal_rows(records)
        self.assertEqual(len(equal), 1)
        self.assertEqual((equal[0]['first_row'], equal[0]['matching_row']), (2,3))
        self.assertEqual(len(rep.excluding_matches(records,equal)), 3)
        self.assertEqual(len(rep.find_equal_rows(records,first_n_columns=1)), 2)

    def test_wilson_bounds(self):
        lo, hi = rep.wilson_interval(10, 11)
        self.assertTrue(0 <= lo < hi <= 100)

    def test_source_workbook_regression(self):
        workbook = Path(__file__).resolve().parents[1] / 'data' / 'Artificial Intelligence in the South African Financial Sector_Final.xlsx'
        records, sectors = rep.load_data(workbook)
        self.assertEqual(len(records), 228)
        self.assertEqual(sum(s['rows'] for s in sectors.values()), 228)
        full = rep.find_equal_rows(records)
        limited = rep.find_equal_rows(records, first_n_columns=215)
        self.assertEqual((len(full),len(limited)), (8,10))
        datasets = [records,rep.excluding_matches(records,full),rep.excluding_matches(records,limited)]
        self.assertEqual([len(d) for d in datasets], [228,220,218])
        self.assertEqual([rep.evaluate(d)['match_count'] for d in datasets], [6,12,11])
        self.assertEqual([rep.evaluate(records)['indicators'][i]['count'] for i in (0,6,7)], [112,68,63])

if __name__ == '__main__':
    unittest.main()
