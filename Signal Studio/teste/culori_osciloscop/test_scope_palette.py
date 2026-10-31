import unittest
import numpy as np
from matplotlib import colormaps
from signalstudio.eye_tone import density_rgba,SCOPE_PALETTE

class ScopeColoursTests(unittest.TestCase):
 def test_native_rare_transitions_are_not_faded_a_second_time(self):
  h=np.array([[0,1,2,10,100,1000]],np.float32);original=h.copy()
  options=dict(floor=.3,gamma=.7,exposure=1,preserve=True)
  rgba=density_rgba(h,1000,options,cmap=SCOPE_PALETTE,minimum_density=1)
  self.assertEqual(rgba[0,0,3],0)
  np.testing.assert_array_equal(rgba[0,1:,3],1)
  np.testing.assert_array_equal(h,original)
  altered=density_rgba(h,1000,dict(options,gamma=2,exposure=.4),cmap=SCOPE_PALETTE,minimum_density=1)
  np.testing.assert_array_equal(rgba[...,3],altered[...,3])
 def test_palette_orders_violet_cyan_and_red(self):
  palette=colormaps[SCOPE_PALETTE]
  low=palette(0.);middle=palette(.46);high=palette(1.)
  self.assertGreater(low[2],low[1]);self.assertGreater(low[0],low[1])
  self.assertGreater(middle[1],middle[0]);self.assertGreater(middle[2],middle[0])
  self.assertGreater(high[0],high[1]);self.assertGreater(high[0],high[2])
 def test_pixel_boundary_antialias_and_channel_overlay(self):
  h=np.array([[0,.025,.125,.25,1,1000]],np.float32);options=dict(floor=.02,gamma=.7,exposure=1,preserve=True)
  rgba=density_rgba(h,1000,options,cmap=SCOPE_PALETTE,minimum_density=1)
  self.assertTrue(0<rgba[0,1,3]<rgba[0,2,3]<1)
  self.assertEqual(rgba[0,3,3],1)
  mono=density_rgba(h,1000,options,color='#ff8800',minimum_density=1)
  self.assertTrue(0<mono[0,-2,3]<mono[0,-1,3]<1)
