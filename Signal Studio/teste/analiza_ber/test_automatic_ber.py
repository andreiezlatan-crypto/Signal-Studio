import unittest
import numpy as np
from signalstudio.observed_bathtub import automatic_reference
from signalstudio.jitter_ber import fit_dual_dirac,estimate_eye_grid


class AutomaticBERTests(unittest.TestCase):
    def setUp(self):
        self.xe=np.linspace(-1.6e-9,1.6e-9,641);self.ye=np.linspace(-1,1,201)
        x=(self.xe[:-1]+self.xe[1:])/2;y=(self.ye[:-1]+self.ye[1:])/2
        horizontal=np.exp(-.5*((x+1e-9)/80e-12)**2)+np.exp(-.5*((x-1e-9)/80e-12)**2)
        rails=np.exp(-.5*((y-.7)/.04)**2)+np.exp(-.5*((y+.7)/.04)**2)
        self.h=30*rails[:,None]+horizontal[None,:]*np.exp(-.5*(y[:,None]/.2)**2)*100

    def test_wrong_ui_detected_without_changing_source(self):
        raw=self.h.copy();ref=automatic_reference(self.h,self.xe,self.ye,hint_ui_s=400e-12,hint_center_s=0)
        self.assertFalse(ref['confirmed_ui']);self.assertAlmostEqual(ref['ui_s']/2e-9,1,delta=.02)
        self.assertLess(abs(ref['threshold_v']),.05);np.testing.assert_array_equal(raw,self.h)
        fit=estimate_eye_grid(self.h,self.xe,self.ye,ref)
        self.assertIsNone(fit['crossings']);self.assertEqual(fit['source'],'eye occupancy proxy')
        self.assertAlmostEqual(fit['rj_rms_s']/80e-12,1,delta=.1)

    def test_consistent_ui_retained(self):
        ref=automatic_reference(self.h,self.xe,self.ye,hint_ui_s=2e-9,hint_center_s=0)
        self.assertTrue(ref['confirmed_ui']);self.assertEqual(ref['ui_s'],2e-9)

    def test_weighted_known_model_and_scale_invariance(self):
        x=np.linspace(-25e-12,25e-12,1001)
        w=np.exp(-.5*((x-10e-12)/2e-12)**2)+np.exp(-.5*((x+10e-12)/2e-12)**2)
        a=fit_dual_dirac(x,w);b=fit_dual_dirac(x,w*100)
        self.assertAlmostEqual(a['rj_rms_s']/2e-12,1,delta=.025)
        self.assertAlmostEqual(a['dj_delta_delta_s']/20e-12,1,delta=.025)
        self.assertAlmostEqual(a['rj_rms_s']/b['rj_rms_s'],1,places=6)
        self.assertIsNone(a['crossings'])

    def test_no_fake_reference_for_empty_data(self):
        with self.assertRaises(ValueError):automatic_reference(np.zeros_like(self.h),self.xe,self.ye,hint_ui_s=400e-12,hint_center_s=0)


if __name__=='__main__':unittest.main()
