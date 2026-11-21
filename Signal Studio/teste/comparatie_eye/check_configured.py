"""Configured graphs and remembered channels keep timing, voltage and rendering."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from unittest.mock import patch
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import SignalData
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_compare import ComparisonDialog
from signalstudio.configured_comparison import capture_channel_state
from teste.interfata.check_workspace import wait_for


def redraw(studio):
    studio.render_timer.stop();studio.render();studio.canvas.draw()
    assert 'status' not in studio.metrics,studio.metrics


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    out=Path(__file__).resolve().parents[1]/'rezultate/comparatie_configurata';out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temporary:
        w=StudioWorkspaceWindow(Studio,tools_directory=Path(temporary)/'recovery');w.resize(1900,1200);w.show();app.processEvents()
        dialog=None;errors=[]
        for panel in w.panels:panel.studio.error=lambda error:errors.append(str(error))
        try:
            if '--real' in sys.argv:
                payload=json.loads(Path('/Users/andrei/Desktop/workspace.json').read_text())
                w.load_payload(payload);wait_for(app,lambda:not w.restoring and all(not p.studio.loading for p in w.panels),timeout=60)
                assert not errors,errors
                w.layout_choice.setCurrentText('2 coloane')
                w.panels[0].studio.list.setCurrentRow(2);w.panels[1].studio.list.setCurrentRow(1)
            else:
                t=np.arange(0,80e-9,2e-12)
                data=SignalData('Measured','','waveform',t,.2*np.sin(2*np.pi*t/250e-12),np.ones_like(t),role='Masurat')
                sim=SignalData('Simulated','','waveform',t,.08*np.sin(2*np.pi*t/250e-12),np.ones_like(t),role='Simulat')
                clock=SignalData('Clock','','waveform',t,.5*np.sin(2*np.pi*t/10e-9),np.ones_like(t),role='Referinta / clock')
                for source in (data,sim,clock):w.active.studio.add_signal(source)
                w.layout_choice.setCurrentText('2 coloane')
                for i,panel in enumerate(w.panels[:2]):
                    s=panel.studio;s.list.setCurrentRow(i);s.mode.setCurrentText('Eye diagram');s.ui.setValue(125 if i==0 else 250)
                    s.xunit.setCurrentText('ps' if i==0 else 'ns');s.yunit.setCurrentText('mV' if i==0 else 'V')
                    s.xlabel.setText('Time');s.ylabel.setText('Voltage');s.eye_zero_time.setChecked(False)
                    s.clock.setCurrentIndex(s.clock.findData(2) if i==0 else 0);s.divisions.setValue(80)
                    s.render_style.setCurrentText('Densitate continua');s.channel_eye_heatmap.setChecked(True)
                    s.channel_persistence_ns.setValue(20);s.eye_time_shift_s=25e-12 if i==0 else 50e-12
                    s.xfont.setValue(11+i);s.contrast.setValue(97+i)
                    if i==0:
                        s.markers=[dict(name='Configured marker',t=40e-12,v=0.)]
                        s.regions=[dict(name='Configured region',bounds=[10e-12,50e-12,-.05,.05],color='#d18a37',alpha=.2)]
                    redraw(s);s.ax.set_xlim(0,125 if i==0 else .25);s.ax.set_ylim(-250,250) if i==0 else s.ax.set_ylim(-.1,.1)
                    s.canvas.draw()
            w.activate(w.panels[0]);originals=[]
            for panel in w.panels[:2]:
                redraw(panel.studio);originals.append(safe_json(capture_channel_state(panel.studio)))
            dialog=ComparisonDialog(w);dialog.resize(1400,1050);dialog.show();app.processEvents()
            # Explicitly choose the configured graph selections, including G2.
            a=next(i for i,c in enumerate(dialog.contexts) if c.studio is w.panels[0].studio and c.source is w.panels[0].studio.selected())
            b=next(i for i,c in enumerate(dialog.contexts) if c.studio is w.panels[1].studio and c.source is w.panels[1].studio.selected())
            dialog.a.setCurrentIndex(a);dialog.b.setCurrentIndex(b)
            assert dialog.keep_settings.isChecked() and not dialog.eye_ui.isEnabled()
            assert dialog.export.isEnabled(),dialog.summary.text()
            for mode in ('Suprapus','Separat'):
                dialog.mode.setCurrentText(mode);dialog.canvas.draw();app.processEvents()
                assert dialog.export.isEnabled(),dialog.summary.text()
                result=dialog.result;records=result['configured']
                for i,record in enumerate(records):
                    s=w.panels[i].studio
                    assert record['ui_ps']==s.ui.value()
                    np.testing.assert_allclose(record['xlim'],s.ax.get_xlim())
                    np.testing.assert_allclose(record['ylim'],s.ax.get_ylim())
                main=[ax for ax in dialog.canvas.figure.axes if getattr(ax,'_colorbar',None) is None]
                assert main[0].get_xlabel()==w.panels[0].studio.ax.get_xlabel()
                if '--real' not in sys.argv:
                    assert main[0].patches
                    assert any('Configured marker' in text.get_text() for text in main[0].texts)
                if mode=='Separat' and '--real' not in sys.argv:
                    np.testing.assert_allclose(main[0].get_xlim(),[0,125])
                    np.testing.assert_allclose(main[1].get_xlim(),[0,250])
                    np.testing.assert_allclose(main[1].get_ylim(),[-100,100])
                    assert records[0]['clock']['applied']
                    assert not records[1]['clock']['applied']
                dialog.canvas.figure.savefig(out/(('real_' if '--real' in sys.argv else '')+mode+'.png'),dpi=120)
                for suffix in ('png','pdf','svg'):
                    target=Path(temporary)/(mode+'.'+suffix);dialog.canvas.figure.savefig(target);assert target.stat().st_size>1000
            dialog.mode.setCurrentText('Suprapus');dialog.align_windows.setChecked(True);dialog.canvas.draw()
            dialog.canvas.figure.savefig(out/(('real_' if '--real' in sys.argv else '')+'aligned.png'),dpi=120)
            dialog.common_axes.setChecked(True);dialog.canvas.draw()
            np.testing.assert_allclose(dialog.canvas.figure.axes[0].get_xlim(),w.panels[0].studio.ax.get_xlim())
            dialog.mode.setCurrentText('Separat');dialog.xaxis_mode.setCurrentText('UI');dialog.canvas.draw()
            assert dialog.export.isEnabled(),dialog.summary.text()
            main=[ax for ax in dialog.canvas.figure.axes if getattr(ax,'_colorbar',None) is None]
            np.testing.assert_allclose(main[0].get_xlim(),main[1].get_xlim())
            assert all('[UI]' in ax.get_xlabel() and '1 UI =' in ax.get_xlabel() for ax in main)
            assert dialog.result['normalized_ui']
            dialog.canvas.figure.savefig(out/'normalized_ui.png',dpi=120)
            dialog.xaxis_mode.setCurrentText('Fereastră (%)');dialog.canvas.draw()
            main=[ax for ax in dialog.canvas.figure.axes if getattr(ax,'_colorbar',None) is None]
            for ax in main:
                np.testing.assert_allclose(ax.get_xlim(),[0,100])
                assert '[%]' in ax.get_xlabel()
                assert len(ax.lines)+len(ax.collections)+len(ax.images)>0
            assert dialog.result['normalized_window']
            dialog.canvas.figure.savefig(out/'normalized_window.png',dpi=120)
            for option,reference in (('A pe axa B (artificial)','B'),('B pe axa A (artificial)','A')):
                dialog.xaxis_mode.setCurrentText(option);dialog.canvas.draw()
                assert dialog.export.isEnabled(),dialog.summary.text()
                main=[ax for ax in dialog.canvas.figure.axes if getattr(ax,'_colorbar',None) is None]
                reference_record=dialog.result['configured'][0 if reference=='A' else 1]
                for ax in main:np.testing.assert_allclose(ax.get_xlim(),reference_record['xlim'])
                assert dialog.result['time_mapping']['reference']==reference
                assert 'ARTIFICIAL' in dialog.summary.text()
                dialog.canvas.figure.savefig(out/f'artificial_reference_{reference}.png',dpi=120)
            dialog.grab().save(str(out/'artificial_axis_dialog.png'))
            from signalstudio.plot_presentation import main_axes
            from signalstudio.export_settings import ExportSettings,export_figure
            from signalstudio.export_dialog import ExportDialog
            dialog.presentation.preset.setCurrentText('Curat: grafic și axe');dialog.canvas.draw()
            assert len(dialog.figure.axes)==2
            for ax in main_axes(dialog.figure):
                assert not ax.title.get_visible() and (ax.get_legend() is None or not ax.get_legend().get_visible())
                assert 'Artificial' not in ax.get_xlabel()
            assert 'ARTIFICIAL' in dialog.summary.text()
            dialog.grab().save(str(out/'clean_comparison_dialog.png'))
            dialog.presentation.preset.setCurrentText('Complet');dialog.canvas.draw()
            report=dialog.export_report_context()
            settings=ExportSettings(width=1920,height=1440,dpi=150,title=False,colorbar=False,info=False,
                x_font_px=24,y_font_px=24,legend_font_px=22,legend_fields=['name'],legend_position='upper left')
            options=ExportDialog(settings,dialog,report=report)
            assert options.values()==settings
            assert options.preview_button.isEnabled()
            def preview_exec(child):
                assert any(label.pixmap() is not None and not label.pixmap().isNull() for label in child.findChildren(Q.QLabel))
                return Q.QDialog.Accepted
            with patch.object(Q.QDialog,'exec',preview_exec),patch.object(Q.QMessageBox,'warning',side_effect=AssertionError('Comparison preview failed')):
                options.preview()
            options.close()
            for suffix in ('png','pdf','svg'):
                from dataclasses import replace
                export_figure(dialog.figure,out/f'comparison_clean.{suffix}',replace(settings,format=suffix),report)
            settings=replace(settings,legend_outside=True,measurements_table=True,measurement_detail='custom',measurement_keys=['peak_to_peak_v'],table_font_px=18)
            export_figure(dialog.figure,out/'comparison_external_legend.png',settings,report)
            with patch.object(ExportDialog,'exec',return_value=Q.QDialog.Accepted),patch.object(Q.QFileDialog,'getSaveFileName',return_value=(str(Path(temporary)/'dialog_export.png'),'')):
                dialog.save()
            assert (Path(temporary)/'dialog_export.png').is_file()
            for i,panel in enumerate(w.panels[:2]):assert safe_json(capture_channel_state(panel.studio))==originals[i]
            if '--real' not in sys.argv:
                # Single visible graph: remembered channels retain independent UI/clock.
                s=w.panels[0].studio;s.list.setCurrentRow(1);s.mode.setCurrentText('Eye diagram');s.ui.setValue(250);s.clock.setCurrentIndex(0);redraw(s)
                dialog.close();w.layout_choice.setCurrentText('1 grafic');w.panels[1].user_selected=False
                dialog=ComparisonDialog(w)
                a=next(i for i,c in enumerate(dialog.contexts) if c.studio is s and c.source.channel==1)
                b=next(i for i,c in enumerate(dialog.contexts) if c.studio is s and c.source.channel==2)
                dialog.a.setCurrentIndex(a);dialog.b.setCurrentIndex(b)
                assert dialog.export.isEnabled(),dialog.summary.text()
                records=dialog.result['configured'];assert records[0]['ui_ps']==125 and records[1]['ui_ps']==250,records
                assert records[0]['clock']['applied'] and not records[1]['clock']['applied']
                assert s.selected().channel==2 and s.ui.value()==250
            assert not errors,errors
            print('CONFIGURED COMPARISON OK: independent UI, external clock, persistence, shifts, ranges, units, rendering, exports and unchanged source graphs; remembered channels work with one graph.')
        finally:
            if dialog:dialog.close()
            w.close();app.processEvents()


if __name__=='__main__':check()
