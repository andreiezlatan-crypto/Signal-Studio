"""Real PCIe publication quality: zoom, export, channels, sessions and metrics."""
from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.eye_publication import PublicationEyeImage
from signalstudio.export_settings import ExportSettings,export_figure
from teste.interfata.check_workspace import wait_for

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics
 s.canvas.draw()

def check():
 app=Q.QApplication.instance() or Q.QApplication([])
 root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
 s=Studio();loaded=Studio()
 try:
  for n in ('rx','tx'):s.add_signal(load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV'))))
  s.list.setCurrentRow(0);s.mode.setCurrentText('Eye diagram');s.eye_colors.setCurrentText('Densitati originale')
  s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False);s.overlay_channels=False
  s.apply_clean_eye_preset();redraw(s)
  metrics=deepcopy(s.metrics);raw=native_grid(s.selected())['hist'].copy()
  s.ax.set_xlim(0,2);s.ax.set_ylim(-.27,.4)
  limits=(s.ax.get_xlim(),s.ax.get_ylim())
  s.channel_publication.setChecked(True);redraw(s)
  assert isinstance(s.ax.images[0],PublicationEyeImage)
  assert safe_json(s.metrics)==safe_json(metrics)
  np.testing.assert_array_equal(native_grid(s.selected())['hist'],raw)
  np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
  assert s.channel_resolution.currentIndex()==1
  with TemporaryDirectory(prefix='Signal Studio publication ') as d:
   for fmt in ('png','pdf','svg'):
    path=Path(d)/('eye.'+fmt)
    export_figure(s.figure,path,ExportSettings(width=1200,height=750,dpi=200,format=fmt))
    assert path.stat().st_size>1000
  assert not s.signals[1].eye_publication_quality
  payload=s.session_payload();loaded.load_session_payload(payload)
  wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2)
  assert loaded.signals[0].eye_publication_quality and not loaded.signals[1].eye_publication_quality
  s.list.setCurrentRow(1);s.apply_clean_eye_preset();s.channel_publication.setChecked(True)
  s.channel_eye_heatmap.setChecked(True);s.eye_colors.setCurrentText('Comparatie clara CH')
  s.overlay_channels=True;s.eye_overlay.setChecked(True);redraw(s)
  assert len(s.ax.images)==2 and all(isinstance(i,PublicationEyeImage) for i in s.ax.images)
  s.render_style.setCurrentText('Celule exacte');redraw(s);assert not s.ax.images
  s.render_style.setCurrentText('Fluent');s.channel_cleanup.setChecked(False);redraw(s)
  assert isinstance(s.ax.images[0],PublicationEyeImage),'Quality must work independently of filtering'
  s.channel_publication.setChecked(False);redraw(s)
  assert not isinstance(s.ax.images[0],PublicationEyeImage)
  s.list.setCurrentRow(0);redraw(s)
  before=deepcopy(s.metrics)
  other=s.signals[1]
  tx=(other.eye_cleanup_mode,other.eye_background,other.eye_cleanup_strength,other.line_width,other.eye_publication_quality)
  s.channel_cleanup_mode.setCurrentText('Densitate filtrata')
  assert not s.channel_background.isEnabled()
  s.apply_rx_eye_preset();redraw(s)
  assert s.channel_background.isEnabled()
  assert s.selected().eye_cleanup_mode=='Trase selective'
  assert s.selected().eye_publication_quality and s.selected().eye_background==40
  assert safe_json(s.metrics)==safe_json(before)
  assert tx==(other.eye_cleanup_mode,other.eye_background,other.eye_cleanup_strength,other.line_width,other.eye_publication_quality)
  loaded.load_session_payload(s.session_payload())
  wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2)
  assert loaded.signals[0].eye_cleanup_mode=='Trase selective'
  assert loaded.signals[0].eye_background==40
  s.eye_colors.setCurrentText('Densitati originale');s.channel_eye_heatmap.setChecked(False)
  s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False);redraw(s)
  assert any('trase selective' in t.get_text() for t in s.ax.get_legend().get_texts())
  with TemporaryDirectory(prefix='Signal Studio RX adaptive ') as d:
   export_figure(s.figure,Path(d)/'rx.png',ExportSettings(width=1200,height=750,dpi=200))
  print('PUBLICATION UI OK: real RX/TX, metrics unchanged, zoom/limits, PNG/PDF/SVG, independent channels, session restore, exact bypass and cleanup independence.')
 finally:s.close();loaded.close();app.processEvents()

if __name__=='__main__':check()
