"""Trace continuity, periodic clipping and separation from measured counts."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure
from signalstudio.analysis_core import load_signal, eye_histogram, eye_metrics
from signalstudio.eye_population import create_population
from signalstudio.eye_trace_display import build_trace_display, load_trace_display
from signalstudio.plot_rendering import draw_eye
from signalstudio.population_metadata import read_metadata


class TraceDisplayTests(unittest.TestCase):
    def build(self,t,v,**kwargs):
        return build_trace_display(np.asarray(t)*1e-12,np.asarray(v),ui_ps=1000,window_uis=1,
            origin_ps=0,time_min_ps=0,eye_center_ps=500,width=128,height=128,**kwargs)

    def test_linear_paths_fill_gaps_between_samples_without_overshoot(self):
        display=self.build([0,100,200],[0,1,0]);h=display['hist']
        self.assertTrue(np.all(h[:,:27].sum(axis=1)>0))
        self.assertAlmostEqual(np.mean(display['ye'][:2]),0)
        self.assertAlmostEqual(np.mean(display['ye'][-2:]),1)

    def test_window_boundary_wraps_only_the_short_segment(self):
        h=self.build([900,950,1000,1050,1100],[0,0,1,0,0])['hist']
        self.assertGreater(h[:,:8].sum(),0)
        self.assertGreater(h[:,-8:].sum(),0)
        self.assertEqual(h[:,20:100].sum(),0)

    def test_long_capture_gap_is_not_connected(self):
        h=self.build([0,20,40,800,820,840],[0,0,0,1,1,1])['hist']
        self.assertEqual(h[10:100].sum(),0)

    def test_cache_roundtrip_preserves_population_and_exact_rendering(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'wave.csv';dest=Path(tmp)/'eye.csv'
            source.write_text('Time_s,Voltage_V\n'+''.join(f'{i*1e-10},{i%4}\n' for i in range(64)))
            result=create_population(source,dest,ui_ps=1000,axis_mode='central')
            data=load_signal(dest);self.assertIsNotNone(data.eye_display)
            self.assertEqual(data.w.sum(),64)
            original=data.w.copy();h,x,y=eye_histogram(data.t,data.v,data.w)
            expected=eye_metrics(h,x,y,0,1.5)
            ax=Figure().add_subplot()
            image,info=draw_eye(ax,h,x,y,style='Trase fine',trace_display=data.eye_display,
                               opacity=.4,time_offset=2e-10)
            self.assertIn('vizuala',info['colorbar_label'])
            self.assertEqual(image.get_array().shape,(768,2048))
            self.assertEqual(image.get_alpha(),.4)
            self.assertAlmostEqual(image.get_extent()[0],-3e-10)
            exact,_=draw_eye(ax,h,x,y,style='Celule exacte',trace_display=data.eye_display)
            self.assertEqual(exact.get_array().shape,h.shape)
            np.testing.assert_array_equal(data.w,original)
            self.assertEqual(eye_metrics(h,x,y,0,1.5),expected)
            # Portable CSV + metadata + display work even without raw waveform.
            source.unlink();self.assertIsNotNone(load_signal(dest).eye_display)
            cache=dest.parent/result['trace_display']['file'];cache.write_bytes(b'corrupt')
            self.assertIsNone(load_trace_display(dest,read_metadata(dest)))
            self.assertEqual(load_signal(dest).w.sum(),64)

    def test_missing_trace_falls_back_without_inventing_paths(self):
        ax=Figure().add_subplot();h=np.ones((4,5))
        image,info=draw_eye(ax,h,np.arange(6),np.arange(5),style='Trase fine')
        self.assertEqual(image.get_array().shape,(4,5))
        self.assertIn('indisponibile',info['note'])


if __name__=='__main__':unittest.main()
