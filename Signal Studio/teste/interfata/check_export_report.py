"""Export dialog, plot restoration and real/synthetic eye report previews."""
from dataclasses import asdict,replace
from pathlib import Path
import sys
import os
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.export_dialog import ExportDialog
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.signal_studio import Studio
from .check_eye_comparison import generated


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=Studio()
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/export_raport';out.mkdir(parents=True,exist_ok=True)
    try:
        if '--real' in sys.argv:
            base=Path(os.environ['SIGNAL_STUDIO_TEST_DATA']) if os.environ.get('SIGNAL_STUDIO_TEST_DATA') else next(
                folder for folder in (Path.home()/'Desktop').glob('Lecroy & Ansys*')
                if (folder/'Ansys/DDR/Dupa popularizare/Write/WRITE_eye_population.csv').exists())
            sim=load_signal(base/'Ansys/DDR/Dupa popularizare/Write/WRITE_eye_population.csv')
            measured=load_signal(base/'Lecroy/DDR/Write-DDRAL1Eye--Trace--00000.CSV')
        else:sim=generated('Simulat');measured=generated('Masurat',.04)
        sim.name='WRITE — Ansys';sim.role='Simulat'
        measured.name='WRITE — osciloscop';measured.role='Masurat'
        w.add_signal(sim);w.add_signal(measured);w.prepare_eye_comparison();w.ui.setValue(2500)
        w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        dx,dy=w.eye_display_shift()
        w.markers=[dict(name='M1 — front stanga',t=-1.25e-9-dx,v=-dy),dict(name='M2 — centru eye',t=-dx,v=.4-dy),
                   dict(name='M3 — front dreapta',t=1.25e-9-dx,v=-dy)]
        w.render();original_axes=tuple(w.figure.axes);original_limits=w.ax.get_xlim(),w.ax.get_ylim();auto=(w.auto_view.isChecked(),w.auto_y.isChecked())
        context=w.export_report_context();metrics=w.metrics.copy()
        dialog=ExportDialog(ExportSettings(),w);dialog.report_preset.click()
        settings=dialog.values();assert settings.measurements_table and settings.legend_outside and settings.markers_table
        for background in ('white','black'):
            settings.background=background
            export_figure(w.figure,out/('eye_raport_'+background+'.png'),settings,report=context)
            assert tuple(w.figure.axes)==original_axes and w.metrics==metrics
            np.testing.assert_allclose(w.ax.get_xlim(),original_limits[0]);np.testing.assert_allclose(w.ax.get_ylim(),original_limits[1])
            assert (w.auto_view.isChecked(),w.auto_y.isChecked())==auto
        settings.background='white';settings.measurement_detail='detailed'
        export_figure(w.figure,out/'eye_raport_detaliat.png',settings,report=context)
        w.export_settings=settings
        restored=ExportSettings.from_dict(w.session_payload()['export_settings'])
        assert restored.measurement_detail=='detailed' and restored.markers_table
        for key in ('measurements_table','markers_table','legend_outside'):
            assert getattr(ExportSettings.from_dict(asdict(settings)),key)
        dialog.show();app.processEvents();dialog.grab().save(str(out/'optiuni_export_raport.png'));dialog.close()
        w.channel_eye_heatmap.setChecked(True);w.render_timer.stop();w.render()
        assert len(w.figure.axes)==2
        axes=tuple(w.figure.axes);settings.measurement_detail='essential'
        export_figure(w.figure,out/'eye_raport_persistenta.png',settings,report=w.export_report_context())
        assert tuple(w.figure.axes)==axes
        custom=replace(settings,width=2560,height=1440,axis_font_px=24,title_font_px=30,legend_font_px=20,table_font_px=20,marker_font_px=18,
                       measurement_detail='custom',measurement_keys=['eye_height_observed_v','eye_width_observed_s','eye_hist_jitter_pp_s','peak_to_peak_v'],
                       hide_unavailable=True,legend_fields=['channel','name','role'])
        export_figure(w.figure,out/'eye_raport_custom.png',custom,report=w.export_report_context())
        assert tuple(w.figure.axes)==axes
        print('EXPORT REPORT GUI OK: dialog/preset, outside legend, selected raw metrics, referenced markers, exact dimensions and screen restoration.')
    finally:w.close();app.processEvents()


if __name__=='__main__':check()
