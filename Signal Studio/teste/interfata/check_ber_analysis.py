"""BER dialog, all plots, exports, independent source data and session settings."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import SignalData
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.ber_dialog import BERDialog
from signalstudio.export_settings import ExportSettings, export_figure
from teste.analiza_ber.test_ber_analysis import gaussian_eye


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();dialog=None
    try:
        h,xe,ye=gaussian_eye();x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
        data=SignalData('NRZ Gaussian model','synthetic','eye',np.tile(x,len(y)),np.repeat(y,len(x)),h.ravel())
        s.add_signal(data);s.ui.setValue(2500);s.eye_center.setValue(1250)
        s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics
        metrics=s.metrics.copy();raw=data.w.copy();limits=(s.ax.get_xlim(),s.ax.get_ylim())
        dialog=BERDialog(s);dialog.automatic.setChecked(False);dialog.fields['time_ns'].setValue(1.25);dialog.fields['threshold_v'].setValue(0);dialog.bathtub_method.setCurrentIndex(1);dialog.update_analysis();assert dialog.result is not None,dialog.status.text()
        first=dialog.result['log10_ber'];assert first<-10,first
        separator=dialog.fields['separator_v'].value()
        with TemporaryDirectory(prefix='Signal Studio BER ') as folder:
            for mode in range(4):
                dialog.mode.setCurrentIndex(mode);dialog.update_analysis()
                assert dialog.result is not None,dialog.status.text()
                assert dialog.result['log10_ber']==first
                report=dialog.report();json.dumps(report,allow_nan=False)
                assert report['measured_ber'] is None and report['independent_bit_count'] is None
                assert report['source']['smoothing'] is False
                export_figure(dialog.figure,Path(folder)/f'ber_{mode}.png',ExportSettings(width=1000,height=700,dpi=120,background='screen'))
                assert (Path(folder)/f'ber_{mode}.png').stat().st_size>1000
                if '--preview' in sys.argv:
                    out=Path(__file__).resolve().parents[2]/'teste/rezultate/analiza_ber';out.mkdir(parents=True,exist_ok=True)
                    export_figure(dialog.figure,out/f'ber_demo_{mode}.png',ExportSettings(width=1400,height=900,dpi=140,background='screen'))
        dialog.fields['threshold_v'].setValue(.15);dialog.update_analysis()
        assert dialog.result['log10_ber']>first
        # The separator used for level statistics remains independent of RX threshold.
        assert dialog.result['settings']['separator_v']==separator
        dialog.fields['start_ns'].setValue(2);dialog.fields['stop_ns'].setValue(1);dialog.update_analysis()
        assert dialog.result is None and not dialog.export_png.isEnabled()
        dialog.one_ui();dialog.update_analysis();assert dialog.result is not None,dialog.status.text()
        dialog.accept();assert str(data.channel) in s.ber_settings
        saved=safe_json(s.session_payload());assert saved['ber_settings'][str(data.channel)]['threshold_v']==.15
        copied=Studio()
        try:
            empty={**saved,'sources':[],'visibility':[]}
            copied.load_session_payload(empty)
            assert copied.ber_settings==s.ber_settings
        finally:copied.close()
        another=BERDialog(s)
        try:assert another.fields['threshold_v'].value()==.15
        finally:another.close()
        assert s.metrics==metrics and (s.ax.get_xlim(),s.ax.get_ylim())==limits
        np.testing.assert_array_equal(data.w,raw)
        print('BER GUI OK: Gaussian estimate, bathtub, contours, 3D and voltage sweep; PNG/JSON exports, stable raw data, unavailable ranges, per-channel settings.')
    finally:
        if dialog is not None:dialog.close()
        s.close();app.processEvents()


if __name__=='__main__':check()
