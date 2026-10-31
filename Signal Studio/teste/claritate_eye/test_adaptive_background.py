"""Adaptive density separation: preserves coordinates and original population."""
import unittest
import numpy as np
from signalstudio.eye_adaptive import column_threshold,adaptive_background
from signalstudio.eye_clarity import clarity_grid

class AdaptiveBackgroundTests(unittest.TestCase):
 def data(self):
  rng=np.random.default_rng(27)
  rows,cols=1024,128;y=np.arange(rows)[:,None];x=np.arange(cols)[None,:]
  centre=500+70*np.sin(x*.08)
  raw=(2+rng.random((rows,cols))*2+12*np.exp(-.5*((y-centre)/8)**2)).astype(np.float32)
  return raw,centre[0]
 def test_no_split_fabricated_for_flat_or_empty(self):
  self.assertEqual(column_threshold(np.zeros(100)),0)
  self.assertEqual(column_threshold(np.ones(100)*5),0)
  out=adaptive_background(np.ones((100,100),dtype=np.float32)*5,85,40)
  np.testing.assert_allclose(out,5)
 def test_foreground_and_background(self):
  raw,centres=self.data();original=raw.copy();out=adaptive_background(raw,85,40)
  self.assertLess(np.median(out[100:300]),np.median(raw[100:300])*.7)
  self.assertTrue(np.all(out[np.round(centres).astype(int),np.arange(raw.shape[1])]>5))
  np.testing.assert_allclose(np.argmax(out,axis=0),centres,atol=2)
  self.assertTrue(np.isfinite(out).all());self.assertGreaterEqual(out.min(),0)
  np.testing.assert_array_equal(raw,original)
 def test_count_scale_equivariance_and_threshold_monotonicity(self):
  raw,_=self.data();a=adaptive_background(raw,85,40);b=adaptive_background(raw*7,85,40)
  np.testing.assert_allclose(b,a*7,rtol=2e-5,atol=2e-5)
  self.assertTrue(np.all(adaptive_background(raw,85,55)<=a+1e-5))
 def test_grid_extents_and_flags(self):
  raw,_=self.data();g=dict(hist=raw,xe=np.linspace(-2,3,129),ye=np.linspace(-1,1,1025))
  out=clarity_grid(g,85,2,'Fundal adaptiv',40)
  self.assertTrue(out['adaptive_background'] and out['clean_contour'])
  for k in ('xe','ye'):np.testing.assert_equal(out[k][[0,-1]],g[k][[0,-1]])
  self.assertLessEqual(out['hist'].size,2_100_000)

if __name__=='__main__':unittest.main()
