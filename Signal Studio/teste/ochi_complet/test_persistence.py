import unittest
import numpy as np
from signalstudio.eye_persistence import persistence_segments

class PersistenceTests(unittest.TestCase):
 def test_fixed_middle_window_and_no_source_changes(self):
  t=np.arange(10001)*.1e-9;original=t.copy()
  mask,info=persistence_segments(t,256,50)
  self.assertTrue(info['applied']);self.assertGreaterEqual(info['start_s'],372e-9-1e-15)
  self.assertLessEqual(info['stop_s'],628e-9+1e-15)
  self.assertAlmostEqual((info['start_s']+info['stop_s'])/2,500e-9,delta=.11e-9)
  self.assertTrue(np.all(np.diff(np.flatnonzero(mask))==1))
  np.testing.assert_array_equal(t,original)
 def test_full_and_position_endpoints(self):
  t=np.arange(1001)*1e-9
  for width in (0,2000):
   mask,info=persistence_segments(t,width,0);self.assertTrue(mask.all());self.assertFalse(info['applied'])
  _,first=persistence_segments(t,100,0);_,last=persistence_segments(t,100,100)
  self.assertEqual(first['start_s'],t[0]);self.assertEqual(last['stop_s'],t[-1])
 def test_rejects_interval_smaller_than_sampling(self):
  with self.assertRaises(ValueError):persistence_segments(np.arange(10)*1e-9,.01)
