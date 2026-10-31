import unittest
import numpy as np
from .diagnose_clock_reference import diagnostic_local_phase

class DiagnosticClockTests(unittest.TestCase):
 def test_tracks_slow_phase_drift_without_changing_samples(self):
  ui=1e-9;t=np.arange(0,2e-6,ui/40)
  wander=.25*ui*np.sin(2*np.pi*t/500e-9)
  v=np.tanh(5*np.sin(np.pi*(t-wander)/ui))
  before=t.copy();original_v=v.copy()
  phase,info=diagnostic_local_phase(t,v,ui)
  self.assertEqual(len(phase),len(t));self.assertTrue(np.all((phase>=0)&(phase<ui)))
  np.testing.assert_array_equal(t,before);np.testing.assert_array_equal(v,original_v)
  self.assertGreater(info['median_local_concentration'],.8)
 def test_rejects_waveform_without_enough_edges(self):
  t=np.arange(200)*1e-11
  with self.assertRaises(ValueError):diagnostic_local_phase(t,np.zeros(200),1e-9)
