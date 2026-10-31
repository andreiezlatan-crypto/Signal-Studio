from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.export_settings import ExportSettings,export_figure
from teste.interfata.check_workspace import wait_for

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
 try:
  with TemporaryDirectory() as temp:
   p=Path(temp)/'signal.csv';t=np.arange(0,2e-6,.05e-9);v=np.tanh(4*np.sin(np.pi*t/2e-9))
   np.savetxt(p,np.column_stack((t,v)),delimiter=',',header='Time_s,Voltage_V',comments='')
   s.add_signal(load_signal(p,kind='waveform'));s.mode.setCurrentText('Eye diagram');s.ui.setValue(2000)
   s.apply_eye_tone_preset();redraw(s)
   before=deepcopy(s.metrics);raw=s.selected().v.copy();limits=(s.ax.get_xlim(),s.ax.get_ylim())
   s.channel_transition_view.setCurrentText('Doar 1→0');redraw(s)
   s.apply_complete_eye_preset();redraw(s)
   assert s.selected().eye_transition_view=='Toate tranzitiile' and s.selected().eye_persistence_ns==256
   assert safe_json(before)==safe_json(s.metrics)
   np.testing.assert_array_equal(s.selected().v,raw)
   np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
   notices=[x for x in s.ax.texts if x.get_gid()=='display_persistence_scope'];assert len(notices)==1 and 'captura intreaga' in notices[0].get_text()
   grid=s.selected().eye_trace_cache['direction_grid'];assert grid['persistence_info']['applied'] and not grid.get('transition_selection')
   s.channel_persistence_position.setValue(80);redraw(s);assert s.selected().eye_trace_cache['direction_grid'] is not grid
   payload=s.session_payload();loaded.load_session_payload(payload)
   wait_for(app,lambda:not loaded.loading and len(loaded.signals)==1);redraw(loaded)
   assert loaded.selected().eye_persistence_ns==256 and loaded.selected().eye_persistence_position==80
   for fmt in ('png','pdf'):
    path=Path(temp)/('persist.'+fmt);export_figure(s.figure,path,ExportSettings(width=1200,height=800,dpi=160,format=fmt));assert path.stat().st_size>1000
   s.channel_persistence_ns.setValue(0);redraw(s)
   assert not any(x.get_gid()=='display_persistence_scope' for x in s.ax.texts)
   assert safe_json(before)==safe_json(s.metrics)
   s.apply_complete_eye_preset();s.reset_display_settings();redraw(s)
   assert s.selected().eye_persistence_ns==0 and s.selected().eye_transition_view=='Toate tranzitiile'
   print('Complete-eye persistence: both slopes, full metrics, source/axes, scope notice, cache, session, PNG/PDF and reset OK')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
