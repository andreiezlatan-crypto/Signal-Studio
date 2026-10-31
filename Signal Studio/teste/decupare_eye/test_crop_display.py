"""An exact crop preserves styling and uses verified full-grid filter context."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from signalstudio.analysis_core import load_signal
from signalstudio.eye_appearance import snapshot
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import presentation_grid
from signalstudio.eye_window import crop_eye
from signalstudio.eye_window_context import verified_context
from signalstudio.eye_selective import directional_support

class CropDisplayTests(unittest.TestCase):
 def source(self,folder):
  rng=np.random.default_rng(4);h=rng.poisson(3,(128,96)).astype(np.float32)
  for x in range(96):h[20+x//2,x]+=30
  x=np.arange(96)*10e-12;y=np.arange(128)*.001
  p=Path(folder)/'source.csv';p.write_text('Time_s,Voltage_V,Population\n'+''.join(f'{t:.17g},{v:.17g},{n:.17g}\n' for v,row in zip(y,h) for t,n in zip(x,row)))
  d=load_signal(p,kind='eye');d.color='#abcdef';d.line_width=.75;d.opacity=.6
  d.eye_cleanup=True;d.eye_cleanup_mode='Trase selective';d.eye_background=40;d.eye_cleanup_strength=85
  d.eye_publication_quality=True;d.fine_eye=False;d.eye_heatmap=True
  return d,x
 def test_crop_inherits_display_and_full_filter_context(self):
  with TemporaryDirectory() as folder:
   d,x=self.source(folder);p=Path(folder)/'crop.csv'
   crop_eye(d,p,xmin_s=x[30],xmax_s=x[65]);child=load_signal(p)
   self.assertEqual(snapshot(child),snapshot(d))
   parent_grid=native_grid(d);child_grid=native_grid(child)
   self.assertIsNotNone(verified_context(child,child_grid))
   shown=presentation_grid(d,parent_grid)['hist']
   crop_shown=presentation_grid(child,child_grid)['hist']
   np.testing.assert_array_equal(crop_shown,shown[:,30:65])
   np.testing.assert_allclose(presentation_grid(child,child_grid)['source_exposure'][[500,9500]],np.percentile(shown[shown>0],[5,95]))
   np.testing.assert_array_equal(child_grid['hist'],parent_grid['hist'][:,30:65])
 def test_invalid_parent_is_not_used(self):
  with TemporaryDirectory() as folder:
   d,x=self.source(folder);p=Path(folder)/'crop.csv';crop_eye(d,p,xmin_s=x[20],xmax_s=x[60])
   child=load_signal(p);source=Path(d.path);source.write_text(source.read_text()+'\n')
   self.assertIsNone(verified_context(child,native_grid(child)))
 def test_detector_angles_do_not_depend_on_total_column_count(self):
  rng=np.random.default_rng(2);h=rng.integers(0,30,(128,96)).astype(np.float32)
  full=directional_support(h);cropped=directional_support(h[:,20:70])
  np.testing.assert_array_equal(cropped[:,2:-2],full[:,22:68])

if __name__=='__main__':unittest.main()
