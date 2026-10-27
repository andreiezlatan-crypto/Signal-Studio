"""Per-plot row selection, hidden N/A, exact fonts, themes and session restoration."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.table_preferences_dialog import TablePreferencesDialog
from signalstudio.table_view import TablePreferences
from signalstudio.export_dialog import ExportDialog
from signalstudio.export_settings import ExportSettings, export_figure


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio);restored=None
    appearance=app.studio_appearance;old_appearance=appearance.values
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/tabele_fonturi';out.mkdir(parents=True,exist_ok=True)
    try:
        w.show();s=w.panel(1).studio;s.add_signal(load_signal(root/'examples/eye_grid.csv',kind='eye'))
        s.render_timer.stop();s.render();app.processEvents()
        data=s.selected();raw=data.w.copy();metrics=s.table_metrics.copy()
        def table_values():return [w.panel(1).table.item(i,1).text() for i in range(w.panel(1).table.rowCount())]
        assert not any(v.startswith('N/A') for v in table_values())
        for i in range(s.characteristics.tree.topLevelItemCount()):
            parent=s.characteristics.tree.topLevelItem(i)
            assert all(parent.child(j).text(1)!='N/A' for j in range(parent.childCount()))
        s.table_preferences=TablePreferences(False);s.apply_table_preferences()
        assert any(s.characteristics.tree.topLevelItem(i).child(j).text(1)=='N/A'
                   for i in range(s.characteristics.tree.topLevelItemCount()) for j in range(s.characteristics.tree.topLevelItem(i).childCount()))
        s.ax.set_xlim(-1,1);s.ax.set_ylim(-.8,.8);bounds=s.ax.get_xlim(),s.ax.get_ylim()
        dialog=TablePreferencesDialog(s);dialog.hide_na.setChecked(True);dialog.custom.setChecked(True)
        dialog.keys=['peak_to_peak_v','eye_height_3sigma_v'];dialog.fonts['xfont'].setValue(14);dialog.fonts['yfont'].setValue(22)
        dialog.fonts['legend_font'].setValue(16);dialog.fonts['mfont'].setValue(18);dialog.fonts['table_font'].setValue(20)
        dialog.apply_values();s.markers=[dict(name='M1',t=0,v=.1)];s.render_timer.stop();s.render();app.processEvents()
        assert w.panel(1).table.rowCount()==2 and s.metric_table.rowCount()==2
        assert s.ax.xaxis.label.get_fontsize()==14 and s.ax.yaxis.label.get_fontsize()==22
        assert s.ax.get_legend().get_texts()[0].get_fontsize()==16
        assert any(artist.get_fontsize()==18 for artist in s.marker_artists if hasattr(artist,'get_fontsize'))
        assert w.panel(1).table.property('studio_fixed_font_px')==20
        assert w.panel(1).table.verticalHeader().defaultSectionSize()>=36
        np.testing.assert_array_equal(raw,data.w);assert metrics==s.table_metrics
        np.testing.assert_allclose(s.ax.get_xlim(),bounds[0]);np.testing.assert_allclose(s.ax.get_ylim(),bounds[1])
        assert w.panel(2).studio.table_preferences.selected_keys is None and w.panel(2).studio.table_font.value()==0
        appearance.set_values(replace(old_appearance,font_px=16),persist=False);app.processEvents();appearance.apply_all()
        assert 'font-size:20px' in w.panel(1).table.styleSheet()
        assert w.panel(1).table.font().pixelSize()==20
        dialog.show();app.processEvents();dialog.grab().save(str(out/'setari_tabel_fonturi.png'));dialog.close()
        w.grab().save(str(out/'tabel_selectat_fonturi.png'))
        payload=s.session_payload();restored=Studio();restored.load_session_payload(payload)
        deadline=time.monotonic()+10
        while restored.loading and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
        assert not restored.loading
        restored.render_timer.stop();restored.render()
        assert restored.table_preferences==s.table_preferences
        assert restored.table_font.value()==20 and restored.xfont.value()==14 and restored.yfont.value()==22
        assert restored.metric_table.rowCount()==2
        # Export has independent physical pixel sizes and restores on-screen point sizes.
        settings=ExportSettings(x_font_px=20,y_font_px=30,legend_font_px=18,marker_font_px=18,table_font_px=18,
                                measurements_table=True,legend_outside=True,markers_table=True)
        export_figure(s.figure,out/'export_fonturi_separate.png',settings,s.export_report_context())
        assert s.ax.xaxis.label.get_fontsize()==14 and s.ax.yaxis.label.get_fontsize()==22
        legacy=ExportSettings(axis_font_px=24);ed=ExportDialog(legacy,s);assert ed.values()==legacy;ed.close()
        empty=TablePreferences(True,[]);s.table_preferences=empty;s.apply_table_preferences();assert w.panel(1).table.rowCount()==0
        assert s.table_metrics==metrics
        print('TABLE/FONT GUI OK: default hidden N/A, selectable rows, valid zero semantics, per-plot X/Y/legend/marker/table fonts, theme scaling, session roundtrip and independent export sizes.')
    finally:
        appearance.set_values(old_appearance,persist=False)
        if restored is not None:restored.close()
        w.close();app.processEvents()


if __name__=='__main__':check()
