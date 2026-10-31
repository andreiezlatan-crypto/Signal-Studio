import unittest
import numpy as np
from signalstudio.analysis_core import clock_crossings,crossings

class HysteresisTests(unittest.TestCase):
 def test_clean_edges_keep_original_interpolated_times(self):
  t=np.linspace(0,50e-9,5001);v=np.sin(2*np.pi*t/10e-9)
  raw=crossings(t,v,0.)
  clean=clock_crossings(t,v,0.,.1)
  np.testing.assert_array_equal(clean,raw[:len(clean)])
 def test_chatter_is_not_counted_as_extra_clocks(self):
  t=np.arange(20,dtype=float)
  v=np.array([-1,-1,-.3,-.02,.02,-.02,.04,.4,1,1,1,.3,-.1,-1,-1,-.1,.1,.6,1,1])
  raw=crossings(t,v,0.);clean=clock_crossings(t,v,0.,.1)
  self.assertEqual(len(raw),3);self.assertEqual(len(clean),2)
  self.assertIn(clean[0],raw);self.assertIn(clean[1],raw)
  self.assertEqual(clean[0],raw[1])
 def test_zero_hysteresis_is_legacy_and_does_not_mutate_arrays(self):
  t=np.arange(30,dtype=float);v=np.sin(t);before=v.copy()
  np.testing.assert_array_equal(clock_crossings(t,v,0.,0),crossings(t,v,0.))
  clock_crossings(t,v,0.,.1);np.testing.assert_array_equal(v,before)
 def test_low_amplitude_glitch_is_not_promoted_to_a_clock(self):
  t=np.arange(14,dtype=float);v=np.array([-1,-1,-.05,.05,-.05,-1,-1,-.2,.2,1,1,1,-1,-1])
  clean=clock_crossings(t,v,0.,.1)
  self.assertEqual(len(clean),1);self.assertEqual(clean[0],7.5)
 def test_invalid_fraction_rejected(self):
  for value in (-.1,.5,float('nan')):
   with self.assertRaises(ValueError):clock_crossings(np.arange(3),np.array([-1,1,-1]),0.,value)
