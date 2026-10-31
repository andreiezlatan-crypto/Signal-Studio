from pathlib import Path
import json
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio,safe_json
from teste.interfata.check_workspace import wait_for

def main():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
 out=Path('teste/rezultate/tranzitii_rx');out.mkdir(parents=True,exist_ok=True)
 try:
  payload=json.loads(Path('teste/rezultate/pll_extern/PCIe_Gen3_RX_PLL_extern.json').read_text())
  s.load_session_payload(payload);wait_for(app,lambda:not s.loading and len(s.signals)==2,timeout=60)
  s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()
  baseline=deepcopy(s.metrics);original=s.selected().v.copy();clock=s.reference()
  s.channel_transition_view.setCurrentText('Doar 1→0');s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()
  assert safe_json(baseline)==safe_json(s.metrics)
  assert s.reference() is clock and s.ui.value()==125 and s.divisions.value()==80
  np.testing.assert_array_equal(original,s.selected().v)
  path=out/'RX_1_la_0_afisare.json';s.write_json(path,s.session_payload())
  s.figure.savefig(out/'RX_1_la_0_din_program.png',dpi=160)
  loaded.load_session_payload(json.loads(path.read_text()));wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2,timeout=60)
  loaded.render_timer.stop();loaded.render();assert 'status' not in loaded.metrics,loaded.metrics;loaded.canvas.draw()
  assert loaded.selected().eye_transition_view=='Doar 1→0'
  assert loaded.reference().name==clock.name and loaded.clock_pll_config()==s.clock_pll_config()
  print('Real RX: falling-only view saved/reloaded; full metrics, source voltages, C2 and PLL unchanged')
 finally:s.close();loaded.close()
if __name__=='__main__':main()
