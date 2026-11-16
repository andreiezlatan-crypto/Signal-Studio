"""S-parameter customization: real ticks, many annotations, independent state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import copy
from dataclasses import replace
import json
import numpy as np
from PySide6 import QtCore, QtWidgets as Q
from matplotlib.backend_bases import MouseEvent
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.sparameter_customization import new_item, AnnotationEditor, edit_source, plotted_values
from signalstudio.analysis_compare import source_series
from signalstudio.style_presets import capture_style, apply_style
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.appearance import current_appearance, AppearanceSettings
from .check_workspace import wait_for


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    out=Path(__file__).resolve().parents[2]/'teste/rezultate/sparameter_customization';out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temporary:
        tmp=Path(temporary);freq=np.linspace(.01,10,1001);magnitude=-3-freq-25*np.exp(-((freq-4.2)/.3)**2)+1.2*np.sin(freq*15)
        source=tmp/'s21.csv';source.write_text('Freq [GHz],dB(S(2,1))\n'+''.join(f'{x:.12g},{y:.12g}\n' for x,y in zip(freq,magnitude)))
        original=source.read_bytes();errors=[];restored=None
        w=StudioWorkspaceWindow(Studio,tools_directory=tmp/'recovery');w.resize(1740,1100);w.show();s=w.active.studio
        for p in w.panels:p.studio.error=lambda exc:errors.append(str(exc))
        def settle():
            for _ in range(12):app.processEvents()
        def render():s.render_timer.stop();s.render();s.canvas.draw();settle()
        def event(name,x,y):
            px,py=s.ax.transData.transform((x,y));mouse=MouseEvent(name,s.canvas,px,py,button=1)
            s.canvas.callbacks.process(name,mouse)
        try:
            s.load_path(source);wait_for(app,lambda:not s.loading);render();data=s.selected();values=data.sparam_values.copy()
            assert w.active.mode.currentText()=='S-param' and not w.active.mode.isEnabled()
            phase=replace(data,sparam_values=np.exp(1j*np.linspace(2,10,len(freq))),sparam_view='Fază (°)',sparam_phase_unwrap=False)
            np.testing.assert_allclose(plotted_values(phase)[0],source_series(phase,'Fază (°)')[1])
            s.quick_tools.apply_limits(dict(xmin=0,xmax=10,ymin=-45,ymax=5,xstep=.5,ystep=5));render()
            np.testing.assert_allclose(np.diff(s.ax.get_xticks()),.5);np.testing.assert_allclose(np.diff(s.ax.get_yticks()),5)
            np.testing.assert_allclose(s.ax.lines[0].get_ydata(),magnitude,atol=1e-9)
            assert len(s.ax.lines[0].get_xdata())==1001
            s.sparam_x_decimals.setValue(2);render();assert s.ax.xaxis.get_major_formatter()(0)=='0.00'
            assert 'Threshold -20 dB' in [text.get_text() for text in s.ax.get_legend().get_texts()]
            s.sparam_threshold_label.setText('Acceptance limit: {value} dB');s.sparam_threshold_label.editingFinished.emit()
            s.sparam_minimum_label.setText('Notch @ {frequency} GHz');s.sparam_minimum_label.editingFinished.emit();render()
            legend=[text.get_text() for text in s.ax.get_legend().get_texts()]
            assert 'Acceptance limit: -20 dB' in legend and any(label.startswith('Notch @ ') for label in legend)
            s.sparam_threshold_label.setText('Threshold');s.sparam_threshold_label.editingFinished.emit();render()
            assert 'Threshold' in [text.get_text() for text in s.ax.get_legend().get_texts()]
            s.sparam_curve_legend.setChecked(False);render()
            assert data.sparam_parameter not in [text.get_text() for text in s.ax.get_legend().get_texts()]
            s.sparam_curve_legend.setChecked(True)
            s.sparam_minimum_legend.setChecked(False);render()
            assert not any(text.get_text().startswith('Notch @ ') for text in s.ax.get_legend().get_texts())
            assert s.ax.collections and data.sparam_show_minimum
            s.sparam_minimum.setChecked(False);s.sparam_threshold_enabled.setChecked(False);s.sparam_grid.setChecked(False);render()
            assert len(s.ax.lines)==1 and not s.ax.collections
            assert not any(line.get_visible() for line in s.ax.get_xgridlines()+s.ax.get_ygridlines())
            assert 'sparameter_minimum_db' in s.metrics
            s.sparam_grid.setChecked(True);s.sparam_grid_axes.setCurrentText('Doar X');s.sparam_grid_alpha.setValue(.35);render()
            assert any(line.get_visible() for line in s.ax.get_xgridlines()) and not any(line.get_visible() for line in s.ax.get_ygridlines())
            assert s.ax.get_xgridlines()[0].get_alpha()==.35
            s.sparam_legend.setChecked(False);render();assert s.ax.get_legend() is None
            s.quick_tools.history.commit()
            with edit_source(s):
                for i in range(64):
                    item=new_item('Markere',data);item.update(x=.2+i*.15,name=f'M{i+1}',label=False,vertical=False);data.sparam_markers.append(item)
            assert len(data.sparam_markers)==64
            assert not w.panels[1].studio.selected().sparam_markers
            s.quick_tools.history.move(-1);assert len(data.sparam_markers)==0
            s.quick_tools.history.move(1);assert len(data.sparam_markers)==64
            editor=AnnotationEditor(s);editor.show();settle()
            editor.table.setCurrentCell(0,1);editor.duplicate();assert len(data.sparam_markers)==65
            editor.table.setCurrentCell(64,1);editor.remove();assert len(data.sparam_markers)==64
            editor.table.item(0,0).setCheckState(QtCore.Qt.Unchecked);assert not data.sparam_markers[0]['visible']
            replacement=copy.deepcopy(data.sparam_markers[0]);replacement.update(name='Marker editat',color='#55a5ff',visible=True)
            editor.table.setCurrentCell(0,1)
            with patch.object(editor,'configure',return_value=replacement):editor.edit()
            assert data.sparam_markers[0]['name']=='Marker editat'
            editor.grab().save(str(out/'editor.png'));editor.close()
            with edit_source(s):data.sparam_markers=[]
            s.sparam_interactions.set_mode('marker');event('button_press_event',1,-10);render();assert len(data.sparam_markers)==1
            s.sparam_interactions.set_mode(None);event('button_press_event',1,-10);event('motion_notify_event',1.5,-10);event('button_release_event',1.5,-10);render()
            assert abs(data.sparam_markers[0]['x']-1.5)<1e-6
            s.sparam_interactions.set_mode('zone');event('button_press_event',2,-20);event('motion_notify_event',3,-10);event('button_release_event',3,-10);render()
            assert len(data.sparam_zones)==1 and s.sparam_interactions.preview is None
            s.sparam_interactions.set_mode(None)
            with edit_source(s):
                for x,color in ((4.2,'#e46f88'),(7.5,'#54baad')):
                    item=new_item('Markere',data);item.update(x=x,color=color,name='Rezonanță' if x==4.2 else 'Verificare');data.sparam_markers.append(item)
                zone=new_item('Zone colorate',data);zone.update(kind='Dreptunghi',x=3.7,x2=4.7,y=-43,y2=-20,color='#ac8ee8',name='Bandă de interes',legend=True);data.sparam_zones.append(zone)
                guide=new_item('Linii de ghidaj',data);guide.update(kind='Orizontală',y=-20,color='#edbc5d',name='Limită −20 dB',legend=True);data.sparam_guides.append(guide)
                note=new_item('Texte',data);note.update(x=6,y=-27,name='Notă personalizată',font=12,color='#67cbdc');data.sparam_texts.append(note)
            s.sparam_grid_axes.setCurrentText('Ambele');s.sparam_grid_minor.setChecked(True);s.sparam_legend.setChecked(True)
            s.sparam_minimum.setChecked(True);s.sparam_minimum_annotation.setChecked(True);s.sparam_minimum_legend.setChecked(False)
            s.sparam_curve_label.setText('S21 · măsurat');s.sparam_curve_label.editingFinished.emit()
            s.sparam_legend_position.setCurrentText('Sus dreapta');s.sparam_legend_frame.setChecked(False);render()
            assert s.ax.get_legend().get_texts()[0].get_text()=='S21 · măsurat'
            assert len(data.sparam_markers)==3 and len(data.sparam_zones)==2
            minimum_label=next(text for text in s.ax.texts if 'dB' in text.get_text())
            marker_label=next(text for text in s.ax.texts if text.get_text().startswith('Rezonanță'))
            assert not minimum_label.get_window_extent(s.canvas.get_renderer()).overlaps(marker_label.get_window_extent(s.canvas.get_renderer()))
            target=w.panels[1].studio;apply_style(target,capture_style(s),['axes','sparameter'])
            assert target.selected().sparam_x_step_ghz==.5 and len(target.selected().sparam_markers)==3
            target.selected().sparam_markers[0]['name']='Independent'
            assert data.sparam_markers[0]['name']!='Independent'
            for theme in ('blue','white'):
                current_appearance().set_values(AppearanceSettings(theme=theme,font_px=13),persist=False);render()
                w.grab().save(str(out/f'workspace_{theme}.png'))
            colors=[text.get_color() for text in s.ax.texts]
            save=s.figure.savefig
            def check_export(*args,**kwargs):
                assert [text.get_color() for text in s.ax.texts]==colors
                return save(*args,**kwargs)
            with patch.object(s.figure,'savefig',side_effect=check_export):export_figure(s.figure,out/'custom_s21.png',ExportSettings(width=1920,height=1080,dpi=180))
            w.productivity.autosave();saved=json.loads(w.productivity.path.read_text())
            assert saved['session']['workspace']['panels'][0]['session']['sources'][0]['sparam_x_step_ghz']==.5
            restored=StudioWorkspaceWindow(Studio,tools_directory=tmp/'recovery');restored.show()
            for p in restored.panels:p.studio.error=lambda exc:errors.append(str(exc))
            with patch.object(Q.QMessageBox,'warning',side_effect=lambda *args:errors.append(str(args[2]))):restored.productivity.recover()
            assert not errors,errors
            wait_for(app,lambda:not restored.restoring)
            reloaded=restored.panels[0].studio.selected()
            assert reloaded.sparam_markers==data.sparam_markers and reloaded.sparam_zones==data.sparam_zones
            assert reloaded.sparam_x_step_ghz==.5 and reloaded.sparam_y_step==5
            assert reloaded.sparam_minimum_legend is False and reloaded.sparam_legend_frame is False
            assert reloaded.sparam_threshold_label=='Threshold' and reloaded.sparam_minimum_label=='Notch @ {frequency} GHz'
            np.testing.assert_array_equal(values,data.sparam_values);assert source.read_bytes()==original
            assert not errors,errors
            print('S-PARAMETER CUSTOMIZATION OK: X/Y steps, decimals, independent minimum/threshold/legend, effective grid controls, 64+ markers, editable collections, drag interactions, per-plot isolation, presets, recovery, exports and original 1001 samples.')
        finally:
            if restored:restored.close()
            w.close()


if __name__=='__main__':check()
