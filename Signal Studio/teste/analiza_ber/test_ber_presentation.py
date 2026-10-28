"""Exploratory visualization must not promote unsupported tails into measurements."""
import unittest
import numpy as np
from signalstudio.observed_bathtub import threshold_bathtub
from signalstudio.ber_quality import analyze_quality
from signalstudio.ber_presentation import bathtub_model,observed_limits
from teste.analiza_ber.test_ber_quality import data


class PresentationTests(unittest.TestCase):
    def run_model(self,h,x,y):
        observed=threshold_bathtub(h,x,y,center_s=0,ui_s=2e-9,threshold_v=0,band_rows=5)
        quality=analyze_quality(h,x,y,center_s=0,ui_s=2e-9,threshold_v=0,band_rows=5)
        model=bathtub_model(h,x,y,observed,quality,np.linspace(-1.6e-9,1.6e-9,1200))
        return observed,quality,model

    def test_supported_model_remains_conditional(self):
        h,x,y=data();o,q,m=self.run_model(h,x,y)
        self.assertTrue(q['tail_extrapolation_accepted']);self.assertTrue(m['diagnostics_supported'])
        self.assertEqual(m['kind'],'conditional_gaussian_tails')

    def test_rejected_diagnostics_remain_rejected_with_preview(self):
        h,x,y=data(uniform=True);raw=h.copy();o,q,m=self.run_model(h,x,y)
        self.assertFalse(q['tail_extrapolation_accepted']);self.assertFalse(m['diagnostics_supported'])
        self.assertEqual(m['kind'],'exploratory_dual_dirac');self.assertIsNone(m['fit']['crossings'])
        self.assertTrue(np.isfinite(m['curves']['total']).all());self.assertIsNone(o['measured_ber'])
        self.assertTrue(np.isnan(o['log10_proxy'][abs(o['time_s'])<.5e-9]).all())
        np.testing.assert_array_equal(h,raw)
        limits=observed_limits(o);self.assertEqual(len(limits),2)
        self.assertLess(limits[0]['time_s'],limits[1]['time_s'])

    def test_unresolved_model_leaves_observed_data_available(self):
        h,x,y=data();h[:]=0;xx=(x[:-1]+x[1:])/2
        for centre in (-1e-9,1e-9):
            idx=np.argmin(abs(xx-centre));h[38:42,idx-1:idx+2]=1
        o,q,m=self.run_model(h,x,y)
        self.assertFalse(m['diagnostics_supported']);self.assertEqual(m['kind'],'unavailable')
        self.assertIsNone(m['curves']);self.assertIsNotNone(m['error'])
        self.assertTrue(np.isfinite(o['log10_proxy']).any())


if __name__=='__main__':unittest.main()
