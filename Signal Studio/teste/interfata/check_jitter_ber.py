"""RJ/DJ dropdown: independent timing model, source requirements and background fit."""
import json
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import SignalData
from signalstudio.eye_waveform import WaveformEyeSource
from signalstudio.ber_dialog import BERDialog
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.export_settings import ExportSettings, export_figure
from teste.analiza_ber.test_ber_analysis import gaussian_eye
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);studio=Studio();dialog=None
    try:
        h,xe,ye=gaussian_eye();x=(xe[:-1]+xe[1:])/2;y=(ye[:-1]+ye[1:])/2
        data=SignalData('RJ-DJ synthetic check','synthetic','eye',np.tile(x,len(y)),np.repeat(y,len(x)),h.ravel())
        studio.add_signal(data);studio.ui.setValue(2500);studio.eye_center.setValue(1250);studio.render_timer.stop();studio.render()
        raw=data.w.copy();metrics=studio.metrics.copy();bounds=(studio.ax.get_xlim(),studio.ax.get_ylim())
        dialog=BERDialog(studio);dialog.automatic.setChecked(False);assert not dialog.jitter_panel.auto.isEnabled()
        dialog.mode.setCurrentIndex(4);assert dialog.result is None and not dialog.export_png.isEnabled()
        panel=dialog.jitter_panel;panel.boxes['rj_ps'].setValue(2);panel.boxes['dj_ps'].setValue(20);dialog.update_analysis()
        assert dialog.result['parameter_origin']=='manual model parameters'
        assert len(dialog.figure.axes)==2 and not dialog.fields['p_one_percent'].isEnabled()
        assert len(dialog.figure.axes[-1].patches)==3
        report=dialog.report();json.dumps(report,allow_nan=False)
        assert report['regions']['exclusive_causal_regions'] is False
        assert report['jitter_model']['dj_delta_delta_s']==20e-12
        assert report['measured_ber'] is None
        output=Path(__file__).resolve().parents[2]/'teste/rezultate/analiza_ber';output.mkdir(parents=True,exist_ok=True)
        export_figure(dialog.figure,output/'ber_rj_dj_demo.png',ExportSettings(width=1500,height=1100,dpi=150,background='screen'))
        # Add a known chronological source; never obtain fake timing samples from density.
        rng=np.random.default_rng(32);n=6000;ui=2500e-12
        crossing=(np.arange(n)+.5)*ui+rng.normal(0,2e-12,n)+rng.choice([-1,1],n)*10e-12
        t=np.column_stack((crossing-20e-12,crossing+20e-12)).ravel()
        v=np.column_stack((np.where(np.arange(n)%2==0,-1.,1.),np.where(np.arange(n)%2==0,1.,-1.))).ravel()
        data.eye_source=WaveformEyeSource(t,v,ui=ui,path='synthetic-original')
        dialog.fields['threshold_v'].setValue(0);panel.estimate()
        assert panel.busy
        wait_for(app,lambda:not panel.busy)
        assert panel.fit is not None,panel.message.text()
        assert dialog.result['parameter_origin']=='waveform quantile fit'
        assert abs(panel.fit['rj_rms_s']/2e-12-1)<.1
        assert abs(panel.fit['dj_delta_delta_s']/20e-12-1)<.05
        panel.boxes['density_percent'].setValue(40);dialog.update_analysis();assert panel.fit is not None
        dialog.accept();saved=safe_json(studio.session_payload())
        assert saved['ber_settings'][str(data.channel)]['mode']==4
        reopened=BERDialog(studio)
        try:
            assert reopened.mode.currentIndex()==4 and reopened.result['parameter_origin']=='waveform quantile fit'
            reopened.fields['threshold_v'].setValue(.1);reopened.update_analysis()
            assert reopened.result is None and reopened.jitter_panel.stale and reopened.jitter_panel.fit is None
            reopened.jitter_panel.boxes['rj_ps'].setValue(2.1);reopened.update_analysis()
            assert reopened.result['parameter_origin']=='manual model parameters'
            assert reopened.report()['settings']['jitter']['fit'] is None
        finally:reopened.close()
        np.testing.assert_array_equal(data.w,raw);assert studio.metrics==metrics
        assert bounds==(studio.ax.get_xlim(),studio.ax.get_ylim())
        print('RJ/DJ BER GUI OK: separate dropdown, budget bands, manual provenance, source requirement, async crossing fit, invalidation, exports and per-channel persistence.')
    finally:
        if dialog is not None:dialog.close()
        studio.close();app.processEvents()


if __name__=='__main__':check()
