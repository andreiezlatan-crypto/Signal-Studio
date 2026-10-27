"""AEYEPROBE exports contain voltage samples, not implicit density values."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from signalstudio.analysis_core import load_signal, fold_points

HEADER='"Time [us]","AEYEPROBE(DQ0_5_J1_rx_eye) [V]"\n'


class AnsysEyeImportTests(unittest.TestCase):
    def test_chronological_export_keeps_absolute_voltage_and_us_scale(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'WRITE.csv';path.write_text(HEADER+'0,1.539\n0.000078125,0.264\n0.00015625,1.55\n')
            with patch('signalstudio.analysis_core.prepare_source',side_effect=AssertionError('Generic row materialization should be avoided')):
                data=load_signal(path)
            self.assertEqual(data.kind,'waveform')
            np.testing.assert_allclose(data.t,[0,78.125e-12,156.25e-12])
            np.testing.assert_allclose(data.v,[1.539,.264,1.55])
            np.testing.assert_equal(data.w,[1,1,1])

    def test_ansys_eye_mode_folds_chronological_samples_with_explicit_ui(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'WRITE.csv';path.write_text(HEADER+'0,1.5\n0.00125,0.25\n0.0025,1.5\n0.00375,0.25\n')
            data=load_signal(path,kind='ansys_eye',eye_ui_ps=2500)
            self.assertEqual(data.kind,'waveform')
            self.assertEqual(data.initial_view,dict(mode='Eye diagram',ui_ps=2500))
            phase,_,_=fold_points(data,2500e-12)
            self.assertTrue(np.all(phase>=0) and np.all(phase<2500e-12))

    def test_repeated_times_stay_folded_eye(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'eye.csv';path.write_text(HEADER+'0,.25\n0,1.5\n0.00125,.25\n0.00125,1.5\n')
            self.assertEqual(load_signal(path).kind,'eye')
            with self.assertRaises(ValueError):load_signal(path,kind='waveform')

    def test_multiple_probe_columns_require_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'eye.csv';path.write_text('Time [ns],AEYEPROBE(DQ0) [V],AEYEPROBE(DQ1) [V]\n0,.2,1.5\n1,1.5,.2\n')
            with self.assertRaises(ValueError):load_signal(path)
            np.testing.assert_allclose(load_signal(path,voltage_column='3').v,[1.5,.2])

    def test_invalid_ui_and_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'eye.csv';path.write_text(HEADER+'0,nan\n1,1.5\n')
            with self.assertRaises(ValueError):load_signal(path)
            with self.assertRaises(ValueError):load_signal(path,kind='ansys_eye',eye_ui_ps=0)


if __name__=='__main__':unittest.main()
