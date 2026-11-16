"""Exercise all seven productivity additions with real Qt and file roundtrips."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from dataclasses import replace
from PIL import Image
from unittest.mock import patch
import numpy as np
from PySide6 import QtCore, QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.analysis_compare import compare_sources, ComparisonDialog
from signalstudio.style_presets import capture_style, apply_style, StyleDialog
from signalstudio.workspace_tools import export_batch
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/productivity';out.mkdir(parents=True,exist_ok=True)
    errors=[]
    with TemporaryDirectory() as temporary:
        tmp=Path(temporary)
        w=StudioWorkspaceWindow(Studio,tools_directory=tmp/'recovery');w.resize(1700,1100);w.show()
        restored=None
        for panel in w.panels:panel.studio.error=lambda error:errors.append(str(error))
        def settle():
            for _ in range(12):app.processEvents()
        def render(s):s.render_timer.stop();s.render();s.canvas.draw();settle()
        try:
            files=[]
            for label,offset in (('measured',0),('simulated',.1)):
                path=tmp/(label+'.csv');path.write_text('Time_s,Voltage_V\n'+''.join(f'{i*1e-9},{i*.02+offset}\n' for i in range(20)))
                files.append(path);data=load_signal(path,name=label);data.role='Masurat' if offset==0 else 'Simulat';w.active.studio.add_signal(data)
            p=w.panels[0];s=p.studio;s.list.setCurrentRow(0);render(s);p.tools.history.commit()
            original=s.signals[0].v.copy();unaffected=w.panels[1].studio.signals[0].line_width
            before=s.selected().line_width;s.line_width.setValue(2.6);render(s);p.tools.history.commit()
            assert p.tools.history.can_move(-1)
            p.tools.history.move(-1);assert s.selected().line_width==before,(s.selected().line_width,before)
            p.tools.history.move(1);assert s.selected().line_width==2.6
            assert w.panels[1].studio.signals[0].line_width==unaffected
            s.offset.setValue(500);render(s);p.tools.history.commit();assert s.selected().offset==500e-12
            p.tools.history.move(-1);assert s.selected().offset==0
            s.markers=[dict(name='Test',t=2e-9,v=.04)]
            s.regions=[dict(name='Zonă',bounds=[1e-9,3e-9,0,.1],color='#e8a23c',alpha=.2)]
            render(s);p.tools.history.commit();p.tools.history.move(-1)
            assert not s.regions and not s.markers
            p.tools.width.setValue(1.8);assert s.selected().line_width==1.8
            p.tools.apply_limits(dict(xmin=0,xmax=8,ymin=-.1,ymax=.4));render(s)
            try:p.tools.apply_limits(dict(xmin=8,xmax=0,ymin=-.1,ymax=.4))
            except ValueError:pass
            else:raise AssertionError('Invalid limits accepted')
            np.testing.assert_allclose(s.ax.get_xlim(),[0,8]);np.testing.assert_allclose(s.ax.get_ylim(),[-.1,.4])
            p.tools.set_cursor('A',2.1);p.tools.set_cursor('B',6.2);p.tools.history.commit()
            assert s.selected().ab_cursors=={'A':{'index':2},'B':{'index':6}}
            assert 'ΔX=4 ns' in p.tools.readout.text(),p.tools.readout.text()
            assert 'ΔY=0.08 V' in p.tools.readout.text()
            assert not w.panels[1].studio.signals[0].ab_cursors
            result=compare_sources(s.signals[0],s.signals[1]);np.testing.assert_allclose(result['rmse'],.1)
            try:compare_sources(s.signals[0],replace(s.signals[1],offset=1.))
            except ValueError:pass
            else:raise AssertionError('Non-overlapping sources accepted')
            assert np.array_equal(result['xa'],s.signals[0].t)
            dialog=ComparisonDialog(w);dialog.show();settle()
            for mode in ('Suprapus','Separat','Diferență'):
                dialog.mode.setCurrentText(mode);settle();assert dialog.export.isEnabled(),dialog.summary.text()
            dialog.grab().save(str(out/'comparison.png'));dialog.close()
            style=capture_style(s);target=w.panels[1].studio;target.list.setCurrentRow(0);render(target)
            target.ui.setValue(750);offset=target.selected().offset
            apply_style(target,style,['line','fonts','axes'])
            assert target.selected().line_width==1.8 and target.ui.value()==750 and target.selected().offset==offset
            np.testing.assert_allclose(target.ax.get_xlim(),[0,8])
            preset=StyleDialog(w);preset.store=QtCore.QSettings(str(tmp/'presets.ini'),QtCore.QSettings.IniFormat);preset.saved={}
            preset.name.setText('Test articol');preset.save();assert 'Test articol' in preset.saved
            stored=json.loads(preset.store.value('presentation/presets'));assert stored['Test articol']['line']['line_width']==1.8
            preset.close()
            print('presets OK',flush=True)
            spfile=tmp/'s21.csv';spfile.write_text('Freq [GHz],dB(S(2,1))\n'+''.join(f'{i*.1},{-i*.5}\n' for i in range(1,31)))
            s.load_path(spfile);wait_for(app,lambda:not s.loading);assert s.selected().kind=='sparameter';render(s)
            sp=s.selected();np.testing.assert_allclose(compare_sources(sp,replace(sp,sparam_values=sp.sparam_values*10**(-2/20)))['rmse'],2)
            try:compare_sources(sp,replace(sp,sparam_parameter='S12'))
            except ValueError:pass
            else:raise AssertionError('Different S-parameters accepted')
            assert p.tools.spview.isVisible() and not p.tools.xunit.isVisible()
            p.tools.apply_limits(dict(xmin=.2,xmax=2.2,ymin=-30,ymax=0));render(s)
            np.testing.assert_allclose(s.ax.get_xlim(),[.2,2.2]);assert s.selected().sparam_auto_x is False
            p.tools.apply_limits(dict(xmin=0,xmax=2.2,ymin=-30,ymax=0));render(s);assert s.ax.get_xlim()[0]==0
            p.tools.apply_limits(dict(xmin=.2,xmax=2.2,ymin=-30,ymax=0));render(s)
            p.tools.set_cursor('A',1.02);p.tools.set_cursor('B',1.97);assert 'GHz' in p.tools.readout.text() and 'dB' in p.tools.readout.text()
            s.sparam_zone.setChecked(True);s.sparam_zone_start.setValue(.4);s.sparam_zone_end.setValue(1.2);render(s)
            s.sparam_marker_size.setValue(8);render(s)
            try:apply_style(s,style,['axes'])
            except ValueError:pass
            else:raise AssertionError('Incompatible axes accepted')
            assert w.productivity.autosave()
            print('autosave OK',flush=True)
            saved=json.loads(w.productivity.path.read_text());assert saved['session']['workspace']['panels'][0]['session']['sources'][-1]['sparam_marker_size']==8
            w.productivity.store=QtCore.QSettings(str(tmp/'recent.ini'),QtCore.QSettings.IniFormat)
            w.productivity.record_recent(files[0]);w.productivity.fill_recent();assert w.productivity.recent.actions()
            restored=StudioWorkspaceWindow(Studio,tools_directory=tmp/'recovery');restored.show()
            for panel in restored.panels:panel.studio.error=lambda error:errors.append(str(error))
            with patch.object(Q.QMessageBox,'warning',side_effect=lambda *args:errors.append(str(args[2]))):restored.productivity.recover()
            assert not errors,errors
            wait_for(app,lambda:not restored.restoring and all(not p.studio.loading for p in restored.panels))
            print('recovery OK',flush=True)
            rs=restored.panels[0].studio;assert rs.selected().kind=='sparameter'
            assert rs.selected().sparam_marker_size==8 and rs.selected().sparam_zone_enabled
            assert rs.selected().ab_cursors==s.selected().ab_cursors
            np.testing.assert_allclose(rs.ax.get_xlim(),[.2,2.2])
            s.list.setCurrentRow(0);render(s);target.list.setCurrentRow(1);render(target)
            limits_before=(s.ax.get_xlim(),target.ax.get_xlim());data_before=s.signals[0].v.copy()
            folder=export_batch(w,tmp,[p,w.panels[1]],common_axes=True,pair=(s.signals[0],s.signals[1]),size=(1200,800),dpi=100)
            print('batch OK',flush=True)
            assert (folder/'raport.pdf').stat().st_size>1000
            for name in ('G1.png','G2.png','comparatie_suprapusa.png','comparatie_separata.png','diferenta.png','manifest.json'):assert (folder/name).is_file(),name
            with Image.open(folder/'G1.png') as image:assert image.size==(1200,800)
            manifest=json.loads((folder/'manifest.json').read_text());assert manifest['graphs'][0]['xlim']==manifest['graphs'][1]['xlim']
            np.testing.assert_allclose(s.ax.get_xlim(),limits_before[0]);np.testing.assert_allclose(target.ax.get_xlim(),limits_before[1])
            np.testing.assert_array_equal(data_before,s.signals[0].v);np.testing.assert_array_equal(original,s.signals[0].v)
            for name in ('G1.png','comparatie_suprapusa.png','diferenta.png'):
                (out/name).write_bytes((folder/name).read_bytes())
            settle();w.grab().save(str(out/'workspace.png'))
            assert len(p.tools.artists)==6
            saved_before=w.productivity.path.read_bytes()
            while s.signals:s.remove_channel(s.signals[-1].channel)
            assert w.productivity.autosave() is False
            assert w.productivity.path.read_bytes()==saved_before
            assert not errors,errors
            print('PRODUCTIVITY OK: quick controls, independent undo/redo, snapped cursors, original-sample comparison, selective presets, atomic recovery, S-parameter session roundtrip, batch PNG/PDF and restored viewports/data.')
        finally:
            if restored:restored.close()
            w.close()


if __name__=='__main__':check()
