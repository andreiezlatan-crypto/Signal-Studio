"""Build native installers or an explicitly labelled macOS bootstrap bundle."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
VERSION=runpy.run_path(str(ROOT/'signalstudio/version.py'))['__version__']
INCLUDE=('signalstudio','assets','docs','examples','scripts','packaging','README.md',
         'requirements.txt','requirements-lock.txt','Start Signal Studio.command','Start Signal Studio.bat')


def copy_source(destination):
    for name in INCLUDE:
        source=ROOT/name;target=destination/name
        if source.is_dir():shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'),dirs_exist_ok=True)
        else:shutil.copy2(source,target)


def source_zip(output):
    target=output/f'SignalStudio-{VERSION}-source.zip'
    with tempfile.TemporaryDirectory() as d:
        stage=Path(d)/'Signal Studio';stage.mkdir();copy_source(stage)
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(stage.rglob('*')):
                if path.is_file():archive.write(path,path.relative_to(stage.parent))
    return target


def bootstrap_app(output):
    app=output/'Signal Studio.app';resource=app/'Contents/Resources/app';resource.mkdir(parents=True,exist_ok=True)
    copy_source(resource);binary=app/'Contents/MacOS/SignalStudio';binary.parent.mkdir(parents=True,exist_ok=True)
    binary.write_text('''#!/bin/sh
set -eu
bundle=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
base="${SIGNAL_STUDIO_DESKTOP_ROOT:-$HOME/Library/Application Support/SignalStudio/Desktop}"
version='''+shlex.quote(VERSION)+'''
target="$base/$version"
mkdir -p "$target"
/usr/bin/ditto "$bundle/Contents/Resources/app" "$target"
export SIGNAL_STUDIO_APP_BUNDLE="$bundle"
if [ -x "$target/.venv/bin/python" ]; then
  cd "$target"
  exec "$target/.venv/bin/python" -m signalstudio
fi
# First setup is visible; subsequent launches open only the application.
launch="$target/Install and Launch.command"
printf '%s' "$bundle" > "$target/.desktop-bundle-path"
cat > "$launch" <<'LAUNCH'
#!/bin/sh
set -eu
target=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export SIGNAL_STUDIO_APP_BUNDLE=$(cat "$target/.desktop-bundle-path")
exec /bin/sh "$target/Start Signal Studio.command"
LAUNCH
chmod +x "$launch"
/usr/bin/open -a Terminal "$launch"
''',encoding='utf-8');binary.chmod(0o755)
    info={'CFBundleExecutable':'SignalStudio','CFBundleIdentifier':'com.signalstudio.desktop',
          'CFBundleName':'Signal Studio','CFBundlePackageType':'APPL','CFBundleShortVersionString':VERSION,
          'CFBundleVersion':VERSION,'NSHighResolutionCapable':True}
    shutil.copy2(ROOT/'assets/icons/signalstudio.icns',app/'Contents/Resources/signalstudio.icns')
    info['CFBundleIconFile']='signalstudio.icns'
    (app/'Contents/Info.plist').write_bytes(plistlib.dumps(info))
    return app


def build(args):
    output=Path(args.output).resolve();output.mkdir(parents=True,exist_ok=True)
    if args.source_only:source_zip(output);return
    if args.bootstrap:
        if sys.platform!='darwin':raise RuntimeError('Bootstrap .app se construiește pe macOS.')
        app=bootstrap_app(output);label=f'SignalStudio-{VERSION}-macos-bootstrap'
    else:
        native=output/'native'
        subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--distpath',str(native),
                        '--workpath',str(ROOT/'build/pyinstaller'),str(ROOT/'packaging/SignalStudio.spec')],cwd=ROOT,check=True)
        if sys.platform=='win32':
            install=native/'SignalStudio';(install/'install.json').write_text(json.dumps({'version':VERSION,'installer':'inno'}))
            iscc=shutil.which('ISCC') or str(Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Inno Setup 6/ISCC.exe')
            subprocess.run([iscc,'/DAppVersion='+VERSION,'/DBuildRoot='+str(install),'/DOutput='+str(output),str(ROOT/'packaging/windows.iss')],check=True)
            return
        if sys.platform!='darwin':raise RuntimeError('Construiește pe Windows sau macOS.')
        app=native/'Signal Studio.app';arch='arm64' if platform.machine()=='arm64' else 'x64'
        label=f'SignalStudio-{VERSION}-macos-{arch}'
    subprocess.run(['/usr/bin/ditto','-c','-k','--keepParent',str(app),str(output/(label+'.zip'))],check=True)
    subprocess.run(['/usr/bin/pkgbuild','--component',str(app),'--identifier','com.signalstudio.desktop',
                    '--version',VERSION,'--install-location','/Applications',str(output/(label+'.pkg'))],check=True)
    with tempfile.TemporaryDirectory() as d:
        stage=Path(d);shutil.copytree(app,stage/app.name,symlinks=True)
        (stage/'Applications').symlink_to('/Applications')
        if args.bootstrap:(stage/'FIRST START.txt').write_text('Bootstrap installer: first launch needs Internet to prepare private Python and dependencies. Later launches reuse the local environment. This is not the self-contained release build.\n')
        command=['/usr/bin/hdiutil','create','-volname','Signal Studio','-srcfolder',str(stage),
                 '-ov','-format','UDZO',str(output/(label+'.dmg'))]
        result=subprocess.run(command)
        if result.returncode:
            if not args.bootstrap:raise subprocess.CalledProcessError(result.returncode,command)
            print('DMG indisponibil pe acest sistem; pachetele bootstrap PKG și ZIP au fost create.',file=sys.stderr)


def checksums(output):
    lines=[]
    for path in sorted(output.iterdir()):
        if path.suffix.lower() not in ('.exe','.zip','.dmg','.pkg'):continue
        with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        lines.append(digest+'  '+path.name)
    (output/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default=str(ROOT/'dist'))
    parser.add_argument('--source-only',action='store_true');parser.add_argument('--bootstrap',action='store_true')
    args=parser.parse_args();build(args);checksums(Path(args.output).resolve())
