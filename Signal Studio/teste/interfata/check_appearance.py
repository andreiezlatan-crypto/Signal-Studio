"""Three themes, one settings scroll, tick presets and custom exports on live Qt graphs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace,asdict
from unittest.mock import patch
import numpy as np
from PySide6 import QtCore,QtGui,QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.app_settings import AppSettingsDialog
from signalstudio.axis_scales import AxisScalesDialog
from signalstudio.export_dialog import ExportDialog
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.appearance import AppearanceSettings, THEMES


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio)
    manager=app.studio_appearance;previous=manager.values;old_store=manager.store
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/aspect';out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as folder:
        manager.store=QtCore.QSettings(str(Path(folder)/'preferences.ini'),QtCore.QSettings.IniFormat)
        try:
            manager.set_values(AppearanceSettings(),persist=False);w.resize(1480,980);w.show();app.processEvents()
            assert w.tabs.cornerWidget(QtCore.Qt.TopRightCorner) is w.header_actions
            assert w.preferences_button.isVisible() and w.preferences_button.text()=='Setări aplicație'
            assert w.help_button.isVisible() and w.help_button.text()=='Ajutor'
            assert w.help_action in w.productivity.menu.actions()
            for width in (1480,1100):
                w.resize(width,980);app.processEvents()
                for button in (w.help_button,w.preferences_button):
                    assert button.visibleRegion().boundingRect().contains(button.rect()),'Header action clipped'
                w.grab().save(str(out/f'help_visible_{width}.png'))
            with patch.object(w.active.studio,'show_help') as opened:
                w.help_button.click();opened.assert_called_once_with(context=True)
            with patch.object(w.active.studio,'show_help') as opened:
                w.help_action.trigger();opened.assert_called_once_with(context=True)
            w.help_button.click();app.processEvents()
            assert w.active.studio.help_window.isVisible()
            w.active.studio.help_window.grab().save(str(out/'help_opened.png'))
            w.active.studio.help_window.close();app.processEvents()
            w.resize(1480,980);app.processEvents()
            assert w.preferences_action in w.productivity.menu.actions()
            with patch.object(AppSettingsDialog,'exec',return_value=Q.QDialog.Rejected) as opened:
                w.preferences_button.click();opened.assert_called_once()
            s=w.panel(1).studio;s.add_signal(load_signal(root/'examples/eye_grid.csv',kind='eye'));s.render_timer.stop();s.render()
            s.ax.set_xlim(-.1,.6);s.ax.set_ylim(-.5,.5)
            limits=s.ax.get_xlim(),s.ax.get_ylim();t=s.selected().t.copy();v=s.selected().v.copy();stats=s.metrics.copy()
            prefs=AppSettingsDialog(w)
            for theme in ('blue','white','black'):
                prefs.theme.setCurrentIndex(prefs.theme.findData(theme))
                for _ in range(3):app.processEvents()
                s.render_timer.stop();s.render();app.processEvents()
                np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
                np.testing.assert_array_equal(s.selected().t,t);np.testing.assert_array_equal(s.selected().v,v)
                assert s.metrics==stats
                np.testing.assert_allclose(s.ax.get_facecolor()[:3],QtGui.QColor(THEMES[theme]['plot']).getRgbF()[:3])
                w.grab().save(str(out/f'theme_{theme}.png'))
            prefs.font_size.setValue(14);prefs.icon_size.setValue(20);app.processEvents()
            assert manager.values.font_px==14 and manager.values.icon_size==20
            manager.set_values(replace(manager.values,grid_mode='none'));s.render_timer.stop();s.render()
            assert not any(line.get_visible() for line in s.ax.get_xgridlines())
            manager.set_values(replace(manager.values,grid_mode='cross'));s.render_timer.stop();s.render()
            assert sum((line.get_gid() or '').startswith('ss-grid-cross') for line in s.ax.lines)==2
            manager.set_values(replace(manager.values,theme='blue',grid_mode='full'))
            prefs.show();app.processEvents();prefs.grab().save(str(out/'appearance_settings.png'));prefs.close()
            assert len(s.settings_widget.findChildren(Q.QScrollArea))==1,'Nested settings scroll'
            s.settings_search.setText('font');app.processEvents()
            assert s.settings_sections['Titlu, fonturi și export'].isVisible()
            assert s.display_panel.tabs.count()==3
            assert s.display_panel.tabs.currentWidget().isAncestorOf(s.xfont)
            assert not s.settings_sections['UI, clock și sincronizare eye'].isVisible()
            s.settings_search.clear();app.processEvents()
            scales=AxisScalesDialog(s);scales.x_step_preset.setCurrentIndex(scales.x_step_preset.findData(.25))
            scales.y_step_preset.setCurrentIndex(scales.y_step_preset.findData(.1));assert scales.apply_values()
            assert s.axis_tick_steps==dict(x_ns=.25,y_v=.1);scales.close()
            s.render_timer.stop();s.render();s.markers=[dict(name='M1',t=.1e-9,v=.1)];s.render()
            settings=ExportSettings(width=2560,height=1440,legend_outside=True,measurements_table=True,markers_table=True,
                                    measurement_detail='custom',measurement_keys=['peak_to_peak_v','eye_height_observed_v','eye_hist_jitter_pp_s'],
                                    legend_fields=['channel','name'],axis_font_px=24,title_font_px=30,legend_font_px=20,table_font_px=20,marker_font_px=18)
            save=s.figure.savefig
            def inspect(*args,**kwargs):
                s.figure.canvas.draw();renderer=s.figure.canvas.get_renderer()
                xlabel=s.ax.xaxis.label.get_window_extent(renderer)
                footer=s.figure.axes[-1].get_window_extent(renderer)
                assert xlabel.y0>footer.y1,('X label overlaps marker table',xlabel,footer)
                return save(*args,**kwargs)
            with patch.object(s.figure,'savefig',side_effect=inspect):export_figure(s.figure,out/'custom_report.png',settings,s.export_report_context())
            np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
            dialog=ExportDialog(settings,s,report=s.export_report_context());dialog.show();app.processEvents()
            assert dialog.values()==settings
            def preview_exec(child):
                assert any(not label.pixmap().isNull() for label in child.findChildren(Q.QLabel) if label.pixmap() is not None)
                return Q.QDialog.Accepted
            with patch.object(Q.QDialog,'exec',preview_exec):dialog.preview()
            dialog.grab().save(str(out/'custom_export_settings.png'));dialog.close()
            assert AppearanceSettings.from_dict(asdict(manager.values))==manager.values
            assert ExportSettings.from_dict(s.session_payload()['export_settings'])==s.export_settings
            print('APPEARANCE OK: 3 themes, UI/font/icon preferences, grid modes, one settings scroll/search, X/Y step presets, custom rows/legend/fonts, preview and unchanged data/manual scales.')
        finally:
            manager.store=old_store;manager.set_values(previous,persist=False);w.close();app.processEvents()


if __name__=='__main__':check()
