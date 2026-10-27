"""Dedicated Population tab: required UI, background generation and eye reopening."""
from pathlib import Path
import copy
from tempfile import TemporaryDirectory
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path(__file__).resolve().parents[2];out=root/'teste'/'rezultate'/'creare_population';out.mkdir(parents=True,exist_ok=True)
    w=StudioWorkspaceWindow(Studio);w.show();app.processEvents();errors=[]
    for p in w.panels:p.studio.error=lambda error:errors.append(str(error))
    for column in ('2','3'):w.active.studio.add_signal(load_signal(root/'examples/waveform_data.csv',voltage_column=column))
    w.panel(2).studio.ui.setValue(800)
    assert w.tabs.tabText(2)=='Creare Population'
    w.tabs.setCurrentIndex(2);tab=w.population
    with TemporaryDirectory() as folder:
        source=Path(folder)/'WRITE.csv';destination=Path(folder)/'WRITE_eye_population.csv'
        source.write_text('Time [us],AEYEPROBE(DQ0) [V]\n'+''.join(f'{i*.000078125:.12g},{1.5 if i%32<16 else .25}\n' for i in range(128)))
        before=source.read_bytes();tab.set_source(source)
        assert tab.editor.channel.currentData()=='2'
        assert tab.editor.destination.text().endswith('_eye_population.csv')
        tab.editor.destination.setText(str(destination));tab.start()
        assert not tab.busy and not destination.exists()
        assert 'UI' in tab.status.text()
        tab.ui_input.setText('2.5e-9');tab.apply_calculator();assert tab.ui.value()==2500
        assert tab.window.currentData()==2 and '5 ns' in tab.window_info.text()
        assert tab.alignment.currentData()=='central'
        tab.bins_y.setValue(16);tab.start();assert tab.busy
        wait_for(app,lambda:not tab.busy)
        assert destination.exists(),tab.status.text()
        assert tab.last_result['population_total']==128 and tab.last_result['rows']==1024
        assert source.read_bytes()==before
        assert tab.open_button.isEnabled()
        data=load_signal(destination);assert data.kind=='eye' and data.w.sum()==128
        assert data.initial_view['time_start_ps']==-1250 and data.t.min()<0
        state=tab.settings_payload()
        viewer=w.active.studio
        viewer.center.setValue(0);viewer.tdiv.setValue(.4)
        viewer.ycenter.setValue(0);viewer.vdiv.setValue(.2)
        viewer.auto_view.setChecked(False);viewer.auto_y.setChecked(False)
        tab.open_button.click()
        wait_for(app,lambda:all(p.studio.loading==0 for p in w.panels))
        assert w.tabs.currentIndex()==0 and w.active.studio.selected().kind=='eye'
        assert w.active.studio.ui.value()==2500
        assert not w.active.studio.auto_view.isChecked() and not w.active.studio.auto_y.isChecked()
        w.active.studio.render_timer.stop();w.active.studio.render()
        assert abs(w.active.studio.ax.get_xlim()[0]+2)<1e-9
        assert abs(w.active.studio.ax.get_xlim()[1]-2)<1e-9
        w.active.studio.reset_view()
        assert abs(w.active.studio.ax.get_xlim()[0]+1.25)<1e-9
        assert abs(w.active.studio.ax.get_xlim()[1]-3.75)<1e-8,w.active.studio.ax.get_xlim()
        assert w.active.studio.eye_center.value()==1250
        assert w.panel(2).studio.ui.value()==800
        legacy=copy.deepcopy(w.session_payload())
        for item in legacy['workspace']['panels']:
            selected=item['session']['sources'][item['session']['selected_index']]
            if selected['path']==str(destination.resolve()):
                item['limits']={'x':[0,5],'y':[.4,1.4]}
                item['session']['view']['auto']=False;item['session']['view']['auto_y']=False
                item['session']['view']['center_ns']=0;item['session']['view']['time_div_ns']=.4
            for source_record in item['session']['sources']:
                if source_record['path']==str(destination.resolve()):
                    hint=source_record['initial_view'];hint.pop('generation_sha256',None);hint.pop('axis_mode',None);hint['time_start_ps']=0
        restored=StudioWorkspaceWindow(Studio);restored.show();app.processEvents()
        for panel in restored.panels:panel.studio.error=lambda error:errors.append(str(error))
        restored.load_payload(legacy);wait_for(app,lambda:not restored.restoring)
        assert not restored.active.studio.auto_view.isChecked()
        assert abs(restored.active.studio.ax.get_xlim()[0]+2)<1e-8
        assert abs(restored.active.studio.ax.get_xlim()[1]-2)<1e-8
        restored.active.studio.reset_view()
        assert abs(restored.active.studio.ax.get_xlim()[0]+1.25)<1e-8
        assert abs(restored.active.studio.ax.get_xlim()[1]-3.75)<1e-8
        restored.close()
        tab.ui.setValue(3000);tab.restore_settings(state);assert tab.ui.value()==2500
        w.tabs.setCurrentIndex(2);app.processEvents();w.grab().save(str(out/'signalstudio.population_tab.png'))
    w.close();app.processEvents();assert not errors,errors
    print('POPULATION TAB OK: independent tab, explicit UI, real counts, preserved source, background job, settings and eye import.')


if __name__=='__main__':check()
