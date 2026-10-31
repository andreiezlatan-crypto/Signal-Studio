"""A window preserves exact selected populations/voltages and never guesses physical UI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from signalstudio.analysis_core import SignalData, load_signal
from signalstudio.eye_window import crop_eye, suggest_window, grid, read_window_metadata


class EyeWindowTests(unittest.TestCase):
    def make(self,folder):
        path=Path(folder)/'source.csv';path.write_text('original source remains unchanged')
        x=np.arange(256)*10e-12;y=np.linspace(-.5,.5,101)
        level=.3*np.cos(np.pi*np.arange(256)/32)
        h=np.rint(100*(np.exp(-((y[:,None]-level)/.025)**2)+np.exp(-((y[:,None]+level)/.025)**2)))
        xx,yy=np.meshgrid(x,y)
        return SignalData('test',str(path),'eye',xx.ravel(),yy.ravel(),h.ravel())

    def test_geometric_detection_does_not_claim_data_rate(self):
        with TemporaryDirectory() as folder:
            result=suggest_window(self.make(folder));self.assertEqual(result['period_columns'],32)
            self.assertAlmostEqual(result['geometric_period_s']/1e-12,320)
            self.assertNotIn('ui_ps',result)

    def test_exact_selected_cells_roundtrip_and_zero_reference(self):
        with TemporaryDirectory() as folder:
            data=self.make(folder);x,y,h=grid(data);dest=Path(folder)/'eye.csv'
            result=crop_eye(data,dest,xmin_s=x[40],xmax_s=x[72]);loaded=load_signal(dest);cx,cy,ch=grid(loaded)
            np.testing.assert_array_equal(ch,h[:,40:72]);np.testing.assert_array_equal(cy,y)
            np.testing.assert_allclose(cx,x[40:72]+result['time_translation_s'],rtol=0,atol=1e-25)
            self.assertEqual(loaded.w.sum(),result['selected_population']);self.assertGreater(result['excluded_population'],0)
            self.assertNotIn('ui_ps',loaded.initial_view);self.assertTrue(loaded.initial_view['eye_window_export'])
            self.assertEqual((loaded.fine_eye,loaded.eye_heatmap),(data.fine_eye,data.eye_heatmap))
            self.assertEqual(Path(data.path).read_text(),'original source remains unchanged')

    def test_keep_time_and_no_overwrite(self):
        with TemporaryDirectory() as folder:
            data=self.make(folder);dest=Path(folder)/'eye.csv'
            crop_eye(data,dest,xmin_s=0,xmax_s=1e-9,centre_zero=False)
            self.assertEqual(float(load_signal(dest).t.min()),0.)
            with self.assertRaises(ValueError):crop_eye(data,dest,xmin_s=0,xmax_s=1e-9)
            with self.assertRaises(ValueError):crop_eye(data,data.path,xmin_s=0,xmax_s=1e-9)

    def test_tampered_csv_cannot_apply_old_view_settings(self):
        with TemporaryDirectory() as folder:
            data=self.make(folder);dest=Path(folder)/'eye.csv';crop_eye(data,dest,xmin_s=0,xmax_s=1e-9)
            self.assertIsNotNone(read_window_metadata(dest));dest.write_text('changed')
            self.assertIsNone(read_window_metadata(dest))

    def test_invalid_interval_and_waveform_are_rejected(self):
        with TemporaryDirectory() as folder:
            data=self.make(folder);dest=Path(folder)/'eye.csv'
            for low,high in ((2.,1.),(0.,1e-15),(float('nan'),1.)):
                with self.assertRaises(ValueError):crop_eye(data,dest,xmin_s=low,xmax_s=high)
            data.kind='waveform'
            with self.assertRaises(ValueError):suggest_window(data)


if __name__=='__main__':unittest.main()
