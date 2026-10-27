"""Known edge times and weighted distributions validate displayed measurements."""
import unittest
import numpy as np
from signalstudio.analysis_core import SignalData
from signalstudio.signal_characteristics import waveform_characteristics, eye_characteristics, phase_spread, MODELS


def edges_wave(edges):
    t=[];v=[]
    for i,edge in enumerate(edges):
        polarity=1 if i%2==0 else -1
        t.extend([edge-.01e-9,edge+.01e-9]);v.extend([-polarity,polarity])
    return SignalData("known","","waveform",np.array(t),np.array(v),np.ones(len(t)))


class CharacteristicsTests(unittest.TestCase):
    def test_clock_jitter_period_cycle_and_fitted_tie(self):
        n=np.arange(24);rising=(n+np.sin(n*.8)*.02)*1e-9
        edges=np.sort(np.r_[rising,rising+.5e-9])
        m=waveform_characteristics(edges_wave(edges),0,1e-9,MODELS[1])
        periods=np.diff(rising);cc=np.diff(periods)
        residual=rising-np.polyval(np.polyfit(n,rising,1),n)
        self.assertAlmostEqual(m["period_jitter_pp_s"]/1e-12,np.ptp(periods)/1e-12,places=6)
        self.assertAlmostEqual(m["cycle_jitter_peak_s"]/1e-12,np.abs(cc).max()/1e-12,places=6)
        self.assertAlmostEqual(m["tie_fitted_rms_s"]/1e-12,np.std(residual)/1e-12,places=6)
        self.assertAlmostEqual(m["tie_fitted_pp_s"]/1e-12,np.ptp(residual)/1e-12,places=6)
        self.assertAlmostEqual(m["positive_pulse_median_s"]/1e-9,.5,places=6)

    def test_nrz_runs_do_not_become_ui_jitter(self):
        positions=np.array([1,2,5,7,8,12,16,17],float)
        perturb=np.array([-.03,.03,-.03,.03,-.03,.03,-.03,.03])
        m=waveform_characteristics(edges_wave((positions+perturb)*1e-9),0,1e-9,MODELS[2])
        self.assertAlmostEqual(m["ui_phase_jitter_pp_s"]/1e-9,.06,places=6)
        self.assertAlmostEqual(m["ui_phase_jitter_rms_s"]/1e-9,.03,places=6)
        self.assertNotIn("tie_fitted_pp_s",m)

    def test_phase_wrap_is_not_a_full_ui_of_jitter(self):
        pp,rms=phase_spread(np.array([.99,.01]),np.ones(2),1.)
        self.assertAlmostEqual(pp,.02)
        self.assertAlmostEqual(rms,.01)
        self.assertIsNone(phase_spread(np.arange(100)/100,np.ones(100),1.))

    def test_eye_weighted_levels_noise_and_jitter_resolution(self):
        h=np.zeros((6,10));h[0,5]=1;h[1,5]=3;h[4,5]=3;h[5,5]=1
        h[3,0]=1;h[3,-1]=3
        m=eye_characteristics(h,np.arange(11.)*1e-9,np.arange(-3.,4.),5.5e-9,0,10e-9)
        self.assertEqual(m["eye_level_zero_v"],-1.75)
        self.assertEqual(m["eye_level_one_v"],1.75)
        self.assertAlmostEqual(m["eye_noise_zero_rms_v"],np.sqrt(.1875))
        self.assertAlmostEqual(m["eye_q_factor"],3.5/(2*np.sqrt(.1875)))
        self.assertIsNone(m["eye_hist_jitter_pp_s"])
        self.assertIsNone(m["eye_hist_jitter_rms_s"])
        self.assertIn("Rezolutie X insuficienta",m["eye_timing_status"])
        self.assertAlmostEqual(m["eye_bin_time_s"]/1e-9,1.)

    def test_eye_missing_rails_or_wrong_ui_is_not_fabricated(self):
        h=np.zeros((4,10));h[0,:]=1
        m=eye_characteristics(h,np.arange(11.),np.arange(-2.,3.),5.,0,1.)
        self.assertNotIn("eye_q_factor",m)
        self.assertNotIn("eye_hist_jitter_pp_s",m)
        self.assertNotIn("duration_s",m)

    def test_dc_capture_metadata_without_false_jitter(self):
        d=SignalData("DC","","waveform",np.arange(10.)*1e-9,np.ones(10),np.ones(10))
        m=waveform_characteristics(d)
        self.assertEqual(m["rms_v"],1.)
        self.assertEqual(m["ac_rms_v"],0.)
        self.assertEqual(m["time_high_percent"],100.)
        self.assertAlmostEqual(m["duration_s"]/1e-9,9.)
        self.assertNotIn("period_jitter_pp_s",m)

    def test_zero_noise_does_not_report_infinite_q(self):
        h=np.zeros((4,5));h[0,:]=1;h[3,:]=1
        m=eye_characteristics(h,np.arange(6.),np.arange(-2.,3.),2.5,0)
        self.assertIsNone(m["eye_q_factor"])

    def test_single_period_is_insufficient_for_jitter_spread(self):
        m=waveform_characteristics(edges_wave(np.array([1.,1.5,2.,2.5])*1e-9))
        self.assertIn("period_median_s",m)
        self.assertNotIn("period_jitter_pp_s",m)


if __name__=="__main__":unittest.main()
