"""User regression: raw LeCroy WRITE, wrong default UI, no manual RJ/DJ, one bathtub."""
import json
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio
from signalstudio.ber_dialog import BERDialog
from signalstudio.ber_help import BERHelpDialog
from signalstudio.export_settings import ExportSettings,export_figure


def check():
    source=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/DDR/Write-DDRAL1Eye--Trace--00000.CSV'
    if not source.exists():print('SKIP: optional LeCroy file absent');return
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();d=None
    try:
        s.add_signal(load_signal(source));s.ui.setValue(400);s.eye_center.setValue(0)
        s.render_timer.stop();s.render();before=s.metrics.copy();bounds=s.ax.get_xlim(),s.ax.get_ylim()
        d=BERDialog(s);assert d.result is not None,d.status.text()
        assert d.automatic.isChecked() and not d.edge_detail.isChecked()
        assert d.analysis_ui_s>1.5e-9 and s.ui.value()==400
        assert len(d.figure.axes)==1
        assert np.count_nonzero(np.isfinite(d.figure.axes[0].lines[0].get_ydata()))>50
        json.dumps(d.report(),allow_nan=False)
        assert d.result['model_kind']=='exploratory_dual_dirac'
        assert d.result['tail_model_available'] and not d.result['model_diagnostics_supported']
        assert not d.result['quality_analysis']['tail_extrapolation_accepted']
        assert d.result['conditional_target'] is None and d.result['measured_ber'] is None
        assert min(d.result['extrapolated']['log10_ber'])<-12
        assert len(d.result['observed_limits'])==2
        raw_curves=d.result['curves'].copy()
        d.bathtub_method.setCurrentIndex(2);d.update_analysis()
        assert d.result['curves']==raw_curves and not d.result['tail_model_available']
        assert d.result['extrapolated'] is None and len(d.figure.axes)==1
        assert any('populatie' in text.get_text() for text in d.figure.axes[0].texts)
        d.bathtub_method.setCurrentIndex(0);d.update_analysis()
        assert d.result['curves']==raw_curves
        out=Path(__file__).resolve().parents[2]/'teste/rezultate/analiza_ber/automat';out.mkdir(parents=True,exist_ok=True)
        export_figure(d.figure,out/'write_bathtub_automat.png',ExportSettings(width=1500,height=900,dpi=150,background='screen'))
        d.mode.setCurrentIndex(4);d.update_analysis();assert d.result is not None,d.status.text()
        assert d.result['parameter_origin']=='eye occupancy model estimate'
        assert d.jitter_panel.boxes['rj_ps'].value()>0 and not d.jitter_panel.boxes['rj_ps'].isEnabled()
        assert len(d.figure.axes)==2 and len(d.figure.axes[0].lines)>=3
        assert d.result['waveform_fit']['crossings'] is None
        json.dumps(d.report(),allow_nan=False)
        assert not d.settings_form.isRowVisible(d.fields['threshold_v'])
        d.show();app.processEvents();d.grab().save(str(out/'interfata_automata.png'))
        export_figure(d.figure,out/'write_rj_dj_automat.png',ExportSettings(width=1500,height=1100,dpi=150,background='screen'))
        help=BERHelpDialog(d)
        try:
            for term in ['PDF','RMS','densitatea','Ansys','TIE']:
                help.search.setText(term);assert help.text.toPlainText().strip() and 'Nicio explicatie' not in help.text.toPlainText()
        finally:help.close()
        # Invalid manual settings must show a visible explanation, never a blank canvas.
        d.automatic.setChecked(False);d.mode.setCurrentIndex(0);d.fields['time_ns'].setValue(0);s.ui.setValue(400);d.update_analysis()
        assert d.result is None
        assert len(d.figure.axes)==1 and len(d.figure.axes[0].texts)>=2
        assert bounds==(s.ax.get_xlim(),s.ax.get_ylim()) and s.metrics==before
        print('BER AUTOMATIC OK: real WRITE at wrong default UI, one combined bathtub, automatic proxy-model parameters, searchable glossary and visible error feedback.')
    finally:
        if d is not None:d.close()
        s.render_timer.stop();s.close();app.processEvents()


if __name__=='__main__':check()
