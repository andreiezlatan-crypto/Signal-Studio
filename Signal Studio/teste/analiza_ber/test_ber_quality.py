"""Tail diagnostics on known Gaussian, asymmetric, bounded and sparse profiles."""
import unittest
import numpy as np
from scipy.special import log_ndtr
from signalstudio.ber_quality import analyze_quality,extrapolated_bathtub,target_measurements


def data(sigmas=(80e-12,130e-12),uniform=False):
    xe=np.linspace(-1.8e-9,1.8e-9,1801);ye=np.linspace(-1,1,81)
    x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
    if uniform:
        profile=((abs(x+1e-9)<.25e-9)|(abs(x-1e-9)<.25e-9)).astype(float)
    else:profile=np.exp(-.5*((x+1e-9)/sigmas[0])**2)+np.exp(-.5*((x-1e-9)/sigmas[1])**2)
    return np.exp(-.5*(y[:,None]/.3)**2)*profile[None,:],xe,ye


def analyze(h,xe,ye):return analyze_quality(h,xe,ye,center_s=0,ui_s=2e-9,threshold_v=0,band_rows=5)


class QualityTests(unittest.TestCase):
    def test_independent_asymmetric_widths(self):
        h,x,y=data();q=analyze(h,x,y)
        self.assertTrue(q['tail_extrapolation_accepted'],q['quality_status'])
        for name,sigma in [('left',80e-12),('right',130e-12)]:
            self.assertAlmostEqual(q['sides'][name]['tail_fit']['sigma_s']/sigma,1,delta=.01)
        t=np.array([-.4e-9,0,.4e-9]);model=extrapolated_bathtub(q,t)
        expected=(np.log(.5)+np.logaddexp(log_ndtr((-1e-9-t)/80e-12),log_ndtr((t-1e-9)/130e-12)))/np.log(10)
        np.testing.assert_allclose(model['total'],expected,atol=.03)

    def test_target_roots_and_optimum(self):
        h,x,y=data();q=analyze(h,x,y);m=target_measurements(q,-12)
        self.assertGreater(m['opening_at_target_s'],0)
        self.assertLess(m['sampling_time_s'],0)  # More margin for the wider right tail.
        self.assertLess(m['minimum_log10_ber'],-12)
        for t in (m['left_target_time_s'],m['right_target_time_s']):
            self.assertAlmostEqual(float(extrapolated_bathtub(q,t)['total']),-12,places=7)

    def test_scale_invariance_and_no_fake_confidence(self):
        h,x,y=data();before=h.copy();a=analyze(h,x,y);b=analyze(h*1e6,x,y)
        self.assertIsNone(a['independent_bit_count']);self.assertIsNone(a['confidence_interval'])
        for side in ('left','right'):
            self.assertAlmostEqual(a['sides'][side]['tail_fit']['sigma_s']/b['sides'][side]['tail_fit']['sigma_s'],1,places=7)
        np.testing.assert_array_equal(h,before)

    def test_bounded_uniform_not_extrapolated_as_gaussian(self):
        h,x,y=data(uniform=True);q=analyze(h,x,y)
        self.assertFalse(q['tail_extrapolation_accepted'])
        with self.assertRaises(ValueError):extrapolated_bathtub(q,[0])

    def test_double_gaussian_not_mislabeled_single_gaussian_tail(self):
        h,x,y=data();xx=(x[:-1]+x[1:])/2;yy=(y[:-1]+y[1:])/2
        profile=sum(np.exp(-.5*((xx-m)/20e-12)**2) for m in (-1.1e-9,-.9e-9,.9e-9,1.1e-9))
        q=analyze(np.exp(-.5*(yy[:,None]/.3)**2)*profile,x,y)
        self.assertFalse(q['tail_extrapolation_accepted'])

    def test_sparse_native_bins_not_manufactured(self):
        h,x,y=data();h[:,np.arange(h.shape[1])%20!=0]=0;q=analyze(h,x,y)
        self.assertFalse(q['tail_extrapolation_accepted'])
        self.assertTrue(all(not v['tail_fit']['accepted'] for v in q['sides'].values()))


if __name__=='__main__':unittest.main()
