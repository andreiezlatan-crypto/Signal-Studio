"""Real RX/TX: continuous rendering, overlays, exact bypass, export and sessions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.eye_continuous import DistributionSampler
from signalstudio.export_settings import ExportSettings,export_figure
from signalstudio.view_controls import ViewControlsDialog
from teste.interfata.check_workspace import wait_for

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([])
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 s=Studio();loaded=Studio()
 try:
  for n in ('rx','tx'):s.add_signal(load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV'))))
  s.list.setCurrentRow(0);s.mode.setCurrentText('Eye diagram');s.eye_colors.setCurrentText('Densitati originale')
  s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False);s.overlay_channels=False
  s.render_style.setCurrentText('Fluent');redraw(s)
  metrics=deepcopy(s.metrics);raw=native_grid(s.selected())['hist'].copy()
  s.ax.set_xlim(0,2);s.ax.set_ylim(-.27,.42);limits=(s.ax.get_xlim(),s.ax.get_ylim())
  s.apply_continuous_eye_preset();redraw(s)
  assert isinstance(s.ax.images[0],PublicationEyeImage)
  assert isinstance(s.ax.images[0].sampler,DistributionSampler)
  assert safe_json(metrics)==safe_json(s.metrics)
  np.testing.assert_array_equal(native_grid(s.selected())['hist'],raw)
  np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
  assert not s.channel_cleanup.isEnabled()
  s.smoothing.setValue(1.5);redraw(s)
  assert safe_json(metrics)==safe_json(s.metrics)
  assert s.ax.images[0].sampler.softness==1.5
  dialog=ViewControlsDialog(s);dialog.show();app.processEvents();dialog.close()
  s.eye_colors.setCurrentText('Comparatie clara CH');s.overlay_channels=True;s.eye_overlay.setChecked(True);redraw(s)
  assert len(s.ax.images)==2
  assert all(isinstance(a.sampler,DistributionSampler) for a in s.ax.images)
  with TemporaryDirectory() as folder:
   for fmt in ('png','pdf'):
    path=Path(folder)/('eye.'+fmt)
    export_figure(s.figure,path,ExportSettings(width=1500,height=900,dpi=200,format=fmt))
    assert path.stat().st_size>1000
  payload=s.session_payload();loaded.load_session_payload(payload)
  wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2)
  assert loaded.render_style.currentText()=='Densitate continua'
  assert loaded.smoothing.value()==1.5
  s.render_style.setCurrentText('Celule exacte');redraw(s)
  assert not any(isinstance(a,PublicationEyeImage) for a in s.ax.images)
  s.render_style.setCurrentText('Densitate continua');s.apply_probability_eye_preset()
  assert s.render_style.currentText()=='Fluent'
  assert s.channel_cleanup.isEnabled() and s.channel_publication.isEnabled()
  print('Continuous rendering UI, metrics, axes, overlay, PNG/PDF, session and exact bypass: OK')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
