import unittest
import numpy as np
from signalstudio.eye_continuous import DistributionSampler

class ContinuousTests(unittest.TestCase):
    def test_mass_input_and_empty_columns(self):
        h=np.zeros((64,12),np.float32)
        h[15:19,:]=10;h[43:47,:]=20;h[:,5:7]=0
        original=h.copy();sample=DistributionSampler(h)
        out,bounds=sample(h,(0,12,0,64),(0,12,0,64),(720,256))
        np.testing.assert_array_equal(h,original)
        np.testing.assert_array_equal(out[:,300:420],0)
        np.testing.assert_allclose(out.sum(axis=0)[30:270]*64/256,120,rtol=.02)
        self.assertTrue(np.isfinite(out).all())
        self.assertGreaterEqual(out.min(),0)
    def test_partial_voltage_does_not_create_edge_rails(self):
        h=np.zeros((64,8),np.float32);h[2:6]=10;h[58:62]=10
        out,_=DistributionSampler(h)(h,(0,8,0,64),(0,8,20,40),(800,200))
        self.assertLess(out.max(),1e-5)
    def test_shift_invariance(self):
        h=np.arange(80,dtype=np.float32).reshape(10,8)
        a=DistributionSampler(h)(h,(0,8,0,10),(0,8,0,10),(200,100))[0]
        b=DistributionSampler(h)(h,(5,13,-3,7),(5,13,-3,7),(200,100))[0]
        np.testing.assert_allclose(a,b,rtol=1e-5,atol=1e-5)

    def test_integrates_native_bins_without_quantile_grain(self):
        from unittest.mock import patch
        h=np.zeros((16,8),np.float32);h[3]=3;h[12]=997
        with patch('signalstudio.eye_continuous.gaussian_filter',side_effect=lambda a,*args,**kwargs:a):
            for height in (160,800,1600):
                out,_=DistributionSampler(h)(h,(0,8,0,16),(0,8,0,16),(320,height))
                # Identical native columns must reproduce their bin integrals
                # even when a low-probability bin is magnified many times.
                integrated=out[:,160].reshape(16,height//16).mean(axis=1)
                np.testing.assert_allclose(integrated,h[:,0],atol=1e-4)
                np.testing.assert_array_equal(out[height//4:height//2],0)

    def test_softness_reduces_grain_without_changing_population(self):
        h=np.zeros((64,8),np.float32);h[12::3]=30;h[13::3]=5
        a=DistributionSampler(h,0)(h,(0,8,0,64),(0,8,0,64),(480,512))[0]
        b=DistributionSampler(h,2)(h,(0,8,0,64),(0,8,0,64),(480,512))[0]
        self.assertLess(np.abs(np.diff(b,axis=0)).sum(),np.abs(np.diff(a,axis=0)).sum())
        np.testing.assert_allclose(a.sum(),b.sum(),rtol=1e-6)
