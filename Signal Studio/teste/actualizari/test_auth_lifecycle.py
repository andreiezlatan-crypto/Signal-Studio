"""Checks must retain a valid identity even when releases or OS storage fail."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from PySide6 import QtCore, QtWidgets as Q, QtTest
from signalstudio.update_ui import UpdateController
from signalstudio.github_signin import Login
from teste.actualizari.test_signin import CLIENT, TOKEN, REFRESH
from teste.actualizari.test_updates import release


class AuthenticationLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=Q.QApplication.instance() or Q.QApplication([])

    def setUp(self):
        self.temp=TemporaryDirectory();root=Path(self.temp.name)
        self.window=Q.QMainWindow()
        self.controller=UpdateController(self.window,QtCore.QSettings(str(root/'test.ini'),QtCore.QSettings.IniFormat),root/'cache')
        self.pat_patch=patch('signalstudio.update_ui.credential');self.pat=self.pat_patch.start()
        self.store_patch=patch('signalstudio.update_ui.oauth_credential',return_value=None);self.store=self.store_patch.start()
        self.check_patch=patch('signalstudio.update_ui.check_latest',return_value=None);self.checker=self.check_patch.start()
        self.login=Login(CLIENT,TOKEN,REFRESH,time.time()+28800,'invited-user')
        self.fresh=Login(CLIENT,TOKEN+'new',REFRESH+'new',time.time()+28800,'invited-user')
        self.controller.show();self.app.processEvents()

    def tearDown(self):
        self.controller.shutdown();self.controller.dialog.close();self.window.close();self.app.processEvents()
        self.pat_patch.stop();self.store_patch.stop();self.check_patch.stop();self.temp.cleanup()

    def settle(self):
        deadline=time.monotonic()+5
        while self.controller.busy and time.monotonic()<deadline:
            self.controller.poll();self.app.processEvents();time.sleep(.005)
        self.assertFalse(self.controller.busy)

    def click_check(self):
        QtTest.QTest.mouseClick(self.controller.dialog.check,QtCore.Qt.LeftButton)
        self.settle()

    def use_login(self):
        c=self.controller;c.login=self.login;c.token=TOKEN;c.login_remember=True;c.changed.emit()

    def test_repeated_check_clicks_do_not_disconnect_or_delete_credentials(self):
        self.use_login()
        for _ in range(3):
            self.click_check()
            self.assertEqual(self.controller.login,self.login)
            self.assertIn('invited-user',self.controller.dialog.account.text())
        self.store.assert_not_called();self.pat.assert_not_called()
        self.checker.assert_called_with(unittest.mock.ANY,token=TOKEN,private=True)

    def test_refresh_store_failure_keeps_rotated_tokens_and_continues_check(self):
        self.use_login();self.store.side_effect=RuntimeError('Credential Manager unavailable')
        with patch('signalstudio.update_ui.github_signin.refresh',return_value=self.fresh):self.click_check()
        self.assertEqual(self.controller.login,self.fresh)
        self.assertEqual(self.controller.token,self.fresh.access_token)
        self.checker.assert_called_once_with(unittest.mock.ANY,token=self.fresh.access_token,private=True)
        self.assertIn('sesiunea curentă',self.controller.auth_warning)
        # Retry uses the new token instead of the invalidated old refresh token.
        with patch('signalstudio.update_ui.github_signin.refresh',return_value=self.fresh) as refresh:self.click_check()
        refresh.assert_called_once_with(self.fresh)

    def test_saved_identity_survives_release_access_failure(self):
        self.store.return_value=self.login
        self.checker.side_effect=ValueError('Release privat inaccesibil')
        self.click_check()
        self.assertEqual(self.controller.login,self.login)
        self.assertEqual(self.controller.token,TOKEN)
        self.assertIn('invited-user',self.controller.dialog.account.text())
        self.assertIn('Release privat inaccesibil',self.controller.status)
        self.store.assert_called_once_with('read');self.pat.assert_not_called()

    def test_network_failure_retains_memory_credentials(self):
        self.use_login();self.checker.side_effect=OSError('offline')
        self.click_check()
        self.assertEqual(self.controller.login,self.login);self.assertEqual(self.controller.token,TOKEN)
        self.assertIn('invited-user',self.controller.dialog.account.text())
        self.store.assert_not_called();self.pat.assert_not_called()

    def test_download_uses_refreshed_token_even_when_os_store_fails(self):
        self.use_login();self.controller.release=release(b'installer')
        self.store.side_effect=RuntimeError('Credential Manager unavailable')
        with patch('signalstudio.update_ui.github_signin.refresh',return_value=self.fresh),patch('signalstudio.update_ui.download_release',return_value=Path(self.temp.name)/'installer') as download:
            self.controller.download();self.settle()
        self.assertEqual(self.controller.login,self.fresh)
        self.assertEqual(self.controller.token,self.fresh.access_token)
        download.assert_called_once()
        self.assertEqual(download.call_args.kwargs['token'],self.fresh.access_token)

    def test_only_signout_button_clears_authentication(self):
        self.use_login();self.click_check()
        QtTest.QTest.mouseClick(self.controller.dialog.disconnect,QtCore.Qt.LeftButton);self.settle()
        self.assertIsNone(self.controller.login);self.assertIsNone(self.controller.token)
        self.store.assert_called_once_with('delete');self.pat.assert_called_once_with('delete')


if __name__=='__main__':unittest.main()
