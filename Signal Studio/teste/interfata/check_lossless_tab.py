"""Integrated preparation from a loaded eye, exact source data and session restore."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
from PySide6 import QtCore,QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.studio_workspace import StudioWorkspaceWindow
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio);w.show();app.processEvents()
    out=Path(__file__).resolve().parents[2]/'teste/rezultate/export_ansys_integral';out.mkdir(parents=True,exist_ok=True)
    errors=[];restored=None
    try:
        for panel in w.panels:panel.studio.error=lambda exc:errors.append(str(exc))
        with TemporaryDirectory() as temporary:
            folder=Path(temporary).resolve();source=folder/'scope.csv';destination=folder/'AEDT_COMPLETE'
            source.write_text('Time_s,Voltage_V,Population\n0,-0.7,0\n0,0.8,9007199254740993\n'
                '1e-9,-0.7,7\n1e-9,0.8,0\n2e-9,-0.7,3\n2e-9,0.8,4\n')
            original=source.read_bytes();signal=load_signal(source);w.active.studio.add_signal(signal)
            # Export must use exact source data, not rendered/translated float arrays.
            w.active.studio.offset.setValue(1234);w.active.studio.eye_zero_time.setChecked(True)
            w.active.studio.eye_zero_voltage.setChecked(True);w.active.studio.channel_fine_eye.setChecked(True)
            before=signal.offset
            w.use_lossless_source();tab=w.lossless
            assert w.tabs.currentIndex()==3 and w.tabs.tabText(3)=='Export Ansys integral'
            assert tab.source.text()==str(source) and tab.source_kind=='eye'
            assert tab.loaded.currentData()==signal.channel
            tab.destination.setText(str(destination))
            heartbeat=[];QtCore.QTimer.singleShot(0,lambda:heartbeat.append(True))
            tab.start();assert tab.busy and not tab.inputs.isEnabled()
            wait_for(app,lambda:not tab.busy)
            assert heartbeat and tab.last_result,tab.status.text()
            assert tab.last_result['checked_cells']==6 and tab.last_result['zero_rows']==2
            assert Decimal(tab.last_result['population'])==Decimal(9007199254741007)
            assert source.read_bytes()==original and signal.offset==before
            with (destination/'eye_integral.tab').open() as f:
                cells={tuple(map(Decimal,row)) for row in list(csv.reader(f,delimiter='\t'))[1:]}
            assert (Decimal(0),Decimal('.8'),Decimal(9007199254740993)) in cells
            assert (Decimal('1e-9'),Decimal('-.7'),Decimal(7)) in cells
            assert tab.open_button.isEnabled() and (destination/'IMPORTA_INTEGRAL_LINK.py').is_file()
            tab.copy_button.click();assert 'Tools > Run Script' in app.clipboard().text()
            assert 'IMPORTA_INTEGRAL_LINK.py' in app.clipboard().text()
            tab.start();assert not tab.busy and 'exista deja' in tab.status.text()
            payload=safe_json(w.session_payload());assert payload['workspace']['lossless_export']['source']==str(source)
            restored=StudioWorkspaceWindow(Studio)
            for panel in restored.panels:panel.studio.error=lambda exc:errors.append(str(exc))
            restored.load_payload(payload);wait_for(app,lambda:not restored.restoring)
            assert restored.tabs.currentIndex()==3 and restored.lossless.source.text()==str(source)
            assert restored.lossless.destination.text()==str(destination) and not restored.lossless.busy
            assert restored.lossless.last_result is None  # restoring never starts a job
            w.tabs.setCurrentIndex(3);w.resize(1300,880);app.processEvents()
            w.grab().save(str(out/'export_integral_tab.png'))
            assert not errors,errors
        print('LOSSLESS TAB OK: loaded eye, background work, exact decimals/zeros, original data, scripts, clipboard, no overwrite and session restore.')
    finally:
        if restored is not None:restored.close()
        w.close();app.processEvents()


if __name__=='__main__':check()
