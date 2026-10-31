"""Confirmed Gen3/board-clock configurations using original captures unchanged."""
from pathlib import Path
from copy import deepcopy
import json
import hashlib
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.analysis_core import load_signal
from teste.interfata.check_workspace import wait_for


def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics;s.canvas.draw()

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 app=Q.QApplication.instance() or Q.QApplication([])
 root=Path.home()/'Desktop/pcie';out=Path('teste/rezultate/pll_extern');out.mkdir(parents=True,exist_ok=True);report={}
 for name in ('rx','tx'):
  s=Studio();loaded=Studio();suffix='00000' if name=='rx' else '00001'
  paths=[root/name/f'{c}--Trace--00000.XMLper--{suffix}.txt' for c in ('C1','C2')]
  before={str(p):digest(p) for p in paths}
  try:
   for i,p in enumerate(paths):
    data=load_signal(p,kind='waveform');data.name=('PCIe Gen3 '+name.upper()+' / C1') if i==0 else 'Clock extern placa / C2'
    data.role='Masurat' if i==0 else 'Referinta / clock';s.add_signal(data)
   s.list.setCurrentRow(0);s.clock.setCurrentIndex(s.clock.findData(1))
   s.ui.setValue(400);s.divisions.setValue(1)
   assert s.apply_gen3_external_preset()
   assert s.ui.value()==125 and s.divisions.value()==80 and s.clock_hysteresis.value()==10
   s.eye_overlay.setChecked(False);s.overlay_channels=False;s.signals[1].visible=False
   s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False)
   s.xunit.setCurrentText('ps');s.yunit.setCurrentText('mV');s.title.setText('PCIe Gen3 '+name.upper()+' / C1 + clock extern C2')
   s.apply_eye_tone_preset();redraw(s)
   assert s.reference() is s.signals[1]
   payload=s.session_payload();path=out/('PCIe_Gen3_'+name.upper()+'_PLL_extern.json')
   s.write_json(path,payload);assert path.exists()
   s.figure.savefig(out/('PCIe_Gen3_'+name.upper()+'_PLL_extern.png'),dpi=160)
   loaded.load_session_payload(json.loads(path.read_text()))
   wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2,timeout=60)
   redraw(loaded)
   assert loaded.clock_pll_config() is not None
   assert loaded.ui.value()==125 and loaded.divisions.value()==80 and loaded.clock_hysteresis.value()==10
   assert loaded.reference() is loaded.signals[1] and loaded.selected() is loaded.signals[0]
   np.testing.assert_array_equal(loaded.signals[0].v,s.signals[0].v)
   for p in paths:assert digest(p)==before[str(p)]
   report[name]=dict(ui_ps=125,clock='external C2 from board, nominal 100 MHz',ratio=80,hysteresis_percent=10,
    source_sha256=before,session=str(path),samples=int(len(s.signals[0].t)),data_clock_recovery=False,external_pll=payload["clock_recovery"],
    note='Full capture; no amplitude filtering or phase tracking from C1. Opening is not forced to match another image.')
   print(name.upper()+': full-capture external-clock session saved and reloaded OK',flush=True)
  finally:s.close();loaded.close();app.processEvents()
 (out/'configuratie_verificata.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
