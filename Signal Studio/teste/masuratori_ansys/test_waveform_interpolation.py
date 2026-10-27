"""Independent SciPy oracle, analytic crossings, endpoints and bounded shape."""
import unittest
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
from signalstudio.analysis_core import crossings
from signalstudio.waveform_interpolation import WaveformInterpolator
from signalstudio.eye_waveform import measure_waveform_eye, WaveformEyeSource, phase_stats
from .test_waveform_measurements import trace


class LocalPchipTests(unittest.TestCase):
    def test_evaluation_matches_scipy_for_nonuniform_knots_and_endpoints(self):
        rng=np.random.default_rng(381);t=np.cumsum(rng.uniform(.01,.3,300));v=rng.normal(size=300)
        q=np.r_[t,np.linspace(t[0],t[-1],1500)]
        for count in [2,3,300]:
            x=t[:count];y=v[:count];points=q[(q>=x[0])&(q<=x[-1])]
            ours=WaveformInterpolator(x,y,'pchip').evaluate(points)
            expected=PchipInterpolator(x,y,extrapolate=False)(points)
            np.testing.assert_allclose(ours,expected,rtol=2e-12,atol=2e-12)

    def test_roots_match_independent_scipy_solver_without_dropping_boundary_edges(self):
        t=np.array([0.,.1,.4,.9,1.2,1.8,2.]);v=np.array([-1.,1.,.3,-.8,.2,-.5,1.])
        curve=WaveformInterpolator(t,v,'pchip');spline=PchipInterpolator(t,v)
        for level in [-.4,0.,.5]:
            roots=spline.solve(level,extrapolate=False)
            np.testing.assert_allclose(curve.crossings(level,'both'),roots,rtol=0,atol=2e-11)
        self.assertGreater(len(curve.crossings(0.,'both')),0)

    def test_candidate_index_keeps_every_crossing_and_agrees_with_full_search(self):
        t=np.linspace(0,20,3000);v=np.sin(t)+.1*np.sin(7*t)
        for method in ['linear','pchip']:
            full=WaveformInterpolator(t,v,method);indexed=WaveformInterpolator(t,v,method);indexed.prepare_band(-.4,.4)
            for level in [-.4,-.1,.3,.9]:
                for direction in ['rising','falling','both']:
                    np.testing.assert_array_equal(indexed.crossings(level,direction),full.crossings(level,direction))
        np.testing.assert_allclose(full.crossings(.3,'both'),PchipInterpolator(t,v).solve(.3,extrapolate=False),atol=1e-10)

    def test_no_overshoot_and_no_extrapolation(self):
        t=np.arange(8.);v=np.array([0.,0.,1.,1.,.2,.9,.9,0.]);q=np.linspace(0,7,2000)
        result=WaveformInterpolator(t,v,'pchip').evaluate(q)
        idx=np.clip(np.searchsorted(t,q,side='right')-1,0,6)
        self.assertTrue(np.all(result>=np.minimum(v[idx],v[idx+1])-1e-14))
        self.assertTrue(np.all(result<=np.maximum(v[idx],v[idx+1])+1e-14))
        self.assertTrue(np.isnan(WaveformInterpolator(t,v,'pchip').evaluate([-1,8])).all())

    def test_known_smooth_curve_reduces_crossing_error_without_reference_targets(self):
        t=np.array([-2.,-1.2,-.6,-.1,.5,1.1,2.]);v=np.tanh(t);level=.2
        exact=np.arctanh(level)
        linear=WaveformInterpolator(t,v,'linear').crossings(level)[0]
        cubic=WaveformInterpolator(t,v,'pchip').crossings(level)[0]
        self.assertLess(abs(cubic-exact),abs(linear-exact))

    def test_linear_method_is_compatible_and_detects_exact_endpoint(self):
        t=np.array([0.,1.,2.,3.]);v=np.array([0.,.5,1.,0.])
        c=WaveformInterpolator(t,v,'linear')
        for edge in ['rising','falling','both']:
            np.testing.assert_array_equal(c.crossings(.5,edge),crossings(t,v,.5,edge))
        np.testing.assert_allclose(c.evaluate(t),v)

    def test_measurement_cache_includes_interpolation_method_and_manual_parameters(self):
        t,v,_=trace(True);source=WaveformEyeSource(t,v)
        a=source.measure(1.,.5,.5,False,'linear');b=source.measure(1.,.5,.5,False,'pchip')
        self.assertEqual(a['eye_interpolation'],'linear');self.assertEqual(b['eye_interpolation'],'pchip')
        self.assertEqual(len(source.cache),2)
        self.assertAlmostEqual(a['eye_hist_jitter_pp_s'],b['eye_hist_jitter_pp_s'],places=10)
        with self.assertRaises(ValueError):source.measure(1.,.5,.5,False,'spline_unknown')

    def test_interpolation_does_not_mutate_input_or_change_original_voltage_statistics(self):
        t,v,_=trace(True);old_t=t.copy();old_v=v.copy()
        a=measure_waveform_eye(t,v,1.,vref=.5,center=.5,auto=False,interpolation='linear')
        b=measure_waveform_eye(t,v,1.,vref=.5,center=.5,auto=False,interpolation='pchip')
        for key in ['eye_level_zero_v','eye_level_one_v','eye_height_3sigma_v','eye_source_samples']:
            self.assertEqual(a[key],b[key])
        np.testing.assert_array_equal(t,old_t);np.testing.assert_array_equal(v,old_v)

    def test_phase_histogram_center_uses_arithmetic_mean_after_unwrapping(self):
        phases=np.array([-.2]+[.04]*8)
        residual,mean=phase_stats(phases,1.,0.)
        self.assertAlmostEqual(mean,float(phases.mean()),places=14)
        self.assertAlmostEqual(float(residual.mean()),0.,places=14)
        self.assertAlmostEqual(float(np.std(residual)),float(np.std(phases)),places=14)

    def test_valid_bursts_are_not_bent_by_neighbours_across_a_gap(self):
        t=np.array([0.,.1,10.,10.1]);v=np.array([0.,1.,50.,60.])
        c=WaveformInterpolator(t,v,'pchip',max_gap=.5)
        np.testing.assert_allclose(c.evaluate([.025,10.025]),[.25,52.5],atol=1e-10)
        np.testing.assert_array_equal(c.evaluate(t),v)
        with np.errstate(all='raise'):
            self.assertTrue(np.isnan(c.evaluate([np.inf,-np.inf,np.nan])).all())

    def test_unobserved_long_gap_is_not_an_interpolated_edge(self):
        t=np.array([0.,.1,10.,10.1]);v=np.array([0.,0.,1.,1.])
        c=WaveformInterpolator(t,v,'pchip',max_gap=.5)
        self.assertEqual(len(c.crossings(.5)),0)
        self.assertTrue(np.isnan(c.evaluate([1.,5.,9.])).all())

if __name__=='__main__':unittest.main()
