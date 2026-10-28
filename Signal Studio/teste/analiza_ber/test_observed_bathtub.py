"""Finite threshold-band occupancy: no synthetic ideal eye or invented tails."""
import unittest
import numpy as np
from signalstudio.observed_bathtub import threshold_bathtub,edge_limits


class ObservedBathtubTests(unittest.TestCase):
    def setUp(self):
        self.x=np.linspace(-1.5e-9,1.5e-9,601);self.y=np.linspace(-1,1,21)
        t=(self.x[:-1]+self.x[1:])/2
        # Asymmetric, non-Gaussian measured-like transition populations.
        left=(abs(t+1e-9)<.15e-9).astype(float)*5
        right=np.where(abs(t-1e-9)<.25e-9,np.maximum(0,1-abs(t-1e-9)/.25e-9)*30,0)
        self.h=np.zeros((20,600));self.h[9:12]=np.round(left+right)

    def result(self,**kwargs):
        return threshold_bathtub(self.h,self.x,self.y,center_s=0,ui_s=2e-9,threshold_v=0,**kwargs)

    def test_zero_occupancy_is_missing_not_zero_ber(self):
        result=self.result();self.assertIsNone(result['center_log10_proxy'])
        middle=abs(result['time_s'])<.5e-9
        self.assertTrue(np.isnan(result['log10_proxy'][middle]).all())
        self.assertFalse(result['extrapolation']);self.assertIsNone(result['measured_ber'])

    def test_asymmetry_and_source_preserved(self):
        before=self.h.copy();result=self.result()
        self.assertGreater(result['sides'][1]['sigma_s'],result['sides'][0]['sigma_s'])
        np.testing.assert_array_equal(before,self.h)
        shifted=threshold_bathtub(self.h,self.x+7e-9,self.y+2,center_s=7e-9,ui_s=2e-9,threshold_v=2)
        np.testing.assert_allclose(result['log10_proxy'],shifted['log10_proxy'],equal_nan=True)

    def test_density_and_equal_zoom_scale(self):
        result=self.result();other=self.result(density=1)
        valid=np.isfinite(result['log10_proxy'])
        np.testing.assert_allclose(other['log10_proxy'][valid]-result['log10_proxy'][valid],np.log10(2))
        np.testing.assert_array_equal(np.isnan(other['log10_proxy']),np.isnan(result['log10_proxy']))
        ranges=edge_limits(0,2e-9,result['sides'])
        self.assertAlmostEqual((ranges[0][1]-ranges[0][0])/(ranges[1][1]-ranges[1][0]),1)

    def test_missing_margin_rejected(self):
        self.h[:,:300]=0
        with self.assertRaises(ValueError):self.result()


if __name__=='__main__':unittest.main()
