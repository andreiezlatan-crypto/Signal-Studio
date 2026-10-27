"""Offscreen integration check of the desktop window, drawing, and exports."""
import json
import tempfile
import time
from types import SimpleNamespace
import numpy as np
from unittest.mock import patch
from pathlib import Path
from PySide6 import QtWidgets, QtCore, QtGui
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio
from signalstudio.export_dialog import ExportDialog
from signalstudio.export_settings import ExportSettings

def check():
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    win=Studio()
    errors=[]
    win.error=lambda e: errors.append(str(e))
    root=Path(__file__).resolve().parents[2]
    data=load_signal(root/"examples/waveform_data.csv",voltage_column="2",name="Data")
    clock=load_signal(root/"examples/waveform_data.csv",voltage_column="3",name="Clock")
    eye=load_signal(root/"examples/eye_grid.csv",kind="eye",name="Eye")
    for signal in (data,clock,eye):win.add_signal(signal)
    assert [s.channel for s in win.signals]==[1,2,3]
    assert len({s.color for s in win.signals})==3
    win.list.setCurrentRow(0)
    win.channel_role.setCurrentText("Masurat")
    win.channel_opacity.setValue(45)
    win.list.setCurrentRow(1)
    win.channel_role.setCurrentText("Referinta / clock")
    win.channel_opacity.setValue(80)
    win.channel_line.setCurrentText("Intrerupta")
    win.render_timer.stop()
    win.list.setCurrentRow(0)
    win.mode.setCurrentText("Semnal in timp")
    win.characteristics.model.setCurrentText("Date NRZ (UI configurat)")
    win.render_timer.stop();win.render();win.canvas.draw()
    assert win.metrics.get("peak_to_peak_v",0)>0,win.metrics
    assert any("CH1" in text.get_text() for text in win.ax.get_legend().get_texts())
    def legend_row(key):
        tree=win.characteristics.tree
        for i in range(tree.topLevelItemCount()):
            parent=tree.topLevelItem(i)
            for j in range(parent.childCount()):
                item=parent.child(j)
                if item.data(0,QtCore.Qt.UserRole)==key:return item
        raise AssertionError("Missing characteristic: "+key)
    assert legend_row("peak_to_peak_v").text(1)!="N/A"
    # The default view hides unavailable values; explicitly inspect their reasons here.
    win.table_preferences.hide_na=False;win.apply_table_preferences()
    assert legend_row("random_jitter_rms_s").text(1)=="N/A"
    win.characteristics.search.setText("cycle-to-cycle")
    assert legend_row("peak_to_peak_v").isHidden()
    assert not legend_row("cycle_jitter_pp_s").isHidden()
    win.characteristics.search.clear()
    win.characteristics.copy_values()
    assert "Amplitudine P2P" in app.clipboard().text()
    win.clock.setCurrentIndex(win.clock.findData(1))
    win.divisions.setValue(2)
    win.mode.setCurrentText("Eye diagram")
    win.eye_center.setValue(200)
    win.render_timer.stop();win.render();win.canvas.draw()
    assert "eye_height_observed_v" in win.metrics,win.metrics
    win.markers=[dict(name="Setup",t=100e-12,v=.1),dict(name="Hold",t=300e-12,v=-.1)]
    win.regions=[dict(name="ROI",bounds=[50e-12,350e-12,-.2,.2])]
    win.xfont.setValue(13);win.yfont.setValue(14);win.mfont.setValue(12)
    win.apply_mask_preset(1)
    win.render_timer.stop();win.render();win.canvas.draw()
    win.update_marker_table()
    assert "mask_status" in win.metrics,win.metrics
    win.list.setCurrentRow(2)
    win.render_timer.stop();win.render();win.canvas.draw()
    assert win.metrics.get("kind")=="eye",win.metrics
    assert legend_row("duration_s").text(1)=="N/A"
    assert legend_row("eye_height_observed_v").text(1)!="N/A"
    assert "eye_bin_time_s" in win.metrics
    baseline=win.metrics.copy()
    for style in ("Celule exacte","Fluent","Persistenta luminoasa"):
        win.render_style.setCurrentText(style)
        win.render_timer.stop();win.render();win.canvas.draw()
        assert win.metrics==baseline,(style,win.metrics,baseline)
    # Scroll zoom participates in navigation history; Home fits the full signal.
    original=(win.ax.get_xlim(),win.ax.get_ylim())
    win.scroll(SimpleNamespace(inaxes=win.ax,xdata=.2,ydata=0,button="up"))
    assert not np.allclose(win.ax.get_xlim(),original[0])
    win.toolbar.back()
    np.testing.assert_allclose(win.ax.get_xlim(),original[0])
    win.toolbar.forward()
    assert not np.allclose(win.ax.get_xlim(),original[0])
    win.toolbar.home();win.canvas.draw()
    np.testing.assert_allclose(win.ax.get_xlim(),original[0])
    win.ycenter.setValue(.1);win.vdiv.setValue(.05)
    win.render_timer.stop();win.render()
    assert not win.auto_y.isChecked()
    np.testing.assert_allclose(win.ax.get_ylim(),[-.15,.35])
    win.reset_view()
    np.testing.assert_allclose(win.ax.get_ylim(),original[1])
    # Two imported eye grids: all three presentations preserve the selected metrics.
    second_eye=load_signal(root/"examples/eye_grid.csv",kind="eye",name="Eye simulated")
    win.add_signal(second_eye);win.list.setCurrentRow(2)
    second_eye.opacity=.5
    win.eye_overlay.setChecked(True)
    for mode in ("Comparatie clara CH","Densitati colorate CH","Densitati originale"):
        win.eye_colors.setCurrentText(mode)
        win.render_timer.stop();win.render();win.canvas.draw()
        assert win.metrics==baseline,(mode,win.metrics)
        assert len(win.ax.images)>=2
        first,last=win.ax.images[0],win.ax.images[-1]
        if mode!="Densitati originale":
            assert first.get_array().shape[-1]==last.get_array().shape[-1]==4
            assert last.get_array()[...,3].max()<=.5+1e-6
            assert not np.allclose(first.get_array()[0,0,:3],last.get_array()[0,0,:3])
            assert last.get_array()[...,3].min()==0
        else:
            assert last.get_alpha()==.5
            assert first.cmap.name==last.cmap.name==win.cmap.currentText()
    win.list.setCurrentRow(3);win.remove_signal();win.list.setCurrentRow(2)
    win.eye_colors.setCurrentText("Densitati colorate CH")
    win.eye_overlay.setChecked(False)
    win.reset_view()
    # Wheel edits are blocked even on focused controls, while the menu still scrolls.
    win.show();app.processEvents()
    scroll_area=win.tdiv.parentWidget()
    while not isinstance(scroll_area,QtWidgets.QScrollArea):scroll_area=scroll_area.parentWidget()
    scroll_area.verticalScrollBar().setValue(0)
    for widget,getter in ((win.tdiv,win.tdiv.value),(win.binx,win.binx.value),
                          (win.mode,win.mode.currentIndex),(win.channel_opacity,win.channel_opacity.value)):
        before=getter();widget.setFocus()
        local=QtCore.QPointF(10,10)
        wheel=QtGui.QWheelEvent(local,QtCore.QPointF(widget.mapToGlobal(QtCore.QPoint(10,10))),
            QtCore.QPoint(),QtCore.QPoint(0,-120),QtCore.Qt.NoButton,QtCore.Qt.NoModifier,
            QtCore.Qt.NoScrollPhase,False)
        QtWidgets.QApplication.sendEvent(widget,wheel)
        assert getter()==before,type(widget).__name__
    assert scroll_area.verticalScrollBar().value()>0
    out=root/"teste"/"rezultate"/"interfata"
    out.mkdir(parents=True,exist_ok=True)
    settings=ExportSettings(width=960,height=640,dpi=100,background="white")
    with patch.object(ExportDialog,"exec",return_value=QtWidgets.QDialog.Accepted), \
         patch.object(ExportDialog,"values",return_value=settings), \
         patch.object(QtWidgets.QFileDialog,"getSaveFileName",return_value=(str(out/"export_white.png"),"PNG")):
        win.export_image()
    assert (out/"export_white.png").exists(),errors
    win.figure.savefig(out/"eye_analysis.png",dpi=120)
    win.figure.savefig(out/"eye_analysis.jpg",dpi=120)
    win.figure.savefig(out/"eye_analysis.svg",dpi=200)
    win.figure.savefig(out/"eye_analysis.pdf",dpi=200)
    win.write_json(out/"analysis_report.json",win.report())
    assert (out/"eye_analysis.png").stat().st_size>10000
    assert json.loads((out/"analysis_report.json").read_text())["metrics"]["kind"]=="eye"
    win.show();app.processEvents()
    win.grab().save(str(out/"desktop_preview.png"))
    session=out/"session.json"
    with patch.object(QtWidgets.QFileDialog,"getSaveFileName",return_value=(str(session),"JSON")):
        win.save_session()
    restored=Studio();restored.error=lambda e:errors.append(str(e))
    with patch.object(QtWidgets.QFileDialog,"getOpenFileName",return_value=(str(session),"JSON")):
        restored.load_session()
    deadline=time.monotonic()+20
    while restored.loading and time.monotonic()<deadline:
        app.processEvents();restored.poll();time.sleep(.02)
    assert restored.loading==0
    assert len(restored.signals)==3
    assert restored.signals[0].import_options["voltage_column"]=="2"
    assert restored.signals[1].import_options["voltage_column"]=="3"
    assert restored.reference().name=="Clock"
    assert restored.selected().name=="Eye"
    assert restored.xfont.value()==13
    assert restored.signals[0].channel==1 and restored.signals[1].channel==2
    assert restored.signals[0].opacity==.45 and restored.signals[1].opacity==.8
    assert restored.signals[0].role=="Masurat"
    assert restored.signals[1].line_style=="--"
    assert restored.signals[0].color==data.color
    assert restored.export_settings.background=="white"
    assert restored.export_settings.width==960
    assert restored.render_style.currentText()=="Persistenta luminoasa"
    assert restored.eye_colors.currentText()=="Densitati colorate CH"
    assert restored.characteristics.model.currentText()=="Date NRZ (UI configurat)"
    assert len(restored.markers)==2 and len(restored.regions)==1
    restored.render_timer.stop();restored.render();restored.close()
    win.close();app.processEvents()
    assert not errors,errors
    print("GUI OK: waveform, clock folding, eye, mask, markers, ROI, fonts, PNG, JPG, JSON, session roundtrip.")
    return 0

if __name__=="__main__":raise SystemExit(check())
