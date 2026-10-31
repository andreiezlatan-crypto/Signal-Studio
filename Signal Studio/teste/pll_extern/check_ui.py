from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.clock_recovery import RAW_CLOCK,PLL_CLOCK
from signalstudio.analysis_core import SignalData,unit_weights,external_clock_reference

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
 try:
  t=np.arange(0,5e-6,25e-12)
  c=np.sin(2*np.pi*100e6*(t-20e-12*np.sin(2*np.pi*5e6*t)))
  d=np.tanh(3*np.sin(2*np.pi*4e9*t))
  for name,v in (('C1',d),('C2',c)):s.add_signal(SignalData(name,'','waveform',t,v,unit_weights(len(t)),sample_step_s=25e-12))
  s.list.setCurrentRow(0);s.clock.setCurrentIndex(s.clock.findData(1));s.ui.setValue(125);s.divisions.setValue(80)
  s.mode.setCurrentText('Eye diagram');s.render_style.setCurrentText('Trase fine');s.overlay_channels=False;s.eye_overlay.setChecked(False)
  s.clock_model.setCurrentText(RAW_CLOCK);redraw(s)
  old=s.selected().eye_trace_cache['grid'];clock=s.reference()
  original=(s.selected().t.copy(),s.selected().v.copy(),clock.t.copy(),clock.v.copy())
  s.clock_model.setCurrentText(PLL_CLOCK);redraw(s)
  assert s.selected().eye_trace_cache['grid'] is not old
  assert s.reference() is clock and s.ui.value()==125 and s.divisions.value()==80
  report=s.clock_recovery_report();assert report['applied'] and report['mode']==PLL_CLOCK
  assert report['recovered_clock_hz']*80==report['estimated_bit_rate_hz']
  old=s.selected().eye_trace_cache['grid'];s.pll_fn.setValue(2);redraw(s)
  assert s.selected().eye_trace_cache['grid'] is not old
  cache=clock.clock_recovery_cache['edges'];s.selected().v=s.selected().v.copy();redraw(s)
  assert clock.clock_recovery_cache['edges'] is cache
  payload=s.session_payload();loaded.restore_controls(payload);loaded.render_timer.stop()
  assert loaded.clock_model.currentText()==PLL_CLOCK and loaded.pll_fn.value()==2
  legacy=deepcopy(payload);legacy.pop('clock_recovery');loaded.restore_controls(legacy);loaded.render_timer.stop()
  assert loaded.clock_model.currentText()==RAW_CLOCK
  s.pll_fn.setValue(20);s.render_timer.stop();s.render()
  assert 'status' in s.metrics
  invalid=s.session_payload()['clock_recovery']
  assert not invalid['applied'] and 'error' in invalid
  s.pll_fn.setValue(2);redraw(s)
  for a,b in zip(original,(s.selected().t,s.selected().v,clock.t,clock.v)):np.testing.assert_array_equal(a,b)
  print('External PLL UI, reference identity, bitrate, caches, source independence, session/legacy and arrays: OK')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
