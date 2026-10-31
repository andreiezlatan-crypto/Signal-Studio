from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.eye_publication import PublicationEyeImage
from teste.interfata.check_workspace import wait_for

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
 try:
  with TemporaryDirectory() as temp:
   path=Path(temp)/'signal.csv';t=np.arange(0,50e-9,10e-12);v=np.tanh(4*np.sin(np.pi*t/1e-9))
   np.savetxt(path,np.column_stack((t,v)),delimiter=',',header='Time_s,Voltage_V',comments='')
   s.add_signal(load_signal(path,kind='waveform'));s.mode.setCurrentText('Eye diagram');s.ui.setValue(1000)
   s.render_style.setCurrentText('Densitate continua');s.eye_colors.setCurrentText('Densitati originale');redraw(s)
   metrics=deepcopy(s.metrics);full=s.selected().eye_trace_cache['grid'];raw=s.selected().v.copy()
   limits=(s.ax.get_xlim(),s.ax.get_ylim())
   s.channel_transition_view.setCurrentText('Doar 1→0');redraw(s)
   assert safe_json(metrics)==safe_json(s.metrics)
   assert s.selected().eye_trace_cache['direction_grid']['transition_selection']=='Doar 1→0'
   np.testing.assert_array_equal(s.selected().v,raw)
   np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
   payload=s.session_payload();loaded.load_session_payload(payload)
   wait_for(app,lambda:not loaded.loading and len(loaded.signals)==1);redraw(loaded)
   assert loaded.selected().eye_transition_view=='Doar 1→0'
   s.channel_transition_view.setCurrentText('Toate tranzitiile');redraw(s)
   assert s.selected().eye_trace_cache['grid'] is full
   s.channel_transition_view.setCurrentText('Doar 0→1');redraw(s)
   assert safe_json(metrics)==safe_json(s.metrics)
   s.render_style.setCurrentText('Celule exacte');redraw(s)
   assert not s.channel_transition_view.isEnabled()
   assert not any(isinstance(a,PublicationEyeImage) for a in s.ax.images)
   s.reset_display_settings();redraw(s);assert s.selected().eye_transition_view=='Toate tranzitiile'
   print('Directional display, full metrics/source, axes, cache, session, opposite slope, exact bypass and reset: OK')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
