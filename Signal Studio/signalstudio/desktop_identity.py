"""Stable desktop identity and application icon, independent of plot themes."""
import sys
from .paths import ASSETS_DIR

APP_ID='com.signalstudio.desktop'


def configure_desktop_identity():
    # Set before creating any Qt window; matches the installed Windows shortcuts.
    if sys.platform=='win32':
        import ctypes
        shell=ctypes.WinDLL('shell32',use_last_error=True)
        function=shell.SetCurrentProcessExplicitAppUserModelID
        function.argtypes=[ctypes.c_wchar_p];function.restype=ctypes.c_long
        return function(APP_ID)>=0
    return True


def application_icon():
    from PySide6 import QtCore,QtGui
    result=QtGui.QIcon()
    path=str(ASSETS_DIR/'icons/signalstudio.png')
    for size in (16,20,24,32,40,48,64,128,256,512,1024):
        result.addFile(path,QtCore.QSize(size,size))
    return result
