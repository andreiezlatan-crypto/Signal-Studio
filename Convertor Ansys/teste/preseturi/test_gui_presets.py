"""Preset suggestions must never guess electrical units or mix channels."""
import csv
import tempfile
import unittest
from pathlib import Path

from eye_converter_gui import inspect_source, run_conversion, suggest_channel, PRESETS


class PresetTests(unittest.TestCase):
    def test_channel_suggestions(self):
        self.assertEqual(suggest_channel(["Time [ns]", "PCIe Diff [mV]", "Trigger"], "pcie"), 1)
        self.assertEqual(suggest_channel(["Time", "DQ0", "Clock"], "ddr"), 1)
        self.assertEqual(suggest_channel(["Time", "MDI0", "Trigger"], "ethernet"), 1)
        self.assertEqual(suggest_channel(["Time", "USB Diff", "Trigger"], "usb"), 1)

    def test_ambiguous_channels_require_selection(self):
        self.assertIsNone(suggest_channel(["Time", "DQ0", "DQ1"], "ddr"))
        self.assertIsNone(suggest_channel(["Time", "MDI0", "MDI1"], "ethernet"))

    def test_all_presets_preserve_declared_units(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            src = path / "sample.csv"
            src.write_text("Time [ns];Voltage [mV]\n-2;-100\n0;200\n", encoding="utf-8")
            for preset in PRESETS:
                with self.subTest(preset=preset):
                    sep, mode, headers = inspect_source(src)
                    self.assertEqual((sep, mode), (";", "table"))
                    idx = suggest_channel(headers, preset)
                    self.assertEqual(idx, 1)
                    out, count, log = run_conversion(src, path, True, 1, 1,
                                                     voltage_column=str(idx+1))
                    self.assertEqual(count, 2)
                    with out.open() as f:
                        points = list(csv.reader(f))
                    self.assertAlmostEqual(float(points[1][0]), -2e-9)
                    self.assertAlmostEqual(float(points[1][1]), -0.1)


if __name__ == "__main__":
    unittest.main()
