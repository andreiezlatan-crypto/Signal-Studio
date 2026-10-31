"""Selection changes visibility only: no new populations or synthetic paths."""
import unittest
import numpy as np
from signalstudio.eye_selective import selective_traces,directional_support
from signalstudio.eye_clarity import clarity_grid

class SelectiveTests(unittest.TestCase):
 def line(self):
  h=np.zeros((1024,128),dtype=np.float32)
  for x in range(128):h[200+4*x,x]=20
  return h
 def test_original_counts_and_missing_segments(self):
  h=self.line();h[:,50:60]=0;h[900,80]=1000;h.setflags(write=False)
  out=selective_traces(h,85,40)
  self.assertTrue(np.all((out==0)|(out==h)))
  self.assertFalse(np.any(out[h==0]))
  self.assertFalse(np.any(out[:,50:60]));self.assertEqual(out[900,80],0)
  self.assertGreater(np.count_nonzero(out),100)
 def test_flat_and_empty_dont_create_eye(self):
  for value in (0,5):
   h=np.full((64,80),value,dtype=np.float32)
   np.testing.assert_array_equal(selective_traces(h,85,40),h)
 def test_bypass_and_population_scale(self):
  h=self.line();np.testing.assert_array_equal(selective_traces(h,0,40),h)
  np.testing.assert_array_equal(selective_traces(h,85,0),h)
  a=selective_traces(h,85,40);b=selective_traces(h*7,85,40)
  np.testing.assert_allclose(b,a*7)
 def test_background_rejection_without_blur(self):
  rng=np.random.default_rng(2);h=rng.poisson(3,(1024,128)).astype(np.float32)
  for x in range(128):h[200+4*x,x]=30
  original=h.copy();out=selective_traces(h,85,40)
  self.assertLess(np.count_nonzero(out),np.count_nonzero(h)*.8)
  self.assertGreater(np.count_nonzero(out[np.arange(128)*4+200,np.arange(128)]),110)
  self.assertTrue(np.all((out==0)|(out==original)))
  np.testing.assert_array_equal(h,original)
 def test_vertical_edges_are_supported(self):
  h=np.zeros((128,128),dtype=np.float32);h[20:110,60]=20
  out=selective_traces(h,85,40)
  self.assertGreater(np.count_nonzero(out),80)
  self.assertTrue(np.all((out==0)|(out==h)))
 def test_grid_flags_and_coordinates(self):
  h=self.line();g=dict(hist=h,xe=np.linspace(-2,3,129),ye=np.linspace(-1,1,1025))
  out=clarity_grid(g,85,1,'Trase selective',40)
  self.assertTrue(out['selective_traces']);self.assertFalse(out['adaptive_background'])
  for key in ('xe','ye'):np.testing.assert_array_equal(out[key],g[key])
  self.assertEqual(out['hist'].shape,h.shape)

if __name__=='__main__':unittest.main()
