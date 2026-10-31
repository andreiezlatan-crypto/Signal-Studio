import unittest
from unittest.mock import patch
import numpy as np
from signalstudio.eye_probability import fit_eye_probability,probability_gain,classified_rgba
from signalstudio.analysis_core import SignalData
from signalstudio.eye_clarity import presentation_grid

class ProbabilityTests(unittest.TestCase):
 def signal(self):
  y=np.linspace(-1,1,256)[:,None];x=np.linspace(0,2*np.pi,48)[None,:]
  h=(2+35*np.exp(-.5*((y-.35-.08*np.sin(x))/.04)**2)+35*np.exp(-.5*((y+.35+.08*np.sin(x))/.04)**2)).astype(np.float32)
  return h
 def test_separates_known_dense_bands_from_uniform_background(self):
  h=self.signal();before=h.copy();p,info=fit_eye_probability(h,4.5)
  self.assertTrue(info['supported']);self.assertFalse(info['calibrated'])
  self.assertEqual(p.shape,h.shape);self.assertTrue(np.isfinite(p).all())
  self.assertGreater(np.mean(p[h>20]),.5)
  self.assertLess(np.mean(p[abs(np.linspace(-1,1,256))<.1]),.2)
  np.testing.assert_array_equal(h,before)
 def test_unsupported_is_preserved_not_invented(self):
  for h in (np.zeros((40,20),dtype=np.float32),np.ones((40,20),dtype=np.float32)*5):
   p,info=fit_eye_probability(h);self.assertFalse(info['supported'])
   np.testing.assert_array_equal(p,-np.ones(h.shape))
   np.testing.assert_array_equal(probability_gain(p,action='Ascunde'),np.ones(h.shape))
 def test_population_scale_does_not_change_classification(self):
  h=self.signal();p,_=fit_eye_probability(h);q,_=fit_eye_probability(h*.0001)
  np.testing.assert_allclose(p,q,atol=2e-5)
 def test_visibility_controls_and_unknown_map(self):
  p=np.array([[-1.,0.,.3,.7,1.]])
  gain=probability_gain(p,threshold=.5,background_opacity=.02)
  self.assertEqual(gain[0,0],1);self.assertAlmostEqual(gain[0,1],.02,places=6)
  np.testing.assert_array_equal(probability_gain(p,threshold=.5,action='Ascunde'),[[1,0,0,1,1]])
  rgba=np.ones((1,5,4),dtype=np.float32);before=rgba.copy()
  original=classified_rgba(rgba,p,dict(action='Original',threshold=.5,opacity=0))
  np.testing.assert_array_equal(original,rgba)
  diagnostic=classified_rgba(rgba,p,dict(action='Harta clasificarii',threshold=.5,opacity=0))
  np.testing.assert_allclose(diagnostic[0,0,:3],.45)
  np.testing.assert_array_equal(rgba,before)
 def test_mask_changes_do_not_refit_or_change_native_counts(self):
  h=self.signal();g=dict(hist=h,xe=np.arange(h.shape[1]+1),ye=np.arange(h.shape[0]+1))
  data=SignalData('test','','eye',np.arange(2),np.arange(2),np.ones(2),eye_cleanup=True,eye_publication_quality=True,eye_cleanup_mode='Model semnal/fundal')
  with patch('signalstudio.eye_probability.fit_eye_probability',wraps=fit_eye_probability) as fit:
   a=presentation_grid(data,g);self.assertEqual(fit.call_count,1)
   np.testing.assert_array_equal(a['hist'],h)
   probability=a['signal_probability'];data.eye_signal_threshold=.7;data.eye_noise_action='Ascunde'
   b=presentation_grid(data,g);self.assertEqual(fit.call_count,1)
   self.assertIs(b['signal_probability'],probability)
   np.testing.assert_array_equal(b['hist'],h)
   data.eye_model_band_percent=3.;presentation_grid(data,g);self.assertEqual(fit.call_count,2)
 def test_resampled_classifier_mask_matches_display_shape(self):
  from signalstudio.eye_clarity import clarity_grid
  h=self.signal();g=dict(hist=h,xe=np.arange(h.shape[1]+1),ye=np.arange(h.shape[0]+1))
  out=clarity_grid(g,50,2,'Model semnal/fundal')
  self.assertEqual(out['signal_probability'].shape,out['hist'].shape)
  self.assertGreaterEqual(out['classification_info']['above_threshold_population_fraction'],0)
  self.assertLessEqual(out['classification_info']['above_threshold_population_fraction'],1)
 def test_invalid_parameters(self):
  for band in (0,20,np.nan):
   with self.assertRaises(ValueError):fit_eye_probability(self.signal(),band)
  with self.assertRaises(ValueError):probability_gain(np.ones((2,2)),threshold=1)

if __name__=='__main__':unittest.main()
