"""Use the actual import worker, verified WRITE source and canonical table/export."""
from teste.data_sources import population
from pathlib import Path
import time
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.eye_measurements import EYE_FIELDS, EYE_KEYS
from signalstudio.export_report import measurement_rows
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.table_preferences_dialog import TablePreferencesDialog


def wait_loaded(app,s):
    deadline=time.monotonic()+120
    while s.loading and time.monotonic()<deadline:
        app.processEvents();time.sleep(.01)
    assert not s.loading,'Import timed out'
    s.render_timer.stop();s.render();app.processEvents()


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio);s=w.panel(1).studio
    errors=[];s.error=lambda exc:errors.append(str(exc))
    out=Path(__file__).resolve().parents[2]/'teste/rezultate/masuratori_ansys/final';out.mkdir(parents=True,exist_ok=True)
    try:
        w.show();p=population('WRITE')
        print('Actual async import and full-source verification...',flush=True)
        s.load_path(p);wait_loaded(app,s);assert not errors,errors
        d=s.selected();assert d.eye_source is not None,d.eye_source_status
        m=s.metrics.copy();assert m['eye_source_samples']==8388576
        assert s.eye_interpolation.currentData()=='pchip'
        assert m['eye_interpolation']=='pchip'
        assert abs(m['eye_height_observed_v']-.96729159)<1e-5
        assert abs(m['eye_width_observed_s']*1e9-2.37678455)<1e-5
        options=TablePreferencesDialog(s);options.ansys_preset.click();options.apply_values();options.close()
        assert s.table_preferences.selected_keys==list(EYE_KEYS) and not s.table_preferences.hide_na
        labels=[w.panel(1).table.item(i,0).text() for i in range(w.panel(1).table.rowCount())]
        assert labels[:13]==[name for _,name in EYE_FIELDS],labels[:13]
        assert [s.metric_table.item(i,0).text() for i in range(13)]==[name for _,name in EYE_FIELDS]
        first=s.characteristics.tree.topLevelItem(0)
        assert [first.child(i).text(0) for i in range(13)]==[name for _,name in EYE_FIELDS]
        assert [label for label,_ in measurement_rows(s.export_report_context(),'essential',hide_unavailable=True)]==[name for _,name in EYE_FIELDS]
        for font in (s.xfont,s.legend_font):font.setValue(font.value()+1)
        s.render_timer.stop();s.render();assert all(s.metrics.get(key)==m.get(key) for key in EYE_KEYS)
        s.ax.set_xlim(.1,2.);s.ax.set_ylim(.2,1.7);app.processEvents()
        limits=s.ax.get_xlim(),s.ax.get_ylim()
        s.eye_auto_measure.setChecked(False);s.vref.setValue(.9);s.eye_center.setValue(1250.)
        s.render_timer.stop();s.render();manual=s.metrics.copy()
        s.render_timer.stop();s.render()
        assert s.vref.value()==.9 and s.eye_center.value()==1250.
        assert all(s.metrics.get(key)==manual.get(key) for key in EYE_KEYS)
        np.testing.assert_allclose([s.ax.get_xlim(),s.ax.get_ylim()],limits)
        payload=s.session_payload();assert payload['eye_auto_measure'] is False
        assert payload['eye_interpolation']=='pchip'
        s.load_session_payload(payload);wait_loaded(app,s)
        assert not s.eye_auto_measure.isChecked() and s.vref.value()==.9 and s.eye_center.value()==1250.
        legacy=s.session_payload();legacy.pop('eye_auto_measure');legacy.pop('eye_interpolation',None);s.load_session_payload(legacy);wait_loaded(app,s)
        assert not s.eye_auto_measure.isChecked() and s.vref.value()==.9
        assert s.eye_interpolation.currentData()=='linear'
        s.eye_interpolation.setCurrentIndex(s.eye_interpolation.findData('pchip'))
        s.eye_auto_measure.setChecked(True);s.render_timer.stop();s.reset_view();app.processEvents()
        export_figure(s.figure,out/'WRITE_13_caracteristici.png',ExportSettings(width=2560,height=1440,dpi=150,
                       measurements_table=True,legend_outside=True,hide_unavailable=True),report=s.export_report_context())
        w.grab().save(str(out/'interfata_ordine_ansys.png'))
        assert not errors,errors
        print('ANSYS ORDER GUI OK: all 13 rows in exact order in compact/full/export views; async verification, original samples, independent display, stable manual references/axes and old/new session migration.',flush=True)
    finally:w.close();app.processEvents()

if __name__=='__main__':check()
