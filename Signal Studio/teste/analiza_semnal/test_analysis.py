"""Numerical checks on known signals; run with .venv/bin/python -m unittest."""
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np

from signalstudio.analysis_core import SignalData, load_signal, crossings, weighted_stats, waveform_metrics, align_first_edge, align_signal_start_to_zero, fold_points, eye_histogram, eye_metrics, polygon_vertices, polygon_contains, mask_metrics, display_envelope


def wave(t,v):
    return SignalData("test","","waveform",np.array(t),np.array(v),np.ones(len(t)))


class AnalysisTests(unittest.TestCase):
    def test_weighted_histogram_statistics(self):
        m=weighted_stats(np.array([-2.,2.,100.]),np.array([3.,1.,0.]))
        self.assertEqual(m["peak_to_peak_v"],4)
        self.assertEqual(m["mean_v"],-1)
        self.assertEqual(m["rms_v"],2)
        self.assertEqual(m["population"],4)

    def test_linear_crossing_interpolation(self):
        t=np.array([0.,1.,2.,3.])
        v=np.array([-1.,1.,-1.,1.])
        np.testing.assert_allclose(crossings(t,v,0),[.5,2.5])
        np.testing.assert_allclose(crossings(t,v,0,"falling"),[1.5])

    def test_frequency_and_amplitude_of_sine(self):
        t=np.arange(0,5e-6,1e-9)
        data=wave(t,np.sin(2*np.pi*10e6*t)*.5)
        m=waveform_metrics(data)
        self.assertAlmostEqual(m["frequency_hz"],10e6,delta=1e3)
        self.assertAlmostEqual(m["peak_to_peak_v"],1,places=3)
        self.assertAlmostEqual(m["rms_v"],.5/np.sqrt(2),delta=.001)
        self.assertAlmostEqual(m["duty_cycle_percent"],50,delta=.1)
        self.assertGreater(m["rise_10_90_s"],0)

    def test_clock_alignment_changes_offset_not_data(self):
        t=np.linspace(0,100e-9,1001)
        a=wave(t,np.sin(2*np.pi*100e6*(t-2e-9)))
        b=wave(t,np.sin(2*np.pi*100e6*(t-5e-9)))
        original=a.v.copy()
        shift=align_first_edge(a,b,0,0)
        self.assertAlmostEqual(shift,3e-9,delta=1e-12)
        np.testing.assert_equal(a.v,original)

    def test_single_waveform_start_alignment_needs_no_reference(self):
        t=np.arange(0,10e-9,1e-9)
        data=wave(t,np.array([0.,0.,0.,0.,1.,1.,1.,1.,0.,0.]))
        original=data.v.copy()
        shift=align_signal_start_to_zero(data)
        self.assertAlmostEqual(shift,-3.5e-9,delta=1e-15)
        np.testing.assert_equal(data.v,original)

    def test_histogram_cannot_be_reconstructed_as_waveform(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"eye.csv"
            path.write_text("Time_s,Voltage_V,Population\n0,-1,3\n0,1,5\n1,1,4\n")
            data=load_signal(path)
            self.assertEqual(data.kind,"eye")
            with self.assertRaisesRegex(ValueError,"timpi distincti"):
                load_signal(path,kind="waveform")

    def test_multi_channel_load_and_units(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"wave.csv"
            path.write_text("Time [ns],Data [mV],Clock [mV]\n0,-100,200\n1,100,-200\n")
            data=load_signal(path,voltage_column="2")
            self.assertEqual(data.kind,"waveform")
            np.testing.assert_allclose(data.t,[0,1e-9])
            np.testing.assert_allclose(data.v,[-.1,.1])
            self.assertEqual(data.import_options["voltage_column"],"2")

    def test_eye_fold_and_population_conservation(self):
        data=wave(np.arange(100)*.1,np.sin(np.arange(100)))
        t,v,w=fold_points(data,1.)
        self.assertTrue(np.all(t>=0) and np.all(t<1))
        h,xe,ye=eye_histogram(t,v,w,(32,32))
        self.assertEqual(h.sum(),100)

    def test_external_clock_fold_excludes_nonoverlap(self):
        t=np.linspace(-1.,4.,501)
        clock=wave(t,np.sin(2*np.pi*(t-.1)))
        data=wave(np.linspace(0,3,300),np.sin(np.linspace(0,3,300)*9))
        phase,v,w=fold_points(data,.5,clock,2,0)
        self.assertTrue(np.all(phase>=0) and np.all(phase<=.5))
        self.assertGreater(len(phase),0)
        distant=wave(data.t+100,data.v)
        with self.assertRaisesRegex(ValueError,"suprapune"):
            fold_points(distant,.5,clock,2,0)

    def test_observed_eye_gap_known_bins(self):
        h=np.zeros((5,5));h[0,:]=2;h[4,:]=2;h[:,0]=2;h[:,4]=2
        m=eye_metrics(h,np.arange(6.),np.arange(6.),2.5,2.5)
        self.assertEqual(m["eye_height_observed_v"],3)
        self.assertEqual(m["eye_width_observed_s"],3)
        h[2,2]=1
        m=eye_metrics(h,np.arange(6.),np.arange(6.),2.5,2.5)
        self.assertEqual(m["eye_height_observed_v"],0)

    def test_missing_eye_support_is_not_fabricated_opening(self):
        h=np.zeros((5,5));h[0,:]=2
        m=eye_metrics(h,np.arange(6.),np.arange(6.),2.5,2.5)
        self.assertIsNone(m["eye_height_observed_v"])

    def test_folded_eye_width_uses_explicit_period(self):
        h=np.zeros((5,5));h[0,:]=2;h[4,:]=2;h[:,0]=2
        m=eye_metrics(h,np.arange(6.),np.arange(6.),2.5,2.5,period=5.)
        self.assertEqual(m["eye_width_observed_s"],4.)
        m=eye_metrics(h,np.arange(6.),np.arange(6.),2.5,2.5)
        self.assertIsNone(m["eye_width_observed_s"])

    def test_mask_includes_boundary_and_uses_population(self):
        vertices=polygon_vertices("diamond",2e-9,.2,1e-9,0)
        t=np.array([1e-9,0.,1e-9,5e-9]);v=np.array([0.,0.,.1,0.]);w=np.array([3.,2.,4.,8.])
        m,inside=mask_metrics(t,v,w,vertices)
        np.testing.assert_equal(inside,[True,True,True,False])
        self.assertEqual(m["mask_population_hits"],9)
        self.assertEqual(m["mask_status"],"INTERSECTII")

    def test_continuous_trace_hits_between_samples(self):
        vertices=polygon_vertices("rectangle",2.,2.)
        m,inside=mask_metrics(np.array([-2.,2.]),np.array([0.,0.]),np.ones(2),vertices,continuous=True)
        self.assertFalse(inside.any())
        self.assertEqual(m["mask_segment_hits"],1)

    def test_eye_wrap_does_not_create_false_segment(self):
        vertices=polygon_vertices("rectangle",.2,.2,.5,0)
        m,_=mask_metrics(np.array([.99,.01]),np.array([0.,0.]),np.ones(2),vertices,continuous=True,ui=1)
        self.assertEqual(m["mask_segment_hits"],0)

    def test_mask_outside_data_is_not_a_clear_result(self):
        vertices=polygon_vertices("rectangle",1.,1.,100,100)
        m,_=mask_metrics(np.array([0.,1.]),np.array([-1.,1.]),np.ones(2),vertices)
        self.assertFalse(m["mask_covered"])
        self.assertIn("NEDETERMINAT",m["mask_status"])

    def test_display_envelope_keeps_spike(self):
        t=np.arange(200000);v=np.zeros(len(t));v[12345]=7;v[54321]=-8
        x,y=display_envelope(t,v,1000)
        self.assertEqual(y.max(),7);self.assertEqual(y.min(),-8)
        self.assertLessEqual(len(x),1000)


if __name__=="__main__":unittest.main()
