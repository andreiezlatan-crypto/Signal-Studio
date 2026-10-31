from pathlib import Path
from copy import deepcopy
import json
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from teste.interfata.check_workspace import wait_for

def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio();out=Path('teste/rezultate/ochi_complet')
 try:
  payload=json.loads(Path('teste/rezultate/pll_extern/PCIe_Gen3_RX_PLL_extern.json').read_text())
  s.load_session_payload(payload);wait_for(app,lambda:not s.loading and len(s.signals)==2,timeout=60);redraw(s)
  metrics=deepcopy(s.metrics);original=s.selected().v.copy();clock=s.reference();pll=s.clock_pll_config();ui=s.ui.value()
  s.channel_transition_view.setCurrentText('Doar 1→0');redraw(s)
  s.apply_complete_eye_preset();redraw(s)
  assert s.selected().eye_transition_view=='Toate tranzitiile' and s.selected().eye_persistence_ns==256
  assert safe_json(metrics)==safe_json(s.metrics)
  np.testing.assert_array_equal(original,s.selected().v)
  assert s.reference() is clock and s.clock_pll_config()==pll and s.ui.value()==ui
  notice=[x for x in s.ax.texts if x.get_gid()=='display_persistence_scope'];assert notice
  target=out/'RX_ochi_complet_256ns.json';s.write_json(target,s.session_payload())
  s.figure.savefig(out/'RX_ochi_complet_256ns_program.png',dpi=160)
  loaded.load_session_payload(json.loads(target.read_text()));wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2,timeout=60);redraw(loaded)
  assert loaded.selected().eye_persistence_ns==256 and loaded.selected().eye_transition_view=='Toate tranzitiile'
  s.channel_persistence_ns.setValue(0);redraw(s)
  assert safe_json(metrics)==safe_json(s.metrics)
  print('Real RX full-eye finite persistence: both directions, same C2/PLL/UI, full metrics/data and session roundtrip OK')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
