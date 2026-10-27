"""Dependency installer and diagnostic tool. Uses only the Python standard library."""
from pathlib import Path
import argparse
import importlib.metadata
import os
import platform
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def environment_python(root=ROOT):
    return root/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')


def check_python():
    if not (3,12)<=sys.version_info[:2]<(3,15):
        raise RuntimeError('Signal Studio requires Python 3.12–3.14 (64-bit). Python 3.13 is the tested version. Download: https://www.python.org/downloads/')
    if sys.maxsize<=2**32:raise RuntimeError('Install a 64-bit Python interpreter.')


def run(command):
    print('+ '+' '.join(str(part) for part in command),flush=True)
    subprocess.run([str(part) for part in command],cwd=ROOT,check=True)


def diagnostics():
    from signalstudio.version import __version__
    print(f'Signal Studio {__version__} | {platform.platform()} | Python {platform.python_version()}')
    failed=[]
    for line in (ROOT/('requirements-lock.txt' if (ROOT/'requirements-lock.txt').is_file() else 'requirements.txt')).read_text().splitlines():
        if not line.strip() or line.startswith('#'):continue
        name,expected=line.split('==')
        try:
            installed=importlib.metadata.version(name)
            if installed!=expected:failed.append(f'{name}: expected {expected}, found {installed}')
            print(f'  {name}: {installed}')
        except importlib.metadata.PackageNotFoundError:failed.append(f'{name}: missing')
    if failed:raise RuntimeError('\n'.join(failed)+'\nRun the installer again.')
    # Test imports as well as metadata (a broken native extension must be detected).
    run([sys.executable,'-c','import numpy, scipy, matplotlib, PIL; from PySide6 import QtWidgets, QtSvg; print("Dependency imports OK")'])
    run([sys.executable,'-m','pip','check'])
    print('CHECK OK: dependencies are installed and importable.')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Check the current interpreter without installing')
    parser.add_argument('--repair',action='store_true',help='Force dependency reinstall')
    parser.add_argument('--launch',action='store_true',help='Start Signal Studio after installation')
    args=parser.parse_args(argv);check_python()
    # Make root modules importable even when called as scripts/setup_env.py.
    sys.path.insert(0,str(ROOT))
    if args.check:diagnostics();return 0
    python=environment_python();folder=ROOT/'.venv'
    if folder.exists() and not python.exists():
        raise RuntimeError('The .venv folder belongs to another OS or is incomplete. Rename it to .venv-old, then run this installer again. CSV files and sessions are unaffected.')
    if not folder.exists():run([sys.executable,'-m','venv',folder])
    run([python,'-c','import sys; assert (3,12)<=sys.version_info[:2]<(3,15), "Rename the old .venv and reinstall using Python 3.13"'])
    print('Installing dependencies into .venv; no administrator privileges required.',flush=True)
    run([python,'-m','pip','install','--upgrade','pip'])
    run([python,'-m','pip','install','--only-binary=:all:',*(['--force-reinstall'] if args.repair else []),'-r',ROOT/('requirements-lock.txt' if (ROOT/'requirements-lock.txt').is_file() else 'requirements.txt')])
    run([python,Path(__file__),'--check'])
    print('INSTALL OK. Use Start Signal Studio.bat (Windows) or Start Signal Studio.command (macOS).')
    if args.launch:run([python,'-m','signalstudio'])
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (RuntimeError,subprocess.CalledProcessError,OSError) as exc:
        print(f'\nSETUP FAILED: {exc}',file=sys.stderr);raise SystemExit(1)
