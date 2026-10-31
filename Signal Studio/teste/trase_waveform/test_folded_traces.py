import unittest
import numpy as np
from signalstudio.eye_trace_display import build_folded_trace_display

class FoldedTraceTests(unittest.TestCase):
 def test_periodic_wrap_does_not_draw_diagonal_through_eye(self):
  phase=np.array([.8,.9,.01,.1])*1e-9
  v=np.array([0.,0.,1.,1.]);original=phase.copy()
  g=build_folded_trace_display(phase,v,ui=1e-9,width=256,height=128)
  np.testing.assert_array_equal(phase,original)
  self.assertEqual(g['hist'].shape,(128,256))
  self.assertEqual(float(g['hist'][30:95,80:170].sum()),0.)
  self.assertGreater(g['hist'][30:95].sum(),0.)
 def test_source_gap_not_connected(self):
  p=np.array([.1,.2,.3,.4])*1e-9
  v=np.array([0.,0.,1.,1.]);times=np.array([0.,.1,10.,10.1])*1e-9
  g=build_folded_trace_display(p,v,ui=1e-9,source_times=times,width=256,height=128)
  self.assertEqual(float(g['hist'][30:95].sum()),0.)
 def test_follows_actual_neighbours_not_marginal_quantiles(self):
  p=np.array([.1,.2,.3,.4])*1e-9;v=np.array([0.,.3,.6,1.])
  g=build_folded_trace_display(p,v,ui=1e-9,width=256,height=128)
  y,x=np.nonzero(g['hist']);self.assertGreater(np.corrcoef(x,y)[0,1],.99)
