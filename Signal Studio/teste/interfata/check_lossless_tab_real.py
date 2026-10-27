"""Read-only real LeCroy fixture; large generated files use a cleaned temp folder."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import time
from PySide6 import QtCore,QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio);w.show();app.processEvents()
    source=Path('/Users/andrei/Desktop/Lecroy & Ansys DDR3/Lecroy/Write-DDRAL1Eye--Trace--00000.CSV')
    out=Path(__file__).resolve().parents[2]/'teste/rezultate/export_ansys_integral';out.mkdir(parents=True,exist_ok=True)
    heartbeat=[];timer=QtCore.QTimer();timer.setInterval(40);timer.timeout.connect(lambda:heartbeat.append(1))
    try:
        w.active.studio.load_path(source,dict(kind='eye'))
        wait_for(app,lambda:all(p.studio.loading==0 for p in w.panels),timeout=90)
        signal=w.active.studio.selected();assert signal and len(signal.t)==2097152
        w.active.studio.eye_zero_voltage.setChecked(True);w.active.studio.eye_zero_time.setChecked(True)
        w.use_lossless_source();assert w.lossless.source.text()==str(source.resolve())
        with TemporaryDirectory() as temporary:
            w.lossless.destination.setText(str(Path(temporary)/'complete'))
            timer.start();started=time.monotonic();w.lossless.start()
            assert w.lossless.busy
            wait_for(app,lambda:not w.lossless.busy,timeout=180);timer.stop()
            result=w.lossless.last_result;assert result,w.lossless.status.text()
            assert result['checked_cells']==result['rows']==2097152
            assert result['zero_rows']==1988041 and result['population']=='171051'
            assert len(heartbeat)>5,'GUI heartbeat stalled during the export'
            (out/'WRITE_verificare_integrata.json').write_text(json.dumps(result,indent=2))
            w.resize(1350,940);app.processEvents();w.grab().save(str(out/'export_integral_real.png'))
            print('REAL LOSSLESS TAB OK:',result['rows'],'cells; GUI heartbeats:',len(heartbeat),'; seconds:',round(time.monotonic()-started,2))
    finally:timer.stop();w.close();app.processEvents()


if __name__=='__main__':check()
