"""Real RX: exact full/cropped presentation, no style loss or clock inference."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_clarity import presentation_grid
from signalstudio.eye_window import crop_eye,suggest_window
from signalstudio.eye_window_context import verified_context
from signalstudio.eye_appearance import snapshot
from signalstudio.signal_studio import Studio


def check():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio()
 try:
  base=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe/rx/RX DATA'
  source=load_signal(next(base.glob('*.CSV')));s.add_signal(source);s.apply_rx_eye_preset()
  raw=native_grid(source)['hist'].copy();full=presentation_grid(source,native_grid(source))
  s.render_timer.stop();s.render();s.canvas.draw();original_image=s.ax.images[0]
  window=suggest_window(source);ui=s.ui.value()
  with TemporaryDirectory(prefix='Signal Studio real RX crop ') as folder:
   dest=Path(folder)/'rx_crop.csv';report=crop_eye(source,dest,xmin_s=window['xmin_s'],xmax_s=window['xmax_s'])
   cropped=load_signal(dest);grid=native_grid(cropped);context=verified_context(cropped,grid)
   assert context is not None
   display=presentation_grid(cropped,grid)
   np.testing.assert_array_equal(display['hist'],full['hist'][:,context[1]])
   assert snapshot(cropped)==snapshot(source)
   assert cropped.w.sum()==report['selected_population']
   s.eye_time_shift_s=0.;s.add_signal(cropped);s.eye_overlay.setChecked(False);s.reset_view();s.canvas.draw()
   assert 'status' not in s.metrics,s.metrics
   assert s.ui.value()==ui
   cropped_image=s.ax.images[0]
   np.testing.assert_allclose(cropped_image.mapper(display['hist']),original_image.mapper(display['hist']),atol=1e-7)
   np.testing.assert_array_equal(native_grid(source)['hist'],raw)
   out=Path('teste/rezultate/vizualizare_reset');out.mkdir(parents=True,exist_ok=True)
   s.figure.savefig(out/'rx_decupaj_filtrare_pastrata.png',dpi=180)
  print('REAL RX CROP OK: exact same filtered cells including edges, persisted appearance, unchanged native population and UI.')
 finally:s.close();app.processEvents()

if __name__=='__main__':check()
