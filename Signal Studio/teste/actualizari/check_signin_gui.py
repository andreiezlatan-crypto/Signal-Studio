"""Real Qt device-flow controls with mocked GitHub and OS storage."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import threading
from unittest.mock import patch

from PySide6 import QtCore, QtWidgets as Q
from signalstudio import github_signin as g
from signalstudio.update_ui import UpdateController
from signalstudio.studio_theme import STYLESHEET
from teste.actualizari.test_signin import CLIENT, TOKEN, REFRESH


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    out=Path(__file__).resolve().parents[1]/'rezultate/actualizari';out.mkdir(parents=True,exist_ok=True)
    def wait(predicate):
        deadline=time.monotonic()+8
        while not predicate() and time.monotonic()<deadline:
            controller.poll();app.processEvents();time.sleep(.01)
        assert predicate(),'Sign-in UI timed out'
    with TemporaryDirectory() as temporary,patch('signalstudio.update_ui.credential') as pat,patch('signalstudio.update_ui.oauth_credential') as store,patch('signalstudio.update_ui.QtGui.QDesktopServices.openUrl',return_value=True) as browser,patch('signalstudio.update_ui.check_latest',return_value=None):
        root=Path(temporary);window=Q.QMainWindow();window.setStyleSheet(STYLESHEET)
        settings=QtCore.QSettings(str(root/'updates.ini'),QtCore.QSettings.IniFormat)
        controller=UpdateController(window,settings,root/'cache');controller.show()
        dialog=controller.dialog;dialog.resize(900,820);app.processEvents()
        try:
            with patch.object(g,'client_id',return_value=''):
                dialog.github_connect.click();wait(lambda:not controller.busy)
            assert 'configurată' in controller.status
            assert dialog.github_connect.isEnabled()
            with patch('signalstudio.update_ui.diagnose_github',return_value='Certificate CA: 137\ngithub.com: DNS indisponibil\napi.github.com: HTTPS OK'):
                dialog.diagnose.click();wait(lambda:not controller.busy)
            assert 'github.com: DNS' in dialog.notes.toPlainText()
            assert controller.network_report and dialog.github_connect.isEnabled()
            dialog.grab().save(str(out/'github_connection_diagnostics.png'))
            device=g.DeviceCode(CLIENT,'device_code_example12345','ABCD-1234',time.monotonic()+900,5)
            login=g.Login(CLIENT,TOKEN,REFRESH,time.time()+28800,'invited-user')
            release_login=threading.Event()
            def complete(code,cancelled):
                while not release_login.wait(.01):
                    if cancelled.is_set():raise g.SigninError('Conectarea GitHub a fost anulată.')
                return login
            with patch.object(g,'client_id',return_value=CLIENT),patch.object(g,'begin',return_value=device),patch.object(g,'complete',side_effect=complete):
                dialog.github_connect.click();wait(lambda:controller.operation=='github_wait')
                assert controller.network_report==''
                assert dialog.code_row.isVisible() and dialog.device_code.text()=='ABCD-1234'
                assert not dialog.github_connect.isEnabled() and dialog.cancel_login.isVisible()
                dialog.copy_code.click();assert app.clipboard().text()=='ABCD-1234'
                browser.assert_called();dialog.grab().save(str(out/'github_signin_code.png'))
                dialog.cancel_login.click();wait(lambda:not controller.busy)
                assert controller.login is None and not dialog.code_row.isVisible()
                store.assert_not_called()
                # A new attempt is independent from cancellation of the first.
                dialog.github_connect.click();wait(lambda:controller.operation=='github_wait')
                release_login.set();wait(lambda:not controller.busy)
                assert controller.login==login and controller.token==TOKEN
                assert 'invited-user' in dialog.account.text()
                store.assert_any_call('write',login)
                assert not dialog.code_row.isVisible()
                assert dialog.manual_body.isHidden()
                dialog.manual.click();app.processEvents();assert dialog.manual_body.isVisible()
                dialog.manual.click();app.processEvents();assert dialog.manual_body.isHidden()
                dialog.grab().save(str(out/'github_signin_connected.png'))
            # Neither access token nor refresh token goes into normal settings.
            settings.sync();text=(root/'updates.ini').read_text() if (root/'updates.ini').exists() else ''
            assert TOKEN not in text and REFRESH not in text
            controller.sign_out();wait(lambda:not controller.busy)
            assert controller.login is None and controller.token is None
            store.assert_any_call('delete');pat.assert_any_call('delete')
            assert dialog.github_connect.isEnabled()
            # Refresh before checking uses the rotated token and persists it.
            fresh=g.Login(CLIENT,TOKEN+'new',REFRESH+'new',time.time()+28800,'invited-user')
            controller.login=login;controller.login_remember=True
            with patch.object(g,'refresh',return_value=fresh):
                controller.check();wait(lambda:not controller.busy)
            assert controller.token==fresh.access_token
            store.assert_any_call('write',fresh)
            print('GITHUB SIGN-IN GUI OK: setup state, browser/code/copy, cancellation/retry, account, OS storage, disconnect and refresh; no real credentials/network used.')
        finally:
            controller.shutdown();dialog.close();window.close();app.processEvents()


if __name__=='__main__':check()
