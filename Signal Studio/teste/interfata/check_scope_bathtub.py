"""Real LeCroy eye data: native-grid occupancy and zoomed/model comparisons."""
from pathlib import Path
import json
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio
from signalstudio.ber_dialog import BERDialog
from signalstudio.export_settings import ExportSettings,export_figure


def check():
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/analiza_ber/osciloscop';out.mkdir(parents=True,exist_ok=True)
    source=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/DDR/Write-DDRAL1Eye--Trace--00000.CSV'
    if not source.exists():print('SKIP: optional LeCroy WRITE source absent.');return
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();d=None
    try:
        data=load_signal(source);s.add_signal(data);s.ui.setValue(2500);s.eye_center.setValue(0)
        s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics
        before=s.metrics.copy();axes=s.ax.get_xlim(),s.ax.get_ylim();raw=data.w.copy()
        d=BERDialog(s);d.automatic.setChecked(False);assert d.result is not None,d.status.text()
        assert d.model.hist.shape==(2048,1024),d.model.hist.shape
        assert d.result['log10_ber'] is None and d.result['measured_ber'] is None
        result=d.report();json.dumps(result,allow_nan=False)
        assert result['observed_threshold']['extrapolation'] is False and len(d.figure.axes)==1
        line=d.figure.axes[0].lines[0];x=np.asarray(line.get_xdata());y=np.asarray(line.get_ydata())
        for take in (x<0,x>0):
            visible=take&np.isfinite(y)
            assert np.count_nonzero(visible)>10 and np.ptp(y[visible])>.5
        export_figure(d.figure,out/'write_populatie_nativa.png',ExportSettings(width=1500,height=1000,dpi=150,background='screen'))
        d.mode.setCurrentIndex(4);d.jitter_panel.boxes['rj_ps'].setValue(2);d.jitter_panel.boxes['dj_ps'].setValue(20);d.update_analysis()
        assert d.result is not None,d.status.text()
        assert d.result['parameter_origin']=='manual model parameters' and d.result['observed_overlay'] is not None
        assert 'slew' in d.result['observed_kind']
        json.dumps(d.report(),allow_nan=False)
        export_figure(d.figure,out/'write_rj_dj_comparatie.png',ExportSettings(width=1500,height=1100,dpi=150,background='screen'))
        d.edge_detail.setChecked(False);d.update_analysis();assert len(d.figure.axes)==2
        assert s.metrics==before and axes==(s.ax.get_xlim(),s.ax.get_ylim());np.testing.assert_array_equal(data.w,raw)
        print('SCOPE BATHTUB OK: real WRITE native grid, finite asymmetric tails, one combined time axis, proxy/model distinction and original measurements preserved.')
    finally:
        if d is not None:d.close()
        s.close();app.processEvents()


if __name__=='__main__':check()
