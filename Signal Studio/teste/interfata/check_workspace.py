"""Multi-plot independence, layout persistence and real Qt converter workflow."""
import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.convert_eye_csv_for_ansys import analyze_source


def wait_for(app,predicate,timeout=30):
    deadline=time.monotonic()+timeout
    while not predicate() and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
    assert predicate(),'Operation timed out'
    app.processEvents()


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path(__file__).resolve().parents[2];out=root/'teste'/'rezultate'/'workspace';out.mkdir(parents=True,exist_ok=True)
    w=StudioWorkspaceWindow(Studio);w.show();app.processEvents();errors=[]
    for p in w.panels:p.studio.error=lambda e:errors.append(str(e))
    data=load_signal(root/'examples/waveform_data.csv',voltage_column='2',name='Measured data')
    clock=load_signal(root/'examples/waveform_data.csv',voltage_column='3',name='Clock')
    eye=load_signal(root/'examples/eye_grid.csv',kind='eye',name='Imported eye')
    for source in (data,clock,eye):w.panels[0].studio.add_signal(source)
    assert all(len(p.studio.signals)==3 for p in w.panels)
    assert w.panels[0].studio.signals[0].t is w.panels[1].studio.signals[0].t
    for i,p in enumerate(w.panels):
        p.studio.list.setCurrentRow(i);p.studio.render_timer.stop();p.studio.render();p.studio.canvas.draw()
        assert p.table.rowCount()>0
        assert p.studio.metrics['name']==(data,clock,eye)[i].name
    assert [p.studio.mode.currentText() for p in w.panels]==['Semnal in timp','Semnal in timp','Eye diagram']
    p=w.panels[0];p.overlay.setChecked(True);p.change_overlay(True)
    p.studio.render_timer.stop();p.studio.render()
    assert len(p.studio.ax.get_legend().get_texts())==2
    p.overlay.setChecked(False);p.change_overlay(False);p.studio.render_timer.stop();p.studio.render()
    assert len(p.studio.ax.get_legend().get_texts())==1
    p.studio.markers.append(dict(name='Only G1',t=1e-9,v=0))
    assert not w.panels[1].studio.markers
    w.panels[1].studio.ui.setValue(800)
    assert w.panels[0].studio.ui.value()==400
    for layout in ('3 coloane','3 randuri','1 + 2'):
        w.layout_choice.setCurrentText(layout);app.processEvents()
        assert all(not p.isHidden() for p in w.panels)
    w.activate(w.panels[1]);assert w.settings_stack.currentWidget() is w.panels[1].studio.settings_widget
    w.panels[0].studio.ax.set_xlim(0,2)
    w.swap_panels(1,3);assert w.order==[3,2,1]
    assert list(w.panels[0].studio.ax.get_xlim())==[0.,2.]
    w.tables_action.setChecked(False);assert all(p.table.isHidden() for p in w.panels)
    w.tables_action.setChecked(True)
    w.focus_action.setChecked(True);assert w.settings_dock.isHidden() and all(p.table.isHidden() for p in w.panels)
    w.focus_action.setChecked(False);assert all(not p.table.isHidden() for p in w.panels)
    w.grid_root.setSizes([400,800]);app.processEvents()
    ratio_before=w.grid_root.sizes()[0]/sum(w.grid_root.sizes())
    w.maximize_panel(w.panels[2]);assert w.panels[0].isHidden() and not w.panels[2].isHidden()
    w.restore_maximized();app.processEvents();assert not w.panels[0].isHidden()
    ratio_after=w.grid_root.sizes()[0]/sum(w.grid_root.sizes())
    assert abs(ratio_before-ratio_after)<.02,(ratio_before,ratio_after)
    w.converter.profile_buttons['ddr'].setChecked(True)
    w.converter.limit.setCurrentText('Personalizat');w.converter.custom_limit.setValue(1200)
    w.converter.time_scale.setValue(2.)
    for p in w.panels:p.studio.render_timer.stop()
    w.panels[2].studio.channel_fine_eye.setChecked(True)
    w.panels[2].studio.channel_eye_heatmap.setChecked(True)
    w.panels[2].studio.eye_zero_time.setChecked(True);w.panels[2].studio.eye_zero_voltage.setChecked(True)
    assert w.panels[2].studio.selected().fine_eye
    payload=w.session_payload();(out/'workspace.json').write_text(json.dumps(payload,default=lambda v:v.tolist() if hasattr(v,'tolist') else str(v)))
    app.processEvents()
    assert all(p.isVisible() and p.studio.canvas.isVisible() for p in w.panels)
    w.grab().save(str(out/'workspace_three.png'))
    restored=StudioWorkspaceWindow(Studio)
    for p in restored.panels:p.studio.error=lambda e:errors.append(str(e))
    restored.load_payload(json.loads((out/'workspace.json').read_text()))
    wait_for(app,lambda:not restored.restoring)
    assert restored.layout_choice.currentText()=='1 + 2'
    assert restored.order==[3,2,1]
    assert [p.studio.selected().name for p in restored.panels]==['Measured data','Clock','Imported eye']
    assert restored.panels[1].studio.ui.value()==800
    assert restored.panels[2].studio.selected().fine_eye
    assert restored.panels[2].studio.channel_fine_eye.isChecked()
    assert restored.panels[2].studio.channel_eye_heatmap.isChecked()
    assert restored.panels[2].studio.eye_zero_time.isChecked() and restored.panels[2].studio.eye_zero_voltage.isChecked()
    assert not restored.panels[0].studio.eye_zero_time.isChecked()
    assert not restored.panels[0].studio.signals[2].fine_eye
    assert len(restored.panels[0].studio.markers)==1 and not restored.panels[1].studio.markers
    assert list(restored.panels[0].studio.ax.get_xlim())==[0.,2.]
    assert restored.converter.current_profile()=='ddr'
    assert restored.converter.chosen_limit()==1200
    assert restored.converter.time_scale.value()==2.
    restored.close()
    w.tabs.setCurrentIndex(1);converter=w.converter
    converter.profile_buttons['auto'].setChecked(True)
    converter.set_source(root/'examples/eye_grid.csv');converter.debounce.stop();converter.launch_count()
    wait_for(app,lambda:converter.stats is not None)
    assert converter.stats['points']==len(eye.t)
    converter.limit.setCurrentText('Personalizat');converter.custom_limit.setValue(1000)
    with TemporaryDirectory() as folder:
        destination=Path(folder)/'reduced.csv';converter.destination.setText(str(destination))
        converter.start_conversion();assert converter.busy
        wait_for(app,lambda:not converter.busy)
        assert destination.exists(),converter.status.text()
        stats=analyze_source(destination)
        assert stats['points']<=1000
        assert abs(stats['population']-float(eye.w.sum()))<1e-6
        assert converter.open_button.isEnabled()
        converter.open_button.click()
        wait_for(app,lambda:all(p.studio.loading==0 for p in w.panels))
        assert w.tabs.currentIndex()==0
        assert all(len(p.studio.signals)==4 for p in w.panels)
    w.tabs.setCurrentIndex(1);app.processEvents();w.grab().save(str(out/'converter_tab.png'))
    w.close();app.processEvents()
    assert not errors,errors
    print('WORKSPACE OK: 3 independent plots/tables, overlays, drag ordering, splitters, focus, session roundtrip, async converter and population preservation.')


if __name__=='__main__':check()
