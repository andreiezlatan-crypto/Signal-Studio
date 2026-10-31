from copy import deepcopy
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import SignalData,unit_weights
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.eye_publication import PublicationEyeImage

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio()
 try:
  t=np.arange(0,100e-9,.02e-9);v=np.tanh(3*np.sin(2*np.pi*t/2e-9))
  d=SignalData('chronological test','', 'waveform',t,v,unit_weights(len(t)),sample_step_s=.02e-9)
  s.add_signal(d);s.mode.setCurrentText('Eye diagram');s.ui.setValue(1000)
  s.eye_colors.setCurrentText('Densitati originale');s.overlay_channels=False;s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False)
  s.render_style.setCurrentText('Fluent');redraw(s);metrics=deepcopy(s.metrics)
  s.render_style.setCurrentText('Trase fine');redraw(s)
  assert isinstance(s.ax.images[0],PublicationEyeImage)
  assert safe_json(s.metrics)==safe_json(metrics)
  cache=d.eye_trace_cache['grid'];redraw(s);assert d.eye_trace_cache['grid'] is cache
  s.ui.setValue(1100);redraw(s);assert d.eye_trace_cache['grid'] is not cache
  s.ui.setValue(1000);s.apply_continuous_eye_preset();redraw(s)
  assert safe_json(s.metrics)==safe_json(metrics)
  np.testing.assert_array_equal(d.t,t);np.testing.assert_array_equal(d.v,v)
  s.apply_eye_tone_preset();redraw(s)
  assert d.eye_tone_enabled and safe_json(s.metrics)==safe_json(metrics)
  s.render_style.setCurrentText('Celule exacte');redraw(s)
  assert not any(isinstance(a,PublicationEyeImage) for a in s.ax.images)
  print('Chronological waveform rendering: metrics, cache, UI invalidation, preset and exact bypass OK')
 finally:s.close()
if __name__=='__main__':main()
