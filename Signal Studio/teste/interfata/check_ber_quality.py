"""One CSV -> native measurements, gated tails and model target report in-app."""
from pathlib import Path
import json
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import SignalData
from signalstudio.signal_studio import Studio
from signalstudio.ber_dialog import BERDialog
from signalstudio.export_settings import ExportSettings,export_figure
from teste.analiza_ber.test_ber_quality import data


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();d=None
    try:
        h,xe,ye=data();h=np.round(h*2000)
        x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
        source=SignalData('Gaussian tail validation — synthetic','synthetic','eye',np.tile(x,len(y)),np.repeat(y,len(x)),h.ravel())
        s.add_signal(source);s.ui.setValue(2000);s.eye_center.setValue(0);s.render_timer.stop();s.render();before=source.w.copy()
        d=BERDialog(s);assert d.result is not None,d.status.text()
        assert d.result['quality_analysis']['tail_extrapolation_accepted'],d.result['quality_analysis']['quality_status']
        assert d.result['tail_extrapolation_used'] and d.result['conditional_target'] is not None
        assert len(d.figure.axes)==1 and d.plot_tabs.count()==2 and d.quality_table.topLevelItemCount()>15
        assert any(line.get_linestyle()=='--' and np.isfinite(line.get_ydata()).any() for line in d.figure.axes[0].lines)
        json.dumps(d.report(),allow_nan=False)
        out=Path(__file__).resolve().parents[2]/'teste/rezultate/analiza_ber/calitate';out.mkdir(parents=True,exist_ok=True)
        export_figure(d.figure,out/'cozi_gaussiene_cunoscute.png',ExportSettings(width=1400,height=900,dpi=140,background='screen'))
        observed=d.result['curves'].copy()
        d.allow_tail.setChecked(False);d.update_analysis()
        assert d.result['curves']==observed and not d.result['tail_extrapolation_used']
        assert d.result['conditional_target'] is None and not d.settings()['allow_tail']
        d.show();d.plot_tabs.setCurrentWidget(d.quality_table);app.processEvents();d.grab().save(str(out/'masuratori_si_calitate.png'))
        np.testing.assert_array_equal(source.w,before)
        print('BER QUALITY GUI OK: native statistics, stable asymmetric tail extrapolation, conditional optimum/target opening, in-app quality table, JSON and observed-only switch.')
    finally:
        if d is not None:d.close()
        s.close();app.processEvents()


if __name__=='__main__':check()
