"""Regression tests for population-preserving eye-grid coarsening."""
import contextlib
import csv
import io
import math
import tempfile
import unittest
from pathlib import Path

from convert_eye_csv_for_ansys import convert
from eye_converter_gui import run_conversion
from ..conversie.test_converter import EYE


class EyeReductionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.src = self.directory / "grid.csv"
        self.out = self.directory / "reduced.csv"

    def reduce(self, text, limit, **options):
        self.src.write_text(text, encoding="utf-8")
        before = self.src.read_bytes()
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            n = convert(self.src, self.out, max_eye_points=limit, **options)
        self.assertEqual(before, self.src.read_bytes())
        with self.out.open() as stream:
            reader = csv.reader(stream)
            next(reader)
            points = [tuple(map(float, row)) for row in reader]
        self.assertEqual(len(points), n)
        self.assertLessEqual(n, limit)
        return points, log.getvalue()

    def test_large_grid_preserves_all_populations(self):
        # 204800 cells, including zeros and negative axes.
        text = "Time_s,Voltage_V,Population\n" + "".join(
            f"{t-256},{(v-200)/1000},{(t*v)%17}\n"
            for t in range(512) for v in range(400))
        points, log = self.reduce(text, 20000, skip_zero=True)
        self.assertEqual(math.fsum(p[2] for p in points),
                         sum((t*v)%17 for t in range(512) for v in range(400)))
        self.assertLessEqual(len(points), 20000)
        self.assertIn("204800 puncte sursa", log)
        self.assertEqual(points, sorted(points))
        self.assertLess(min(p[0] for p in points), 0)
        self.assertLess(min(p[1] for p in points), 0)

    def test_each_neighbor_group_is_summed(self):
        text = "Time_s,Voltage_V,Population\n" + "".join(
            f"{t},{v},{1+t+10*v}\n" for t in range(4) for v in range(4))
        points, _ = self.reduce(text, 4)
        self.assertEqual(points, [(0.5, 0.5, 26), (0.5, 2.5, 106),
                                  (2.5, 0.5, 34), (2.5, 2.5, 114)])

    def test_no_reduction_below_budget(self):
        points, _ = self.reduce("Time_s,Voltage_V,Population\n-1,-2,3\n1,2,4\n", 100)
        self.assertEqual(points, [(-1, -2, 3), (1, 2, 4)])

    def test_thin_axes_respect_budget(self):
        for swap in (False, True):
            text = "Time_s,Voltage_V,Population\n" + "".join(
                f"{0 if swap else i},{i if swap else 0},1\n" for i in range(1000))
            points, _ = self.reduce(text, 10)
            self.assertEqual(len(points), 10)
            self.assertEqual(math.fsum(p[2] for p in points), 1000)

    def test_zero_filter_happens_after_aggregation(self):
        text = "Time_s,Voltage_V,Population\n0,0,0\n0,1,3\n1,0,0\n1,1,0\n"
        points, _ = self.reduce(text, 1, skip_zero=True)
        self.assertEqual(points, [(0.5, 0.5, 3)])

    def test_eye_metadata_works(self):
        points, _ = self.reduce(EYE, 2)
        self.assertEqual(math.fsum(p[2] for p in points), 15)

    def test_negative_counts_cannot_cancel(self):
        self.out.write_text("existing")
        with self.assertRaisesRegex(ValueError, "Populatie negativa"):
            self.reduce("Time_s,Voltage_V,Population\n0,0,10\n1,1,-2\n", 1)
        self.assertEqual(self.out.read_text(), "existing")

    def test_waveform_cannot_be_silently_coarsened_as_histogram(self):
        with self.assertRaisesRegex(ValueError, "waveform"):
            self.reduce("Time,Voltage\n0,-1\n1,1\n", 1)

    def test_grid_population_is_not_peak_normalized(self):
        points, _ = self.reduce("Time_s,Voltage_V,Population\n0,0,17\n1,1,3\n", 1)
        self.assertEqual(points[0][2], 20)

    def test_fast_gui_uses_separate_filename(self):
        self.src.write_text("Time_s,Voltage_V,Population\n0,0,4\n1,1,2\n")
        original = self.directory / "grid_ansys_import.csv"
        original.write_text("preserve original output")
        out, count, log = run_conversion(self.src, self.directory, True, 1, 1, max_eye_points=1)
        self.assertEqual(out.name, "grid_ansys_fast_1.csv")
        self.assertEqual(original.read_text(), "preserve original output")
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
