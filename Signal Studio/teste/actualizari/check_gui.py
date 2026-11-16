"""Real Qt history, offline checks, staging and recovery/install handoff."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import time
from unittest.mock import patch
from PySide6 import QtCore,QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.update_ui import UpdateController,HistoryDialog
from signalstudio.update_service import Release,RELEASES_URL,asset_name
from signalstudio.analysis_core import load_signal
from signalstudio.version import __version__


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    out=Path(__file__).resolve().parents[1]/'rezultate/actualizari';out.mkdir(parents=True,exist_ok=True)
    def settle(c):
        deadline=time.monotonic()+10
        while c.busy and time.monotonic()<deadline:c.poll();app.processEvents();time.sleep(.01)
        assert not c.busy,'Updater blocked';c.poll();app.processEvents()
    with TemporaryDirectory() as d:
        root=Path(d);w=StudioWorkspaceWindow(Studio,tools_directory=root/'recovery');w.resize(1700,1000);w.show()
        settings=QtCore.QSettings(str(root/'updates.ini'),QtCore.QSettings.IniFormat)
        settings.setValue('updates/check_start',False)
        controller=UpdateController(w,settings,root/'cache')
        token_reader=patch('signalstudio.update_ui.read_token',return_value=None);token_reader.start()
        oauth_store=patch('signalstudio.update_ui.oauth_credential',return_value=None);oauth_store.start()
        token_store=patch('signalstudio.update_ui.credential');token_store.start()
        try:
            controller.startup();app.processEvents()
            h=controller.history_dialog;assert h is not None and len(h.entries)>35
            assert __version__ in h.text.toPlainText()
            h.grab().save(str(out/'history_all.png'))
            h.search.setText('1.19.0');index=next(i for i,e in enumerate(h.entries) if e['version']=='1.19.0');assert not h.versions.item(index).isHidden()
            assert h.text.toPlainText().startswith('Signal Studio 1.19.0')
            h.grab().save(str(out/'history.png'));h.accept();app.processEvents()
            assert settings.value('updates/last_seen')==__version__
            controller.history_dialog=None;controller.startup();assert controller.history_dialog is None
            controller.show();app.processEvents()
            with patch('signalstudio.update_ui.check_latest',side_effect=OSError('offline')):
                controller.check();settle(controller)
            assert 'offline' in controller.status
            data=b'test installer';name=asset_name('9.0.0')
            r=Release('9.0.0','## Funcții noi\n- Un update demonstrativ.\n\n## Bug fixes\n- Corecție demonstrativă.',
                RELEASES_URL+'/tag/v9.0.0',name,RELEASES_URL+'/download/v9.0.0/'+name,hashlib.sha256(data).hexdigest(),len(data))
            with patch('signalstudio.update_ui.check_latest',return_value=r):controller.check();settle(controller)
            assert controller.dialog.download.isEnabled()
            assert not controller.dialog.install.isEnabled()
            package=root/'cache/updates/9.0.0'/name;package.parent.mkdir(parents=True);package.write_bytes(data)
            with patch('signalstudio.update_ui.download_release',return_value=package):controller.download();settle(controller)
            assert controller.dialog.install.isEnabled()
            assert settings.value('updates/pending')
            controller.dialog.resize(880,650);app.processEvents();controller.dialog.grab().save(str(out/'update.png'))
            secret='ghp_example_for_test_only_000000'
            controller.dialog.token.setText(secret);controller.dialog.remember.setChecked(False)
            with patch('signalstudio.update_ui.check_latest',return_value=r):controller.dialog.authorize();settle(controller)
            assert controller.token==secret and controller.dialog.token.text()==''
            settings.sync();assert secret not in (root/'updates.ini').read_text()
            assert secret not in str(w.session_payload())
            controller.dialog.mode.setCurrentIndex(controller.dialog.mode.findData('install'))
            assert controller.mode()=='install'
            # Recovery succeeds before handing off or closing the workspace.
            source=root/'test.csv';source.write_text('Time_s,Voltage_V\n0,0\n1e-9,1\n2e-9,0\n')
            w.active.studio.add_signal(load_signal(source))
            with patch.object(w.productivity,'autosave',return_value=False),patch('signalstudio.update_ui.install_command') as prepare:
                controller.install();prepare.assert_not_called();assert w.isVisible()
            with patch.object(w.productivity,'autosave',return_value=True) as save,patch('signalstudio.update_ui.install_command',return_value=['helper']) as prepare,patch('signalstudio.update_ui.subprocess.Popen') as launch,patch.object(w,'close') as close:
                controller.install();save.assert_called_once();prepare.assert_called_once();launch.assert_called_once();close.assert_called_once()
            print('UPDATE GUI OK: version history/search, first-run notes once, offline handling, update notes, pending package, preferences, recovery-before-install and safe handoff. No real installer was executed.')
        finally:
            controller.shutdown()
            token_reader.stop()
            oauth_store.stop();token_store.stop()
            if controller.dialog:controller.dialog.close()
            if controller.history_dialog:controller.history_dialog.close()
            w.close();app.processEvents()


if __name__=='__main__':check()
