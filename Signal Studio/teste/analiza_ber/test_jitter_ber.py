"""Dual-Dirac identities and recovery on known distributions (no BER truth claim)."""
import unittest
import numpy as np
from scipy.special import ndtr
from signalstudio.jitter_ber import bathtub_log10,target_budget,fit_dual_dirac,estimate_waveform


class JitterBERTests(unittest.TestCase):
    def test_gaussian_limit_symmetry_and_density(self):
        ui=100e-12;sigma=3e-12;x=np.linspace(-60e-12,60e-12,31)
        result=bathtub_log10(x,ui,sigma,0)
        expected=.5*(ndtr((-ui/2-x)/sigma)+ndtr((-ui/2+x)/sigma))
        np.testing.assert_allclose(result,np.log10(expected),atol=1e-12)
        np.testing.assert_allclose(result,result[::-1],atol=1e-12)
        np.testing.assert_allclose(bathtub_log10(x,ui,sigma,0,1)-result,np.log10(2))

    def test_exact_target_budget(self):
        for rj,dj in [(2e-12,20e-12),(2e-12,0),(20e-12,4e-12)]:
            b=target_budget(rj,dj,-12)
            self.assertAlmostEqual(float(bathtub_log10(0,b['tj_at_target_s'],rj,dj)),-12,places=10)
            self.assertAlmostEqual((b['dj_delta_delta_s']+2*b['rj_budget_each_side_s'])/b['tj_at_target_s'],1,places=12)
            self.assertGreater(target_budget(rj,dj,-18)['tj_at_target_s'],b['tj_at_target_s'])

    def test_recover_known_rj_dj(self):
        rng=np.random.default_rng(123)
        tie=rng.normal(0,2e-12,120000)+rng.choice([-1,1],120000)*10e-12;raw=tie.copy()
        fit=fit_dual_dirac(tie)
        self.assertLess(abs(fit['rj_rms_s']/2e-12-1),.025)
        self.assertLess(abs(fit['dj_delta_delta_s']/20e-12-1),.025)
        np.testing.assert_array_equal(raw,tie)
        shifted=fit_dual_dirac(tie+3e-9)
        self.assertAlmostEqual(fit['rj_rms_s']/shifted['rj_rms_s'],1,places=7)

    def test_pure_rj_not_forced_into_dj(self):
        fit=fit_dual_dirac(np.random.default_rng(42).normal(0,2e-12,100000))
        self.assertLess(abs(fit['rj_rms_s']/2e-12-1),.03)
        self.assertLess(fit['dj_delta_delta_s'],1e-12)
        self.assertTrue(fit['warnings'])

    def test_actual_crossings(self):
        rng=np.random.default_rng(2);ui=200e-12;n=6000
        jitter=rng.normal(0,2e-12,n)+rng.choice([-1,1],n)*10e-12
        crossing=(np.arange(n)+.5)*ui+jitter
        # Exact linear crossings on alternating, non-overlapping edge segments.
        t=np.column_stack((crossing-20e-12,crossing+20e-12)).ravel()
        v=np.column_stack((np.where(np.arange(n)%2==0,-1.,1.),np.where(np.arange(n)%2==0,1.,-1.))).ravel()
        result=estimate_waveform(t,v,ui,0,'linear')
        self.assertEqual(result['crossings'],n)
        self.assertLess(abs(result['rj_rms_s']/2e-12-1),.08)
        self.assertLess(abs(result['dj_delta_delta_s']/20e-12-1),.04)

    def test_repeated_crossings_rejected(self):
        ui=200e-12
        edges=(np.repeat(np.arange(1500),2)+.5)*ui+np.tile([-1e-12,1e-12],1500)
        t=np.column_stack((edges-.1e-12,edges+.1e-12)).ravel();n=len(edges)
        v=np.column_stack((np.where(np.arange(n)%2==0,-1.,1.),np.where(np.arange(n)%2==0,1.,-1.))).ravel()
        with self.assertRaisesRegex(ValueError,'repetate'):estimate_waveform(t,v,ui,0,'linear')

    def test_invalid_or_unresolved(self):
        for params in ((0,0),(-1e-12,2e-12),(1e-12,-1e-12)):
            with self.assertRaises(ValueError):target_budget(*params,-12)
        with self.assertRaises(ValueError):fit_dual_dirac(np.zeros(2000))
        with self.assertRaises(ValueError):fit_dual_dirac(np.arange(500))


if __name__=='__main__':unittest.main()
