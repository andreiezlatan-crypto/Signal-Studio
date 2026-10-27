"""Regression: native Min/Max, pan/zoom and explicit scales survive every redraw."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.eye_population import create_population
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.studio_workspace import StudioWorkspaceWindow
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio);w.show();app.processEvents()
    root=Path(__file__).resolve().parents[2];restored=None;legacy=None
    def redraw(studio):
        studio.render_timer.stop();studio.render();assert 'status' not in studio.metrics,studio.metrics
    def limits(studio,x=(-2,2),y=(-.7,.7),xs=1.,ys=1.):
        np.testing.assert_allclose(studio.ax.get_xlim(),np.array(x)*xs,rtol=1e-10,atol=1e-10)
        np.testing.assert_allclose(studio.ax.get_ylim(),np.array(y)*ys,rtol=1e-10,atol=1e-10)
        assert not studio.auto_view.isChecked() and not studio.auto_y.isChecked()
    try:
        source=load_signal(root/'examples/eye_grid.csv',kind='eye');w.panel(1).studio.add_signal(source)
        for p in w.panels:redraw(p.studio)
        main=w.panel(1).studio;other=w.panel(2).studio
        # This is exactly the set_xlim/set_ylim path used by Matplotlib's axes editor.
        main.ax.set_xlim(-2.5,2.5)
        main.ax.set_ylim(main.ax.get_ylim())  # axes editor also reapplies unchanged Y
        assert not main.auto_view.isChecked() and main.auto_y.isChecked()
        main.ax.set_xlim(-2,2)
        main.ax.set_ylim(-.8,.8);main.ax.set_ylim(-.7,.7)
        limits(main);assert main.center.value()==0 and main.tdiv.value()==.4
        for mutate in (lambda:main.cmap.setCurrentText('viridis'),
                       lambda:main.channel_opacity.setValue(55),
                       lambda:main.channel_fine_eye.setChecked(True),
                       lambda:main.channel_eye_heatmap.setChecked(True),
                       lambda:main.eye_zero_voltage.setChecked(True),
                       lambda:main.log_density.setChecked(False),
                       lambda:main.binx.setValue(256),main.prepare_eye_comparison):
            mutate();redraw(main);limits(main)
        main.xunit.setCurrentText('ps');main.yunit.setCurrentText('mV');redraw(main)
        limits(main,xs=1000,ys=1000)
        # Real wheel zoom is remembered in the numeric controls before a repaint.
        main.scroll(SimpleNamespace(inaxes=main.ax,xdata=0.,ydata=0.,button='up'))
        expected_x=main.ax.get_xlim();expected_y=main.ax.get_ylim();redraw(main)
        np.testing.assert_allclose(main.ax.get_xlim(),expected_x);np.testing.assert_allclose(main.ax.get_ylim(),expected_y)
        main.ax.set_xlim(-2000,2000);main.ax.set_ylim(-700,700)
        with TemporaryDirectory() as temporary:
            folder=Path(temporary).resolve();wave=folder/'wave.csv';eye=folder/'eye.csv'
            wave.write_text('Time [us],AEYEPROBE(DQ0) [V]\n'+''.join(f'{i*.000078125:.12g},{1.5 if i%32<16 else .25}\n' for i in range(128)))
            create_population(wave,eye,ui_ps=2500,window_uis=2,axis_mode='central',bins_y=16)
            main.add_signal(load_signal(eye));redraw(main);limits(main,xs=1000,ys=1000)
            main.list.setCurrentRow(0);redraw(main);limits(main,xs=1000,ys=1000)
            main.list.setCurrentRow(1);redraw(main);limits(main,xs=1000,ys=1000)
            assert other.auto_view.isChecked() and other.auto_y.isChecked()
            # Export's internal restoration must not turn automatic fit into manual.
            export_figure(other.figure,folder/'auto.png',ExportSettings(width=640,height=480,dpi=100))
            assert other.auto_view.isChecked() and other.auto_y.isChecked()
            export_figure(main.figure,folder/'manual.png',ExportSettings(width=640,height=480,dpi=100))
            limits(main,xs=1000,ys=1000)
            payload=safe_json(w.session_payload())
            restored=StudioWorkspaceWindow(Studio);restored.load_payload(payload)
            wait_for(app,lambda:not restored.restoring)
            target=restored.panel(1).studio;limits(target,xs=1000,ys=1000)
            target.cmap.setCurrentText('plasma');redraw(target);limits(target,xs=1000,ys=1000)
            assert restored.panel(2).studio.auto_view.isChecked()
            # Old sessions stored the visible zoom but did not switch auto-fit off.
            old=copy.deepcopy(payload);record=old['workspace']['panels'][0]
            record['session']['view'].update(auto=True,auto_y=True,center_ns=0,time_div_ns=1,ycenter_v=0,volts_div=.2)
            legacy=StudioWorkspaceWindow(Studio);legacy.load_payload(old);wait_for(app,lambda:not legacy.restoring)
            migrated=legacy.panel(1).studio;redraw(migrated);limits(migrated,xs=1000,ys=1000)
            main.toolbar.home();assert main.auto_view.isChecked() and main.auto_y.isChecked()
            assert main.axis_tick_steps==dict(x_ns=0.,y_v=0.)
            main.ax.set_ylim(-700,700);main.auto_view.setChecked(True);redraw(main)
            np.testing.assert_allclose(main.ax.get_ylim(),[-700,700]);assert not main.auto_y.isChecked()
        print('VIEW PERSISTENCE OK: native Min/Max, style/reference changes, zoom, import/selection, units, exports, independent panels, session migration and explicit reset.')
    finally:
        if legacy is not None:legacy.close()
        if restored is not None:restored.close()
        w.close();app.processEvents()


if __name__=='__main__':check()
