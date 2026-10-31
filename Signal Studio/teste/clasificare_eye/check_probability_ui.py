"""Actual RX/TX, mask controls, diagnostic view, native metrics and exports."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.eye_comparison import native_grid
from signalstudio.export_settings import ExportSettings,export_figure
from signalstudio.eye_window import crop_eye,suggest_window
from signalstudio.eye_clarity import presentation_grid
from signalstudio.eye_window_context import verified_context
from signalstudio.eye_appearance import snapshot
from signalstudio.view_controls import ViewControlsDialog
from teste.interfata.check_workspace import wait_for


def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()


def check():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio();dialog=None
 try:
  root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
  for n in ('rx','tx'):s.add_signal(load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV'))))
  s.list.setCurrentRow(0);s.mode.setCurrentText('Eye diagram');s.xunit.setCurrentText('ns');s.eye_overlay.setChecked(False);redraw(s)
  before=deepcopy(s.metrics);data=s.selected();raw=native_grid(data)['hist'].copy()
  tx=s.signals[1];tx_style=snapshot(tx)
  s.apply_probability_eye_preset();redraw(s)
  assert data.eye_cleanup_mode=='Model semnal/fundal'
  assert safe_json(before)==safe_json(s.metrics)
  np.testing.assert_array_equal(native_grid(data)['hist'],raw)
  assert snapshot(tx)==tx_style
  assert not s.channel_background.isEnabled() and not s.channel_cleanup_strength.isEnabled()
  fitted=data.eye_probability_cache['posterior']
  s.ax.set_xlim(0,2);s.ax.set_ylim(-.27,.42)
  out=Path('teste/rezultate/clasificare_eye');out.mkdir(parents=True,exist_ok=True)
  dialog=ViewControlsDialog(s)
  for action,name in [('Original','rx_original'),('Estompeaza','rx_fundal_estompat'),('Ascunde','rx_fundal_ascuns'),('Harta clasificarii','rx_harta_clasificarii')]:
   s.channel_noise_action.setCurrentText(action);redraw(s)
   assert data.eye_probability_cache['posterior'] is fitted
   assert dialog.controls['channel_noise_action'].currentText()==action
   np.testing.assert_allclose(s.ax.get_xlim(),[0,2],atol=1e-10)
   assert safe_json(before)==safe_json(s.metrics)
   export_figure(s.figure,out/(name+'.png'),ExportSettings(width=1600,height=1000,dpi=160,background='black'))
   if action=='Harta clasificarii':assert s.figure.axes[-1].get_ylabel().startswith('Probabilitate')
  s.channel_noise_action.setCurrentText('Estompeaza');s.channel_signal_threshold.setValue(30);s.channel_noise_opacity.setValue(4);redraw(s)
  loaded.load_session_payload(s.session_payload());wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2)
  assert snapshot(loaded.signals[0])==snapshot(data)
  with TemporaryDirectory(prefix='Signal Studio posterior crop ') as folder:
   path=Path(folder)/'crop.csv';window=suggest_window(data)
   crop_eye(data,path,xmin_s=window['xmin_s'],xmax_s=window['xmax_s'])
   child=load_signal(path);grid=native_grid(child);context=verified_context(child,grid)
   displayed=presentation_grid(child,grid)
   np.testing.assert_array_equal(displayed['hist'],raw[:,context[1]])
   np.testing.assert_allclose(displayed['signal_probability'],fitted[:,context[1]],atol=1e-7)
   export_figure(s.figure,Path(folder)/'model.pdf',ExportSettings(width=1600,height=1000,dpi=200,format='pdf'))
  s.ax.set_xlim(-2,2);s.shift_eye_start_to_zero();redraw(s)
  np.testing.assert_allclose(s.ax.get_xlim(),[0,4],atol=1e-10)
  s.channel_noise_action.setCurrentText('Ascunde');s.render_style.setCurrentText('Celule exacte');redraw(s)
  assert not s.ax.images
  dialog.tabs.setCurrentIndex(1);dialog.show();app.processEvents();dialog.grab().save(str(out/'setari_clasificare.png'))
  s.reset_display_settings();assert not data.eye_cleanup
  assert data.eye_noise_action=='Estompeaza' and data.eye_signal_threshold==.25
  print('PROBABILITY UI OK: real RX/TX, independent settings, original metrics/data, all modes, cached fit, PNG/PDF, sessions, exact crop posterior, exact-cell bypass and reset.')
 finally:
  if dialog:dialog.close()
  s.close();loaded.close();app.processEvents()

if __name__=='__main__':check()
