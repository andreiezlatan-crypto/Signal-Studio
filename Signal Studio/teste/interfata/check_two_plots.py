"""Two-panel layouts, reversible closing, persistence and Ansys eye import UI."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio, ImportDialog, safe_json
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path(__file__).resolve().parents[2];out=root/'teste'/'rezultate'/'doua_grafice';out.mkdir(parents=True,exist_ok=True)
    w=StudioWorkspaceWindow(Studio);w.show();app.processEvents();errors=[]
    for panel in w.panels:panel.studio.error=lambda error:errors.append(str(error))
    for column in ('2','3'):w.panels[0].studio.add_signal(load_signal(root/'examples/waveform_data.csv',voltage_column=column,name='Channel '+column))
    for panel in w.panels:panel.studio.render_timer.stop();panel.studio.render()
    w.layout_choice.setCurrentText('3 coloane');w.activate(w.panel(2))
    w.panel(2).close_button.click();app.processEvents()
    assert w.closed=={2} and w.base_numbers()==[1,3]
    assert w.layout_choice.currentText()=='2 coloane'
    assert w.panel(2).isHidden() and w.active.number in (1,3)
    assert all(len(p.studio.signals)==2 for p in w.panels)
    w.close_panel(w.panel(1));assert w.base_numbers()==[3]
    w.close_panel(w.panel(3));assert w.base_numbers()==[3] and 3 not in w.closed
    w.show_panel(2);assert w.base_numbers()==[3,2]
    w.layout_choice.setCurrentText('2 randuri');assert w.base_numbers()==[3,2]
    w.close_panel(w.panel(2));assert w.base_numbers()==[3]
    w.show_panel(1);assert w.base_numbers()==[3,1]
    w.layout_choice.setCurrentText('3 coloane');assert len(w.base_numbers())==3 and not w.closed
    w.close_panel(w.panel(1));assert w.base_numbers()==[3,2]
    payload=safe_json(w.session_payload());(out/'two_panel_session.json').write_text(json.dumps(payload))
    app.processEvents();w.grab().save(str(out/'two_panels.png'))
    restored=StudioWorkspaceWindow(Studio);restored.show();app.processEvents()
    for panel in restored.panels:panel.studio.error=lambda error:errors.append(str(error))
    restored.load_payload(payload);wait_for(app,lambda:not restored.restoring)
    assert restored.closed=={1} and restored.base_numbers()==[3,2]
    assert restored.panel(1).isHidden() and not restored.panel(2).isHidden()
    restored.show_panel(1);assert len(restored.base_numbers())==3
    restored.close()
    with TemporaryDirectory() as folder:
        path=Path(folder)/'WRITE.csv'
        path.write_text('"Time [us]","AEYEPROBE(DQ0_rx_eye) [V]"\n'+''.join(f'{i*.000078125:.12g},{1.5 if i%32<16 else .25}\n' for i in range(128)))
        dialog=ImportDialog(path,w.active.studio)
        assert dialog.kind.currentText()=='Ansys Eye (din waveform)'
        dialog.eye_ui.setValue(2500)
        options=dialog.options();assert options['eye_ui_ps']==2500 and options['kind']=='ansys_eye'
        data=load_signal(path,**options)
        target=w.active.studio;target.add_signal(data)
        assert target.mode.currentText()=='Eye diagram' and target.ui.value()==2500
        target.render_timer.stop();target.render()
        assert target.metrics['histogram_bins_x']==32,target.metrics
        assert data.v.min()==.25 and data.v.max()==1.5
        target.ui.setValue(3000);target.select_signal();assert target.ui.value()==3000
        dialog.close()
    w.close();app.processEvents();assert not errors,errors
    print('TWO PLOTS OK: 2 rows/columns, close 3->2->1, reopen, persistence, Ansys import/UI/native time resolution.')


if __name__=='__main__':check()
