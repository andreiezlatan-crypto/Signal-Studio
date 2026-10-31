import unittest
import numpy as np
from signalstudio.eye_tone import density_rgba,attach
from signalstudio.analysis_core import SignalData,unit_weights
from signalstudio.eye_appearance import snapshot,apply

class ToneTests(unittest.TestCase):
 def test_rare_density_is_faded_without_changing_source(self):
  h=np.array([[0,.5,1,2,3,8,20,50,100]],dtype=np.float32);original=h.copy()
  rgba=density_rgba(h,100,dict(floor=.02,gamma=.7,exposure=1,preserve=False))
  np.testing.assert_array_equal(h,original)
  np.testing.assert_array_equal(rgba[0,:4,3],0)
  self.assertTrue(np.all(np.diff(rgba[0,:,3])>=0))
  self.assertEqual(rgba[0,-1,3],1)
  self.assertTrue(np.isfinite(rgba).all())
 def test_exposure_and_population_scaling(self):
  h=np.arange(100,dtype=np.float32).reshape(10,10);settings=dict(floor=.02,gamma=.7,exposure=.8)
  a=density_rgba(h,100,settings)
  b=density_rgba(h*100,10000,settings)
  np.testing.assert_allclose(a,b,atol=1e-6)
  # Tone calibration never depends on the visible crop.
  np.testing.assert_array_equal(a[2:5,4:8],density_rgba(h[2:5,4:8],100,settings))
 def test_colour_channels_and_snapshot(self):
  h=np.array([[1,5,20,100]],np.float32);settings=dict(floor=.02,gamma=.7,exposure=1)
  a=density_rgba(h,100,settings,color='#ff8800');b=density_rgba(h,100,settings,color='#0088ff')
  np.testing.assert_array_equal(a[...,3],b[...,3]);self.assertFalse(np.array_equal(a[...,:3],b[...,:3]))
  d=SignalData('x','','eye',np.arange(2),np.arange(2),unit_weights(2));d.eye_tone_enabled=True
  other=SignalData('y','','eye',d.t,d.v,d.w);apply(other,snapshot(d))
  self.assertTrue(other.eye_tone_enabled);self.assertEqual(other.eye_tone_gamma,.7)
  g=dict(hist=h);attached=attach(d,g);self.assertNotIn('tone_settings',g);self.assertIs(attached['hist'],h)

 def test_preserved_transition_below_floor_is_not_erased(self):
  h=np.array([[0,.1,.5,1,2,8,20,100]],np.float32)
  settings=dict(floor=.02,gamma=.7,exposure=1,preserve=True)
  a=density_rgba(h,100,settings)
  self.assertEqual(a[0,0,3],0)
  self.assertTrue(np.all(a[0,1:,3]>0))
  self.assertGreater(a[0,3,3],.5)
  b=density_rgba(h,100,dict(settings,exposure=.4))
  np.testing.assert_array_equal(a[...,3],b[...,3])
  c=density_rgba(h,100,dict(settings,preserve=False))
  self.assertEqual(c[0,3,3],0)
