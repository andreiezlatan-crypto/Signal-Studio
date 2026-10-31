"""View reset and centralized live controls preserve analysis and other graphs."""
from copy import deepcopy
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.view_controls import ViewControlsDialog
from signalstudio.studio_workspace import StudioWorkspaceWindow


def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics


def check():
 app=Q.QApplication.instance() or Q.QApplication([])
 w=StudioWorkspaceWindow(Studio);dialog=None
 try:
  root=Path(__file__).resolve().parents[2];s=w.panels[0].studio;other=w.panels[1].studio
  data=load_signal(root/'examples/eye_grid.csv',kind='eye');s.add_signal(data)
  s.binx.setValue(128);s.biny.setValue(64);s.ui.setValue(2500);s.vref.setValue(.12);s.eye_center.setValue(137);s.occupancy.setValue(2)
  s.selected().offset=.125e-9;s.markers=[dict(name='M1',t=1e-9,v=.2)];s.regions=[dict(name='R1',bounds=[0,1e-9,-.2,.2])]
  source=(s.selected().t.copy(),s.selected().v.copy(),s.selected().w.copy(),s.selected().offset)
  analysis=(s.ui.value(),s.vref.value(),s.eye_center.value(),s.occupancy.value(),deepcopy(s.markers),deepcopy(s.regions),s.binx.value(),s.biny.value())
  other.channel_opacity.setValue(61);other.xfont.setValue(18);other_before=(other.xfont.value(),other.selected().opacity)
  s.apply_rx_eye_preset();s.line_width.setValue(3);s.xfont.setValue(25);s.eye_zero_time.setChecked(True)
  s.eye_time_shift_s=2e-9;s.auto_view.setChecked(False);s.center.setValue(9);s.auto_y.setChecked(False)
  s.cmap.setCurrentText('inferno');s.log_density.setChecked(False)
  dialog=ViewControlsDialog(s);dialog.show();app.processEvents()
  dialog.controls['line_width'].setValue(.75);assert s.selected().line_width==.75
  s.channel_publication.setChecked(True);assert not dialog.controls['channel_resolution'].isEnabled()
  s.channel_publication.setChecked(False);assert dialog.controls['channel_resolution'].isEnabled()
  redraw(s);before_metrics=deepcopy(s.metrics)
  s.reset_display_settings();app.processEvents();redraw(s)
  assert safe_json(s.metrics)==safe_json(before_metrics)
  assert s.auto_view.isChecked() and s.auto_y.isChecked() and s.eye_time_shift_s==0
  assert not s.selected().eye_cleanup and not s.selected().eye_publication_quality
  assert s.selected().line_width==1.25 and dialog.controls['line_width'].value()==1.25
  assert s.xfont.value()==11 and s.cmap.currentText()=='turbo' and s.log_density.isChecked()
  assert (s.ui.value(),s.vref.value(),s.eye_center.value(),s.occupancy.value(),s.markers,s.regions,s.binx.value(),s.biny.value())==analysis
  for old,now in zip(source[:3],(s.selected().t,s.selected().v,s.selected().w)):np.testing.assert_array_equal(old,now)
  assert s.selected().offset==source[3]
  assert (other.xfont.value(),other.selected().opacity)==other_before
  s.add_signal(load_signal(root/'examples/eye_grid.csv',kind='eye',name='Second'))
  app.processEvents();assert s.list.currentRow()==1 and dialog.channel.count()==2 and dialog.channel.currentIndex()==1
  dialog.channel.setCurrentIndex(0);assert s.list.currentRow()==0
  out=root/'teste/rezultate/vizualizare_reset';out.mkdir(parents=True,exist_ok=True)
  dialog.grab().save(str(out/'vizualizare_fereastra.png'))
  dialog.tabs.setCurrentIndex(1);app.processEvents();dialog.grab().save(str(out/'vizualizare_canal.png'))
  print('VIEW RESET OK: complete appearance reset, single control dialog, bidirectional values/enabled state, original arrays/analysis/annotations and independent panels.')
 finally:
  if dialog:dialog.close()
  w.close();app.processEvents()

if __name__=='__main__':check()
