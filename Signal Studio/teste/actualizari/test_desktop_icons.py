from pathlib import Path
import unittest
from unittest.mock import Mock,patch
from PIL import Image
from PySide6 import QtWidgets as Q
from signalstudio import desktop_identity as desktop


class DesktopIconTests(unittest.TestCase):
    def test_native_formats_contain_small_large_and_transparent_icons(self):
        folder=desktop.ASSETS_DIR/'icons'
        with Image.open(folder/'signalstudio.png') as image:
            self.assertEqual(image.size,(1024,1024));self.assertEqual(image.getpixel((0,0))[3],0)
            self.assertGreater(image.getpixel((128,128))[3],0)
        with Image.open(folder/'signalstudio.ico') as image:
            self.assertTrue({(16,16),(32,32),(48,48),(256,256)}.issubset(image.ico.sizes()))
        with Image.open(folder/'signalstudio.icns') as image:
            self.assertEqual(image.size,(1024,1024));image.load()
            self.assertTrue((16,16,2) in image.info['sizes'])

    def test_runtime_icon_can_be_drawn_at_taskbar_and_dock_sizes(self):
        app=Q.QApplication.instance() or Q.QApplication([])
        icon=desktop.application_icon()
        self.assertFalse(icon.isNull())
        for size in (16,32,64,256):
            pixmap=icon.pixmap(size,size)
            self.assertFalse(pixmap.isNull())
            self.assertEqual(pixmap.width(),size)

    def test_windows_process_and_shortcuts_use_same_stable_identity(self):
        function=Mock(return_value=0);shell=Mock();shell.SetCurrentProcessExplicitAppUserModelID=function
        with patch.object(desktop.sys,'platform','win32'),patch('ctypes.WinDLL',return_value=shell,create=True):
            self.assertTrue(desktop.configure_desktop_identity())
        function.assert_called_once_with(desktop.APP_ID)
        root=Path(__file__).resolve().parents[2]
        shortcuts=(root/'packaging/windows.iss').read_text()
        self.assertEqual(shortcuts.count('AppUserModelID: "'+desktop.APP_ID+'"'),2)


if __name__=='__main__':unittest.main()
