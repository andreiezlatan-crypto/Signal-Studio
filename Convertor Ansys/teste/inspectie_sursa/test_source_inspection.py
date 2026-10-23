"""Counts exposed to the GUI must match full source, not the preview."""
import tempfile
import unittest
from pathlib import Path
from convert_eye_csv_for_ansys import analyze_source, prepare_source
from ..conversie.test_converter import EYE


class SourceInspectionTests(unittest.TestCase):
    def test_counts_include_zero_cells_and_eligible_points(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"eye.csv";path.write_text(EYE)
            stats=analyze_source(path)
            self.assertEqual(stats["points"],6)
            self.assertEqual(stats["nonzero"],5)
            self.assertEqual(stats["eligible"],5)
            self.assertEqual(stats["population"],15)
            self.assertEqual((stats["time_bins"],stats["voltage_bins"]),(3,2))
            self.assertEqual(analyze_source(path,skip_zero=False)["eligible"],6)

    def test_reusable_reader_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"eye.csv";path.write_text(EYE)
            mode,factory=prepare_source(path)
            self.assertEqual(mode,"eye")
            self.assertEqual(list(factory()),list(factory()))

    def test_count_validates_bad_population(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"eye.csv"
            path.write_text("Time_s,Voltage_V,Population\n0,-1,-2\n")
            with self.assertRaisesRegex(ValueError,"negativa"):analyze_source(path)
