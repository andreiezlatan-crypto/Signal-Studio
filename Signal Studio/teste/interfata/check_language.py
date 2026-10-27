"""Switch language without changing analysis values, session identifiers or file data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np
from PySide6 import QtCore,QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.app_settings import AppSettingsDialog
from signalstudio.export_dialog import ExportDialog
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.help_center import HelpCenter, search_articles
from signalstudio.localization import tr
from signalstudio.studio_theme import PATHS, icon
from signalstudio.analysis_core import load_signal


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    w=StudioWorkspaceWindow(Studio);manager=app.studio_language;previous=manager.code
    original_settings=manager.settings
    out=Path(__file__).resolve().parents[2]/'teste/rezultate/localizare';out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temporary:
        manager.settings=QtCore.QSettings(str(Path(temporary)/'preferences.ini'),QtCore.QSettings.IniFormat)
        try:
            manager.set_language('ro',persist=False);w.show();app.processEvents()
            s=w.panel(1).studio
            s.add_signal(load_signal(Path(__file__).resolve().parents[2]/'examples'/'eye_grid.csv',kind='eye'))
            s.render_timer.stop();s.render()
            original=[(signal,signal.t.copy(),signal.v.copy()) for signal in s.signals]
            s.ax.set_xlim(-1,2);s.ax.set_ylim(-.6,.8)
            before=s.session_payload();limits=(s.ax.get_xlim(),s.ax.get_ylim())
            changes=[];s.mode.currentTextChanged.connect(changes.append)
            prefs=AppSettingsDialog(w);prefs.show();app.processEvents()
            prefs.language.setCurrentIndex(prefs.language.findData('en'))
            for _ in range(3):app.processEvents()
            manager.apply_all();s.render_timer.stop();s.render()
            assert w.tabs.tabText(0)=='Plots & analysis'
            assert w.tabs.tabText(3)=='Lossless Ansys export'
            assert w.layout_choice.currentText()=='1 grafic'
            assert tr(w.layout_choice.currentText())=='1 plot'
            assert not changes,'Language emitted a mode change'
            assert s.mode.currentText()==before['mode']
            np.testing.assert_allclose(s.ax.get_xlim(),limits[0]);np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
            for signal,t,v in original:
                np.testing.assert_array_equal(signal.t,t);np.testing.assert_array_equal(signal.v,v)
            after=s.session_payload()
            for key in ('mode','styles','mask_geometry','measurement_model','ui_s'):
                assert before.get(key)==after.get(key),(key,before.get(key),after.get(key))
            assert manager.settings.value('interface/language')=='en'
            prefs.grab().save(str(out/'application_settings_english.png'));prefs.close()
            help=HelpCenter(w);help.open_topic('jitter');app.processEvents()
            assert help.results.count() and all('jitter' in (a.title+' '+a.body).lower() for _,a in search_articles(help.articles,'jitter'))
            assert 'HELP' in __import__('signalstudio.help_center', fromlist=['*']).guide_text()
            help.grab().save(str(out/'help_english.png'));help.close()
            export=ExportDialog(ExportSettings(),w);export.report_preset.click();export.show();app.processEvents();manager.apply_all()
            assert export.report_preset.text().startswith('Clean report')
            assert export.measurement_detail.currentData()=='essential'
            assert export.background.currentText()=='Alb'
            export.grab().save(str(out/'export_settings_english.png'));export.close()
            export_figure(s.figure,out/'report_english.png',export.values(),report=s.export_report_context())
            w.grab().save(str(out/'workspace_english.png'))
            for i in (1,2,3):
                w.tabs.setCurrentIndex(i);app.processEvents();manager.apply_all()
                w.grab().save(str(out/f'tab_{i}_english.png'))
            glyphs=('preferences','settings','axes','layout','table','report','overlay','maximize','ansys')
            assert len({PATHS[g] for g in glyphs})==len(glyphs)
            for glyph in glyphs:assert not icon(glyph).isNull()
            manager.set_language('ro',persist=False);app.processEvents()
            assert w.tabs.tabText(0)=='Grafice & analiza'
            assert w.tables_action.text()=='Tabele'
            assert tr('Setari')=='Setari'
            print('LANGUAGE OK: RO/EN live switch, canonical combo signals/values, session/raw-data integrity, manual ranges, English help/export, preferences and distinct icons.')
        finally:
            manager.settings=original_settings;manager.set_language(previous,persist=False)
            w.close();app.processEvents()


if __name__=='__main__':check()
