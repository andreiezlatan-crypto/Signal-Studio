"""Regression tests: python3 -m unittest -v."""
import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path

from convert_eye_csv_for_ansys import convert

EYE = """%Time_Per_Column,Time_Of_Column_0,Volts_Per_Row,Voltage_Of_Row_0
1e-9,-2e-9,0.1,-0.2
%unused metadata
0,0,0,0
%Rows,First_Row,Cols,First_Col
2,0,3,0
%Total,Cols,Rows
6,3,2
0,1,2
3,4,5
"""


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = Path(self.tmp.name) / "source.csv"
        self.out = Path(self.tmp.name) / "out.csv"

    def run_csv(self, text, encoding="utf-8", **options):
        self.src.write_text(text, encoding=encoding)
        original = self.src.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()):
            count = convert(self.src, self.out, **options)
        self.assertEqual(self.src.read_bytes(), original)
        with self.out.open() as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ["Time_s", "Voltage_V", "Population"])
        result = [tuple(map(float, row)) for row in rows[1:]]
        self.assertEqual(count, len(result))
        return result

    def test_eye_legacy_negative_origins(self):
        points = self.run_csv(EYE)
        self.assertEqual(len(points), 6)
        self.assertAlmostEqual(points[0][0], -2e-9)
        self.assertAlmostEqual(points[0][1], -0.2)
        self.assertEqual(points[-1][2], 5)

    def test_eye_descending_axes(self):
        points = self.run_csv(EYE.replace("1e-9,-2e-9,0.1,-0.2", "-1e-9,2e-9,-0.1,0.2"))
        self.assertLess(points[1][0], points[0][0])
        self.assertLess(points[3][1], points[0][1])

    def test_eye_subset_offsets(self):
        points = self.run_csv(EYE.replace("2,0,3,0", "2,4,3,7").replace("6,3,2", "100,10,10"))
        self.assertAlmostEqual(points[0][0], 5e-9)
        self.assertAlmostEqual(points[0][1], 0.2)

    def test_eye_decimal_comma_legacy(self):
        text = EYE.replace("1e-9,-2e-9,0.1,-0.2", "0,000000001,-0,000000002,0,1,-0,2")
        points = self.run_csv(text, input_format="eye", delimiter=",")
        self.assertAlmostEqual(points[0][1], -0.2)

    def test_eye_skip_zero(self):
        self.assertEqual(len(self.run_csv(EYE, skip_zero=True)), 5)

    def test_eye_dimension_mismatch(self):
        with self.assertRaisesRegex(ValueError, "metadate grid"):
            self.run_csv(EYE.replace("2,0,3,0", "8,0,3,0").replace("6,3,2", "24,3,8"))

    def test_eye_fractional_dimension(self):
        with self.assertRaisesRegex(ValueError, "intreg"):
            self.run_csv(EYE.replace("2,0,3,0", "2.5,0,3,0"))

    def test_eye_missing_cell(self):
        with self.assertRaisesRegex(ValueError, "lungimi diferite"):
            self.run_csv(EYE.replace("3,4,5", "3,4"))

    def test_signed_waveform_units_and_unicode_minus(self):
        points = self.run_csv("Time [ns];Voltage [mV]\n−2,5;−100\n0;250\n")
        self.assertAlmostEqual(points[0][0], -2.5e-9)
        self.assertAlmostEqual(points[0][1], -0.1)
        self.assertEqual(points[0][2], 1)
        self.assertAlmostEqual(points[1][1], 0.25)

    def test_time_and_voltage_zero_retained(self):
        self.assertEqual(self.run_csv("Time,Voltage\n0,0\n", skip_zero=True), [(0, 0, 1)])

    def test_headerless_triples(self):
        self.assertEqual(self.run_csv("-1,-0.5,3\n0,0,0\n", skip_zero=True), [(-1, -0.5, 3)])

    def test_unit_override_and_multiplier(self):
        points = self.run_csv("Time [ns],Voltage [mV]\n2,3\n",
                              time_unit="ps", volt_unit="V", volt_scale=2)
        self.assertAlmostEqual(points[0][0], 2e-12)
        self.assertEqual(points[0][1], 6)

    def test_population_column_by_name(self):
        points = self.run_csv("Time_s,Voltage_V,Population\n-1,-2,4\n")
        self.assertEqual(points, [(-1, -2, 4)])

    def test_multiple_channels_require_mapping(self):
        with self.assertRaisesRegex(ValueError, "ambigue"):
            self.run_csv("Time [ns],DQ0 [mV],DQ1 [mV]\n1,-100,200\n")
        points = self.run_csv("Time [ns],DQ0 [mV],DQ1 [mV]\n1,-100,200\n",
                              voltage_column="DQ1 [mV]")
        self.assertAlmostEqual(points[0][1], 0.2)

    def test_explicit_columns_and_no_population(self):
        points = self.run_csv("Index,CH1,CH2\n2,-100,200\n",
                              time_column=1, voltage_column=2,
                              population_column="none", volt_unit="mV")
        self.assertEqual(points, [(2, -0.1, 1)])

    def test_negative_population_atomic(self):
        self.out.write_text("existing destination")
        with self.assertRaisesRegex(ValueError, "Populatie negativa"):
            self.run_csv("Time,Voltage,Population\n0,-2,1\n1,-1,-4\n")
        self.assertEqual(self.out.read_text(), "existing destination")
        self.assertEqual(list(Path(self.tmp.name).glob("*.tmp")), [])

    def test_matrix_axes(self):
        points = self.run_csv(";-2;0;2\n-100;0;1;2\n100;3;4;5\n",
                              time_unit="ns", volt_unit="mV", skip_zero=True)
        self.assertEqual(len(points), 5)
        self.assertAlmostEqual(points[0][1], -0.1)
        self.assertAlmostEqual(points[-1][0], 2e-9)

    def test_utf16_tab(self):
        points = self.run_csv("Time_ps\tVoltage_mV\n-1\t-200\n", encoding="utf-16")
        self.assertAlmostEqual(points[0][0], -1e-12)
        self.assertAlmostEqual(points[0][1], -0.2)

    def test_windows_encoding(self):
        points = self.run_csv("Time [µs];Voltage [mV]\n-1;-200\n", encoding="cp1252")
        self.assertAlmostEqual(points[0][0], -1e-6)

    def test_pipe_fortran_exponent(self):
        points = self.run_csv("Time|Voltage\n-1D-9|-2D-3\n")
        self.assertEqual(points, [(-1e-9, -0.002, 1)])

    def test_excel_separator(self):
        self.assertEqual(self.run_csv("sep=;\nTime;Voltage\n1;-2\n"), [(1, -2, 1)])

    def test_bad_row_not_silently_discarded(self):
        with self.assertRaisesRegex(ValueError, "linia 3"):
            self.run_csv("Time,Voltage\n0,1\nbroken,2\n")

    def test_nan_and_invalid_scales(self):
        for text in ("Time,Voltage\n0,nan\n", "Time,Voltage\n0,inf\n"):
            with self.assertRaisesRegex(ValueError, "non-finita"):
                self.run_csv(text)
        for scale in (float("nan"), float("inf"), 0, -1):
            with self.assertRaisesRegex(ValueError, "Scarile"):
                self.run_csv("0,1\n", time_scale=scale)

    def test_source_overwrite_rejected(self):
        self.src.write_text("0,1\n")
        with self.assertRaisesRegex(ValueError, "sursa"):
            convert(self.src, self.src)
        self.assertEqual(self.src.read_text(), "0,1\n")

    def test_unknown_units_do_not_silently_become_si(self):
        with self.assertRaisesRegex(ValueError, "Unitate nerecunoscuta"):
            self.run_csv("Time [UI],Voltage [V]\n-1,0.2\n")
        points = self.run_csv("Time [UI],Voltage [V]\n-1,0.2\n",
                              time_unit="s", time_scale=1e-9)
        self.assertAlmostEqual(points[0][0], -1e-9)

    def test_explicit_mapping_after_preamble(self):
        points = self.run_csv("Instrument,Oscilloscope\nAcquisition,Fast\n"
                              "Index,DQ\n0,-0.2\n",
                              time_column="Index", voltage_column="DQ")
        self.assertEqual(points, [(0, -0.2, 1)])


if __name__ == "__main__":
    unittest.main()
