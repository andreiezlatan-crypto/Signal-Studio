import unittest
import numpy as np
from signalstudio.eye_tone import BAND_CENTERS, BAND_FIELDS, band_visibility, density_rgba
from signalstudio.analysis_core import SignalData, unit_weights
from signalstudio.eye_appearance import apply, snapshot


class DensityBandTests(unittest.TestCase):
    def test_knots_and_continuous_envelope(self):
        levels=[0,.2,.5,.7,1]
        np.testing.assert_allclose(band_visibility(BAND_CENTERS,levels),levels)
        profile=band_visibility(np.linspace(0,1,10001),levels)
        self.assertTrue(np.all(np.diff(profile)>=0));self.assertLess(np.max(np.diff(profile)),.001)
        self.assertEqual(profile.dtype,np.float32)

    def test_identity_hide_and_original_colours(self):
        h=np.linspace(0,100,1001,dtype=np.float32).reshape(7,143);raw=h.copy()
        settings=dict(floor=.02,gamma=.7,exposure=1,preserve=True)
        original=density_rgba(h,100,settings)
        np.testing.assert_array_equal(original,density_rgba(h,100,dict(settings,band_opacities=[1]*5)))
        faded=density_rgba(h,100,dict(settings,band_opacities=[0,.2,.5,.8,1]))
        np.testing.assert_array_equal(faded[...,:3],original[...,:3])
        self.assertTrue(np.all(faded[...,3]<=original[...,3]))
        hidden=density_rgba(h,100,dict(settings,band_opacities=[0]*5))
        self.assertTrue(np.all(hidden[...,3]==0));np.testing.assert_array_equal(h,raw)

    def test_population_scaling_and_single_colour_overlay(self):
        h=np.array([[0,.1,1,10,100]],np.float32)
        settings=dict(floor=.02,gamma=.7,exposure=1,preserve=True,band_opacities=[0,.1,.7,.9,1])
        a=density_rgba(h,100,settings,color='#ff8800')
        b=density_rgba(h*10,1000,settings,color='#0088ff')
        np.testing.assert_allclose(a[...,3],b[...,3],atol=1e-7)

    def test_snapshot_limits_and_old_defaults(self):
        d=SignalData('x','','eye',np.arange(2),np.arange(2),unit_weights(2))
        self.assertTrue(all(getattr(d,key)==100 for key in BAND_FIELDS))
        apply(d,dict(zip(BAND_FIELDS,[-2,23,50,101,float('nan')])) )
        self.assertEqual([getattr(d,key) for key in BAND_FIELDS],[0,23,50,100,100])
        other=SignalData('y','','eye',d.t,d.v,d.w);apply(other,snapshot(d))
        self.assertEqual(snapshot(d),snapshot(other))

    def test_chunk_boundary_and_bad_settings(self):
        x=np.linspace(0,1,600000).reshape(600,1000)
        levels=[1,0,.5,.2,1]
        np.testing.assert_allclose(band_visibility(x,levels),np.interp(x,BAND_CENTERS,levels),atol=3e-8)
        for bad in ([],[0,1],[0,0,0,0,float('nan')]):
            with self.assertRaises(ValueError):band_visibility(x,bad)
