import unittest
import numpy as np
from signalstudio.eye_directions import transition_segments
from signalstudio.eye_trace_display import build_trace_display

class DirectionTests(unittest.TestCase):
 def test_selects_actual_slope_and_keeps_sources(self):
  ui=1e-9;t=np.arange(0,20e-9,ui/50);v=np.tanh(4*np.sin(np.pi*t/ui));before=v.copy()
  falling,info=transition_segments(t,v,ui,'falling');rising,_=transition_segments(t,v,ui,'rising')
  self.assertGreater(info['falling_edges'],5);self.assertTrue(falling.any() and rising.any())
  self.assertTrue(np.all(np.diff(v)[falling]<0));self.assertTrue(np.all(np.diff(v)[rising]>0))
  self.assertFalse(np.any(falling&rising));np.testing.assert_array_equal(v,before)
 def test_masked_raster_does_not_join_removed_segments(self):
  t=np.arange(6)*.1e-9;v=np.array([-1,-.5,.5,-.5,.5,1])
  opts=dict(ui_ps=1000,window_uis=1,origin_ps=0,time_min_ps=0,eye_center_ps=500,width=256,height=128)
  full=build_trace_display(t,v,**opts)
  mask=np.array([0,0,1,0,0],bool);part=build_trace_display(t,v,segment_mask=mask,**opts)
  self.assertAlmostEqual(float(part['hist'].sum()),1.,places=5)
  columns=np.flatnonzero(part['hist'].sum(axis=0))
  self.assertGreaterEqual(columns.min(),51);self.assertLess(columns.max(),77)
  self.assertTrue(np.all(part['hist']<=full['hist']+1e-6))
 def test_dc_has_no_invented_transitions(self):
  mask,info=transition_segments(np.arange(100)*1e-11,np.ones(100),1e-9)
  self.assertFalse(mask.any());self.assertEqual(info['selected_pairs'],0)
