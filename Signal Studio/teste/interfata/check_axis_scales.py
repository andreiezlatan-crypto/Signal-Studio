"""Native multi-panel scales: real zoom, physical units, validation and sessions."""
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio, TIME_SCALES, VOLT_SCALES
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.axis_scales import AxisScalesDialog, displayed_scales, apply_scales, SafeStepLocator


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/scari_comune';out.mkdir(parents=True,exist_ok=True)
    w=StudioWorkspaceWindow(Studio);w.show();app.processEvents();errors=[]
    try:
        for p in w.panels:p.studio.error=lambda error:errors.append(str(error))
        for column in ('2','3'):
            w.panels[0].studio.add_signal(load_signal(root/'examples/waveform_data.csv',voltage_column=column))
        w.layout_choice.setCurrentText('2 randuri')
        source=w.panel(1).studio;target=w.panel(2).studio
        for p in w.panels:p.studio.render_timer.stop();p.studio.render()
        values=dict(xmin=-1.25,xmax=3.75,ymin=-.5,ymax=1.8,xstep=.5,ystep=.2,xunit='ps',yunit='mV')
        apply_scales(source,values,copy_units=True)
        # Copy the actual displayed zoom, not the older centre/division controls.
        source.ax.set_xlim(-750,2250);source.ax.set_ylim(-300,1300)
        expected=displayed_scales(source);before=target.selected().v.copy();ui=target.ui.value()
        dialog=AxisScalesDialog(target,w,sources=w.axis_sources(w.panel(2)))
        assert dialog.source.count()==1
        dialog.take_source();assert dialog.apply_values(),dialog.message.text()
        actual=displayed_scales(target)
        for key in ('xmin','xmax','ymin','ymax','xstep','ystep'):
            np.testing.assert_allclose(actual[key],expected[key],rtol=1e-9,atol=1e-9)
        assert target.xunit.currentText()=='ps' and target.yunit.currentText()=='mV'
        assert target.ui.value()==ui
        np.testing.assert_array_equal(target.selected().v,before)
        assert not target.auto_view.isChecked() and not target.auto_y.isChecked()
        snapshot=target.session_payload();steps=target.axis_tick_steps.copy()
        target.axis_tick_steps=dict(x_ns=0.,y_v=0.);target.restore_controls(snapshot)
        assert target.axis_tick_steps==steps
        target.render_timer.stop();target.render()
        np.testing.assert_allclose(target.ax.get_xlim(),source.ax.get_xlim())
        # Manual minimum / maximum / major grid step, with independent units.
        dialog.fields['xmin'].setValue(-1.25);dialog.fields['xmax'].setValue(3.75)
        dialog.fields['xstep'].setValue(.25)
        assert dialog.apply_values()
        np.testing.assert_allclose(target.ax.get_xlim(),[-1250,3750])
        np.testing.assert_allclose(np.diff(target.ax.xaxis.get_majorticklocs()),250)
        limits=target.ax.get_xlim()
        dialog.fields['xmin'].setValue(4);assert not dialog.apply_values()
        np.testing.assert_array_equal(target.ax.get_xlim(),limits)
        dialog.fields['xmin'].setValue(-1.25);dialog.fields['xstep'].setValue(.000001)
        assert not dialog.apply_values()
        dialog.fields['xstep'].setValue(.25);assert dialog.apply_values()
        dialog.show();app.processEvents();dialog.grab().save(str(out/'scari_comune.png'));dialog.close()
        # Copy X only, while Y has a manual zoom locked by the native callbacks.
        target.auto_y.setChecked(True);target.render_timer.stop();target.render()
        target.ax.set_ylim(-111,999)
        partial=AxisScalesDialog(target,w,sources=w.axis_sources(w.panel(2)))
        partial.copy_y.setChecked(False);partial.copy_units.setChecked(False)
        partial.take_source();assert partial.apply_values()
        np.testing.assert_array_equal(target.ax.get_ylim(),[-111,999])
        assert not target.auto_y.isChecked()
        # UI copying is opt-in, and cannot silently refold an aggregated eye.
        source.ui.setValue(2500);source.render_timer.stop()
        partial.copy_ui.setChecked(True);partial.take_source();assert partial.apply_values()
        assert target.ui.value()==2500
        target.selected().kind='eye';source.ui.setValue(800);source.render_timer.stop()
        target.selected().initial_view=dict(generation_sha256='fixture',ui_ps=2500)
        partial.take_source();assert not partial.apply_values()
        assert target.ui.value()==2500
        target.selected().kind='waveform';target.selected().initial_view={};partial.close()
        # Explicit axis-only imports scope analysis settings to that axis too.
        source.vref.setValue(.82);source.occupancy.setValue(7);source.eye_center.setValue(300)
        source.binx.setValue(128);source.biny.setValue(96);source.render_timer.stop()
        target.vref.setValue(.11);target.binx.setValue(512);target.biny.setValue(256)
        target.render_timer.stop();target.render()
        settings=AxisScalesDialog(target,w,sources=w.axis_sources(w.panel(2)))
        settings.copy_analysis.setChecked(True);settings.copy_ui.setChecked(True)
        settings.take_axes('y');assert settings.apply_values()
        assert target.ui.value()==2500 and target.binx.value()==512
        assert target.vref.value()==.82 and target.biny.value()==96 and target.occupancy.value()==7
        settings.take_axes('x');assert settings.apply_values()
        assert target.ui.value()==800 and target.binx.value()==128 and target.eye_center.value()==300
        assert target.vref.value()==.82
        source.eye_zero_time.setChecked(True);source.eye_zero_voltage.setChecked(True)
        target.eye_zero_time.setChecked(False);target.eye_zero_voltage.setChecked(False)
        settings.copy_analysis.setChecked(False);settings.copy_ui.setChecked(False)
        settings.take_axes('y');assert settings.apply_values()
        assert target.eye_zero_voltage.isChecked() and not target.eye_zero_time.isChecked()
        settings.take_axes('x');assert settings.apply_values()
        assert target.eye_zero_time.isChecked()
        settings.close()
        # Extreme zoom-out must not create millions of ticks or freeze drawing.
        assert len(SafeStepLocator(.000001).tick_values(-1e6,1e6))<30
        target.reset_view();assert target.auto_view.isChecked() and target.auto_y.isChecked()
        assert target.axis_tick_steps==dict(x_ns=0.,y_v=0.)
        assert not errors,errors
        print('AXIS SCALES OK: copy actual zoom, ns/ps and V/mV conversion, bounds, grid steps, data unchanged, session, validation, reset.')
    finally:w.close();app.processEvents()


if __name__=='__main__':check()
