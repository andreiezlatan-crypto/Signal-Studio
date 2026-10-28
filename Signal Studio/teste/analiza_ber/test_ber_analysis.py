import unittest
import math
import numpy as np
from signalstudio.ber_analysis import gaussian_log10_ber, EyeBERModel


def gaussian_eye():
    xe=np.linspace(0,2.5e-9,130);ye=np.linspace(-2,2,802)
    x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
    amplitude=.18+.82*np.sin(np.pi*x/2.5e-9)**2
    h=np.exp(-.5*((y[:,None]-amplitude)/.12)**2)+np.exp(-.5*((y[:,None]+amplitude)/.12)**2)
    h[h<1e-25]=0
    return h*10000,xe,ye


class BERTests(unittest.TestCase):
    def test_known_q_and_priors(self):
        actual=float(gaussian_log10_ber(-1,.2,1,.2,0))
        expected=math.log10(.5*math.erfc(5/math.sqrt(2)))
        self.assertAlmostEqual(actual,expected,places=12)
        threshold=.3;p=.7
        expected=(1-p)*.5*math.erfc((threshold+1)/(.2*math.sqrt(2)))+p*.5*math.erfc((1-threshold)/(.3*math.sqrt(2)))
        self.assertAlmostEqual(float(gaussian_log10_ber(-1,.2,1,.3,threshold,p)),math.log10(expected),places=12)

    def test_no_fake_zero_on_underflow(self):
        value=float(gaussian_log10_ber(-1,.01,1,.01,0))
        self.assertTrue(np.isfinite(value));self.assertLess(value,-2000)

    def test_fit_and_unchanged_histogram(self):
        h,x,y=gaussian_eye();original=h.copy();model=EyeBERModel(h,x,y)
        fit=model.fit(1.25e-9,0,0)
        self.assertAlmostEqual(fit['mu0_v'],-1,places=5)
        self.assertAlmostEqual(fit['sigma0_v'],.12,places=5)
        expected=float(gaussian_log10_ber(-1,.12,1,.12,0))
        self.assertAlmostEqual(float(model.evaluate(fit,0)),expected,places=4)
        np.testing.assert_array_equal(h,original)
        self.assertNotIn('bit_count',fit)

    def test_bathtub_surface_and_unresolved_slices(self):
        h,x,y=gaussian_eye();h[:,12]=0
        model=EyeBERModel(h,x,y);surface=model.surface(start_s=model.x[0],stop_s=model.x[-1],window_s=0,separator_v=0,phases=129,thresholds=81)
        self.assertIsNone(surface['fits'][12]);self.assertTrue(np.isnan(surface['log10_ber'][:,12]).all())
        curve=surface['log10_ber'][40]
        self.assertLess(curve[64],curve[0]-10)
        self.assertAlmostEqual(curve[0],curve[-1],places=12)
        shifted=EyeBERModel(h,x+1e-9,y+3)
        fit=shifted.fit(model.x[64]+1e-9,0,3)
        self.assertAlmostEqual(float(shifted.evaluate(fit,3)),curve[64],places=10)

    def test_insufficient_spread_rejected(self):
        h=np.zeros((10,10));h[2,:]=1;h[7,:]=1
        model=EyeBERModel(h,np.linspace(0,1,11),np.linspace(-1,1,11))
        with self.assertRaises(ValueError):model.fit(.5,0,0)

    def test_invalid_inputs(self):
        for sigma in (0,-1,np.nan):
            with self.assertRaises(ValueError):gaussian_log10_ber(-1,sigma,1,.1,0)
        h,x,y=gaussian_eye()
        with self.assertRaises(ValueError):EyeBERModel(-h,x,y)
        with self.assertRaises(ValueError):EyeBERModel(h,x[::-1],y)
        with self.assertRaises(ValueError):EyeBERModel(h,x,y).fit(10,0,0)


if __name__=='__main__':unittest.main()
