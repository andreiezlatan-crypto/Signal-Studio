"""Standard-library startup: prepare/check the local environment, then run Qt."""
from pathlib import Path
import argparse
import contextlib
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import uuid

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts import setup_env

PROBE='''import importlib.metadata as m,json,sys,platform
names=json.loads(sys.argv[1]);versions={}
for name in names:
 try:versions[name]=m.version(name)
 except m.PackageNotFoundError:versions[name]=None
print(json.dumps(dict(version=list(sys.version_info[:3]),bits=64 if sys.maxsize>2**32 else 32,prefix=sys.prefix,base=sys.base_prefix,executable=sys.executable,machine=platform.machine(),versions=versions)))'''


def requirements(root):
    path=root/'requirements-lock.txt'
    if not path.is_file():path=root/'requirements.txt'
    result={}
    for line in path.read_text(encoding='utf-8').splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        name,version=line.split('==',1);result[name.strip()]=version.strip()
    return result



def isolated_environment():
    env=os.environ.copy()
    for name in ('PYTHONHOME','PYTHONPATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH'):env.pop(name,None)
    env['PYTHONNOUSERSITE']='1';env['PYTHONUNBUFFERED']='1';env['PYTHONUTF8']='1';env['PYTHONIOENCODING']='utf-8'
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):env.setdefault(name,'2')
    return env

def probe(python,expected,root):
    try:
        result=subprocess.run([str(python),'-c',PROBE,json.dumps(list(expected))],cwd=root,capture_output=True,text=True,encoding="utf-8",timeout=30,env=isolated_environment())
        if result.returncode:return None
        data=json.loads(result.stdout)
        if not (3,12)<=tuple(data['version'][:2])<(3,15) or data['bits']!=64:return None
        return data
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired):return None


@contextlib.contextmanager
def setup_lock(root,timeout=900):
    folder=root/'runtime';folder.mkdir(exist_ok=True)
    with (folder/'setup.lock').open('a+b') as handle:
        handle.seek(0,2)
        if handle.tell()==0:handle.write(b'0');handle.flush()
        deadline=time.monotonic()+timeout;announced=False
        while True:
            try:
                if os.name=='nt':
                    import msvcrt
                    handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except (OSError,BlockingIOError):
                if time.monotonic()>deadline:raise RuntimeError('Another setup is still running. Close that installer and retry.')
                if not announced:print('Another startup is preparing the environment; waiting...',flush=True);announced=True
                time.sleep(.2)
        try:yield
        finally:
            if os.name=='nt':
                import msvcrt
                handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_UN)


def call(command,root,log):
    words=[str(part) for part in command]
    print('+ '+' '.join(words),flush=True)
    with Path(log).open('a',encoding='utf-8') as handle:
        handle.write('\n+ '+' '.join(words)+'\n');handle.flush()
        env=isolated_environment()
        with subprocess.Popen(words,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env=env) as process:
            for line in process.stdout:
                print(line,end='',flush=True);handle.write(line);handle.flush()
            code=process.wait()
        if code:raise RuntimeError(f'Command failed ({code}). Details: {log}')


def fingerprint(root,info):
    parts=[(root/'requirements.txt').read_bytes()]
    if (root/'requirements-lock.txt').is_file():parts.append((root/'requirements-lock.txt').read_bytes())
    parts.append(json.dumps({key:info[key] for key in ('version','bits','prefix','machine')},sort_keys=True).encode())
    return hashlib.sha256(b'\0'.join(parts)).hexdigest()



def same_environment(info,folder):
    if info is None:return False
    try:return Path(info['prefix']).samefile(folder)
    except (OSError,ValueError,KeyError):return False

def ensure_environment(root=ROOT,repair=False,verify=False):
    root=Path(root).resolve();expected=requirements(root)
    logs=root/'runtime/logs';logs.mkdir(parents=True,exist_ok=True);log=logs/'startup.log'
    with setup_lock(root):
        python=setup_env.environment_python(root);info=probe(python,expected,root)
        if repair:(root/'.venv/.signal-studio-ready.json').unlink(missing_ok=True)
        if not same_environment(info,root/'.venv'):
            folder=root/'.venv'
            if folder.exists():
                backup=root/'runtime/backups'/('venv-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
                backup.parent.mkdir(parents=True,exist_ok=True);folder.rename(backup)
                print('Previous environment preserved in '+str(backup),flush=True)
            base=Path(getattr(sys,'_base_executable',sys.executable))
            if not base.is_file():base=Path(sys.executable)
            call([base,root/'scripts/setup_env.py'],root,log)
            info=probe(python,expected,root)
        elif repair or info['versions']!=expected:
            base=Path(getattr(sys,'_base_executable',sys.executable))
            call([base,root/'scripts/setup_env.py',*(['--repair'] if repair else [])],root,log)
            info=probe(python,expected,root)
        if not same_environment(info,root/'.venv') or info['versions']!=expected:raise RuntimeError(f'Environment verification failed. See {log}')
        marker=root/'.venv/.signal-studio-ready.json';digest=fingerprint(root,info)
        try:ready=json.loads(marker.read_text())
        except (OSError,ValueError):ready={}
        if verify or repair or ready.get('fingerprint')!=digest:
            call([python,root/'scripts/setup_env.py','--check'],root,log)
            temporary=marker.with_suffix('.tmp');temporary.write_text(json.dumps(dict(fingerprint=digest,verified=time.strftime('%Y-%m-%d %H:%M:%S'),environment=info),indent=2));os.replace(temporary,marker)
        return python,log


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-only',action='store_true')
    parser.add_argument('--check',action='store_true',help='Run full import and dependency checks')
    parser.add_argument('--repair',action='store_true',help='Reinstall dependencies in the local environment')
    parser.add_argument('--smoke-test',action='store_true',help='Open the real application briefly and exit (GUI verification)')
    args=parser.parse_args(argv);setup_env.check_python()
    python,log=ensure_environment(repair=args.repair,verify=args.check)
    if args.setup_only or args.check:return 0
    if args.smoke_test:
        code='from signalstudio.signal_studio import main; raise SystemExit(main(smoke_test=True))'
        call([python,'-c',code],ROOT,log)
    else:call([python,'-m','signalstudio'],ROOT,log)
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
        print('\nSTARTUP FAILED: '+str(exc),file=sys.stderr)
        print('Run Start with --repair, or see docs/INSTALL.md.',file=sys.stderr);raise SystemExit(1)
