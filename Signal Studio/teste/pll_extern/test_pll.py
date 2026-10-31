import unittest
import numpy as np
from signalstudio.clock_recovery import recover_external_clock

class PLLTests(unittest.TestCase):
 def test_closed_loop_three_db_bandwidth(self):
  fn=1.5e6;zeta=.707
  bw=fn*np.sqrt(1+2*zeta*zeta+np.sqrt((1+2*zeta*zeta)**2+1))
  t=np.arange(60000)*1e-8
  # Account for bilinear frequency mapping when exciting the digital -3 dB.
  f=np.arctan(np.pi*bw*1e-8)/(np.pi*1e-8)
  jitter=10e-12*np.sin(2*np.pi*f*t)
  edges=t+jitter;original=edges.copy()
  output,info=recover_external_clock(edges,dict(natural_frequency_hz=fn,damping=zeta))
  basis=np.column_stack((np.sin(2*np.pi*f*t[3000:]),np.cos(2*np.pi*f*t[3000:]),np.ones(len(t)-3000),t[3000:]))
  coefficients=np.linalg.lstsq(basis,output[3000:]-t[3000:],rcond=None)[0]
  amplitude=np.hypot(*coefficients[:2])/10e-12
  self.assertAlmostEqual(amplitude,1/np.sqrt(2),delta=.012)
  np.testing.assert_array_equal(edges,original)
  self.assertAlmostEqual(info['bandwidth_3db_hz']/bw,1,places=10)
 def test_type_ii_tracks_a_frequency_step(self):
  intervals=np.r_[np.full(2000,10e-9),np.full(6000,10.002e-9)]
  edges=np.r_[0.,np.cumsum(intervals)]
  output,_=recover_external_clock(edges,dict(natural_frequency_hz=1e6,damping=.707))
  self.assertLess(abs((output-edges)[-1000:]).max(),1e-16)
 def test_raw_identity_and_invalid_reference(self):
  edges=np.arange(100)*1e-8
  raw,info=recover_external_clock(edges);np.testing.assert_array_equal(raw,edges)
  with self.assertRaises(ValueError):recover_external_clock(np.r_[edges[:5],edges[6:]],{})
  with self.assertRaises(ValueError):recover_external_clock(edges,dict(natural_frequency_hz=50e6,damping=.707))
 def test_does_not_use_data_channel(self):
  edges=np.arange(1000)*1e-8+np.sin(np.arange(1000))*.5e-12
  a,info=recover_external_clock(edges,{})
  self.assertTrue(np.all(np.diff(a)>0));self.assertEqual(info['source'],'external clock only')
