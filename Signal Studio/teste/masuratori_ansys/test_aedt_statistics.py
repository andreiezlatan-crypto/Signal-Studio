"""Analytical fixtures for the published NRZ formulas, independent of screenshots."""
import unittest
import numpy as np
from signalstudio.signal_characteristics import eye_characteristics, eye_transition_times

class AEDTStatisticsTests(unittest.TestCase):
    def test_window_uses_neighbours_and_partial_bins_not_only_center(self):
        h=np.zeros((4,10));h[0,:]=1;h[3,:]=1
        h[:,5]=[0,1,1,0]
        # 40-60% of UI=10 at center=5 is [4,6]: two full columns.
        m=eye_characteristics(h,np.arange(11.),np.arange(-2.,3.),5.,0.,10.)
        self.assertAlmostEqual(m['eye_level_zero_v'],-1.)
        self.assertAlmostEqual(m['eye_level_one_v'],1.)
        self.assertAlmostEqual(m['eye_height_3sigma_v'],-1.)
        self.assertAlmostEqual(m['eye_opening_factor'],.5)
        self.assertAlmostEqual(m['eye_q_factor'],2.)
        self.assertAlmostEqual(m['eye_window_population'],4.)
        # [4.5,6.5] weights columns 4,5,6 by .5,1,.5; same statistics.
        shifted=eye_characteristics(h,np.arange(11.),np.arange(-2.,3.),5.5,0.,10.)
        self.assertAlmostEqual(shifted['eye_level_zero_v'],-1.)
        self.assertAlmostEqual(shifted['eye_height_3sigma_v'],-1.)

    def test_incomplete_window_does_not_claim_full_window_statistics(self):
        h=np.ones((4,10));m=eye_characteristics(h,np.arange(11.),np.arange(5.),.2,2.,10.)
        self.assertNotIn('eye_height_3sigma_v',m)
        self.assertEqual(m['eye_window_population'],0.)

    def test_two_ui_separate_crossings_without_counting_ui_as_jitter(self):
        h=np.zeros((4,20));h[0,:]=1;h[-1,:]=1
        h[2,[3,6,13,16]]=[1,3,1,3]
        m=eye_characteristics(h,np.arange(21.)*.1,np.arange(-2.,3.),1.,0.,1.)
        sigma=np.sqrt(.016875)
        self.assertAlmostEqual(m['eye_hist_jitter_pp_s'],.3)
        self.assertAlmostEqual(m['eye_hist_jitter_rms_s'],sigma)
        self.assertAlmostEqual(m['eye_width_3sigma_s'],1-6*sigma)
        self.assertIsNone(m['eye_rise_20_80_s'])
        # Translation leaves physical measurements unchanged.
        translated=eye_characteristics(h,np.arange(21.)*.1+123,np.arange(-2.,3.),124.,0.,1.)
        self.assertAlmostEqual(translated['eye_width_3sigma_s'],m['eye_width_3sigma_s'])

    def test_underresolved_grid_does_not_claim_almost_zero_jitter(self):
        h=np.zeros((4,20));h[2,[5,15]]=100
        m=eye_characteristics(h,np.arange(21.)*.1,np.arange(-2.,3.),1.,0.,1.)
        self.assertIsNone(m['eye_hist_jitter_rms_s'])
        self.assertIsNone(m['eye_width_3sigma_s'])
        self.assertIn('Rezolutie X insuficienta',m['eye_timing_status'])

    def test_missing_crossing_is_not_extrapolated_from_two_ui(self):
        h=np.zeros((4,20));h[2,5]=10
        m=eye_characteristics(h,np.arange(21.)*.1,np.arange(-2.,3.),1.,0.,1.)
        self.assertNotIn('eye_width_3sigma_s',m)

    def test_chronological_twenty_eighty_not_ten_ninety(self):
        t=np.array([0.,1.,2.,3.]);v=np.array([0.,0.,1.,0.])
        m=eye_transition_times(t,v,0.,1.,2.)
        self.assertAlmostEqual(m['eye_rise_20_80_s'],.6)
        self.assertAlmostEqual(m['eye_fall_80_20_s'],.6)

if __name__=='__main__':unittest.main()
