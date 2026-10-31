from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.analysis_core import SignalData,unit_weights

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();other=Studio()
 try:
  t=np.arange(0,20e-9,.01e-9);clock=np.where(np.sin(2*np.pi*t/2e-9)>=0,1.,-1.)
  clock[1000:1007]=[-.2,-.05,.05,-.05,.05,.4,1.]
  data=np.tanh(4*np.sin(2*np.pi*t/.5e-9))
  d=SignalData('C1','','waveform',t,data,unit_weights(len(t)),sample_step_s=.01e-9)
  c=SignalData('C2','','waveform',t,clock,unit_weights(len(t)),sample_step_s=.01e-9)
  originals=(t.copy(),data.copy(),clock.copy())
  for studio in (s,other):studio.add_signal(deepcopy(d));studio.add_signal(deepcopy(c));studio.list.setCurrentRow(0)
  s.mode.setCurrentText('Eye diagram');s.ui.setValue(250);s.divisions.setValue(8)
  s.clock.setCurrentIndex(s.clock.findData(1));s.render_style.setCurrentText('Trase fine')
  s.eye_overlay.setChecked(False);s.overlay_channels=False
  s.clock_hysteresis.setValue(0);redraw(s)
  legacy_key=s.cached_eye[0];legacy_trace=s.selected().eye_trace_cache['grid']
  s.clock_hysteresis.setValue(10);redraw(s)
  assert s.cached_eye[0]!=legacy_key and s.selected().eye_trace_cache['grid'] is not legacy_trace
  assert s.reference().name=='C2' and s.ui.value()==250 and s.divisions.value()==8
  payload=s.session_payload();assert payload['clock_hysteresis_percent']==10
  other.restore_controls(payload);other.render_timer.stop()
  assert other.clock_hysteresis.value()==10 and other.reference().name=='C2'
  legacy=dict(payload);legacy.pop('clock_hysteresis_percent')
  other.restore_controls(legacy);other.render_timer.stop();assert other.clock_hysteresis.value()==0
  s.reset_display_settings();assert s.clock_hysteresis.value()==10
  for a,b in zip(originals,(s.signals[0].t,s.signals[0].v,s.signals[1].v)):np.testing.assert_array_equal(a,b)
  print('External C2 retained, UI/ratio unchanged, cache invalidation, session/legacy/reset and original arrays: OK')
 finally:s.close();other.close()
if __name__=='__main__':main()
