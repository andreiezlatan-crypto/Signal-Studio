from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.view_controls import ViewControlsDialog
from signalstudio.export_settings import ExportSettings,export_figure
from teste.interfata.check_workspace import wait_for

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
 try:
  for name in ('rx','tx'):
   folder=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'/name/(name.upper()+' DATA')
   s.add_signal(load_signal(next(folder.glob('*.CSV'))))
  s.list.setCurrentRow(0);s.eye_colors.setCurrentText('Densitati originale');s.overlay_channels=False;s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False)
  s.render_style.setCurrentText('Densitate continua');redraw(s)
  baseline=deepcopy(s.metrics);raw=native_grid(s.selected())['hist'].copy()
  s.apply_eye_tone_preset();redraw(s)
  assert safe_json(s.metrics)==safe_json(baseline)
  assert s.selected().eye_tone_enabled and not s.signals[1].eye_tone_enabled
  assert s.selected().eye_tone_preserve and s.channel_tone_preserve.isChecked()
  assert s.cmap.currentText()=="Spectrum osciloscop" and s.selected().eye_heatmap
  s.channel_tone_preserve.setChecked(False);redraw(s)
  assert not s.selected().eye_tone_preserve
  assert safe_json(s.metrics)==safe_json(baseline)
  s.channel_tone_preserve.setChecked(True);redraw(s)
  np.testing.assert_array_equal(native_grid(s.selected())['hist'],raw)
  assert isinstance(s.ax.images[0],PublicationEyeImage)
  assert s.ax.images[0].norm.vmin==0 and s.ax.images[0].norm.vmax==1
  dialog=ViewControlsDialog(s);dialog.show();app.processEvents();dialog.close()
  s.channel_tone_floor.setValue(4);s.channel_tone_exposure.setValue(80);redraw(s)
  assert safe_json(s.metrics)==safe_json(baseline)
  payload=s.session_payload();loaded.load_session_payload(payload)
  wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2)
  assert loaded.signals[0].eye_tone_enabled and loaded.signals[0].eye_tone_floor==4
  assert loaded.signals[0].eye_tone_exposure==80 and not loaded.signals[1].eye_tone_enabled
  assert loaded.signals[0].eye_tone_preserve
  assert loaded.cmap.currentText()=="Spectrum osciloscop"
  s.eye_colors.setCurrentText('Comparatie clara CH');s.overlay_channels=True;s.eye_overlay.setChecked(True);redraw(s)
  assert len(s.ax.images)==2
  with TemporaryDirectory() as tmp:
   for fmt in ('png','pdf'):
    p=Path(tmp)/('tone.'+fmt);export_figure(s.figure,p,ExportSettings(width=1200,height=800,dpi=160,format=fmt));assert p.stat().st_size>1000
  s.render_style.setCurrentText('Celule exacte');redraw(s)
  assert not s.channel_tone.isEnabled()
  s.reset_display_settings();redraw(s)
  assert not any(d.eye_tone_enabled for d in s.signals)
  print('Eye tone UI, unchanged metrics/source, per-channel settings, session, overlay, PNG/PDF, exact and reset: OK')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
