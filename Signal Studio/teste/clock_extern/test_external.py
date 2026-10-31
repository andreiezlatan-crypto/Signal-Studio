import unittest
import numpy as np
from .diagnose_external import external_phase
from signalstudio.analysis_core import SignalData,fold_points,unit_weights

class ExternalClockTests(unittest.TestCase):
 def test_raw_external_phase_matches_existing_algorithm(self):
  clock_t=np.arange(0,100e-9,.01e-9);clock_v=np.sin(2*np.pi*clock_t/10e-9)
  t=clock_t+.001e-9;v=np.cos(t/1e-9)
  c=SignalData('C2','','waveform',clock_t,clock_v,unit_weights(len(clock_t)))
  d=SignalData('C1','','waveform',t,v,unit_weights(len(t)))
  from signalstudio.analysis_core import crossings
  edges=crossings(clock_t,clock_v,0.)
  reference,_,_=fold_points(d,125e-12,c,80,0.)
  phase,keep=external_phase(t,edges,125e-12,80)
  # Circular distance handles equivalent phases near the UI boundary.
  distance=np.remainder(phase-reference+62.5e-12,125e-12)-62.5e-12
  self.assertLess(abs(distance).max(),1e-20)
 def test_conditioning_depends_only_on_external_clock(self):
  edges=np.arange(200)*10e-9+np.sin(np.arange(200)*1.4)*8e-12
  t=np.arange(0,1990e-9,.1e-9);original=edges.copy()
  phase,keep=external_phase(t,edges,125e-12,80,2)
  np.testing.assert_array_equal(edges,original)
  self.assertEqual(len(phase),keep.sum());self.assertTrue(np.all((phase>=0)&(phase<125e-12)))
