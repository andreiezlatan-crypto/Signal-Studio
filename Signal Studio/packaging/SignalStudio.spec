# Build with scripts/build_desktop.py from the application directory.
from pathlib import Path
import os
import runpy
import sys
from PyInstaller.utils.hooks import copy_metadata
from pip._vendor import certifi

root=Path(SPECPATH).parent
version=runpy.run_path(str(root/'signalstudio/version.py'))['__version__']
datas=[(str(root/name),name) for name in ('assets','docs','examples')]
datas.append((certifi.where(),'assets'))
datas.extend((str(p),'signalstudio/aedt_lossless') for p in (root/'signalstudio/aedt_lossless').glob('*.py'))
for name in ('numpy','scipy','matplotlib','pillow','PySide6'):datas+=copy_metadata(name)
a=Analysis([str(root/'packaging/desktop_entry.py')],pathex=[str(root)],binaries=[],datas=datas,
    hiddenimports=['PySide6.QtSvg'],hookspath=[],hooksconfig={'matplotlib':{'backends':['QtAgg','Agg','pdf','svg']}},
    excludes=['tkinter','PyQt5','PyQt6','PySide2','pytest'],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='SignalStudio',debug=False,
    icon=str(root/'assets/icons/signalstudio.ico') if sys.platform=='win32' else None,
    bootloader_ignore_signals=False,strip=False,upx=False,console=False,
    codesign_identity=os.environ.get('SIGNAL_STUDIO_CODESIGN_IDENTITY') or None)
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='SignalStudio')
if sys.platform=='darwin':
    app=BUNDLE(coll,name='Signal Studio.app',bundle_identifier='com.signalstudio.desktop',version=version,
        icon=str(root/'assets/icons/signalstudio.icns'),
        info_plist={'CFBundleName':'Signal Studio','CFBundleShortVersionString':version,'CFBundleVersion':version,
            'NSHighResolutionCapable':True})
