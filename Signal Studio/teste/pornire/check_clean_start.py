"""Real macOS first run: private Python, clean venv, actual GUI; temporary sandbox."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,os,shutil,subprocess,time


def main():
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/pornire';out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='Signal Studio fresh startup ș ') as folder:
        sandbox=Path(folder);(sandbox/'scripts').mkdir()
        for name in ['start.py','setup_env.py','__init__.py']:shutil.copy2(root/'scripts'/name,sandbox/'scripts'/name)
        for name in ['requirements.txt','requirements-lock.txt','Start Signal Studio.command']:shutil.copy2(root/name,sandbox/name)
        shutil.copytree(root/'signalstudio',sandbox/'signalstudio',ignore=shutil.ignore_patterns('__pycache__'))
        for name in ['assets','docs','examples']:shutil.copytree(root/name,sandbox/name)
        shutil.copy2(root/'README.md',sandbox/'README.md')
        env=os.environ.copy();env['QT_QPA_PLATFORM']='offscreen';env['SIGNAL_STUDIO_MANAGED_PYTHON']='1'
        started=time.perf_counter();full=[]
        with subprocess.Popen(['sh',str(sandbox/'Start Signal Studio.command'),'--smoke-test'],cwd=sandbox,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as process:
            for line in process.stdout:
                full.append(line)
                if any(word in line for word in ['Preparing','Downloading','Installing','CHECK OK','INSTALL OK','Installed Python','Startup failed','FAILED']):print(line.rstrip(),flush=True)
            code=process.wait()
        (out/'instalare_curata.log').write_text(''.join(full))
        assert code==0, ''.join(full[-25:])
        first_seconds=time.perf_counter()-started
        marker=sandbox/'.venv/.signal-studio-ready.json';assert marker.is_file();before=marker.stat().st_mtime_ns
        # A warm start must succeed with package-index access explicitly disabled.
        env['SIGNAL_STUDIO_MANAGED_PYTHON']='0';env['PIP_NO_INDEX']='1';env['PIP_INDEX_URL']='http://127.0.0.1:9/'
        run=subprocess.run(['sh',str(sandbox/'Start Signal Studio.command'),'--smoke-test'],cwd=sandbox,env=env,capture_output=True,text=True,timeout=45)
        assert run.returncode==0,run.stdout+run.stderr
        assert 'pip install' not in run.stdout and marker.stat().st_mtime_ns==before
        (out/'pornire_ulterioara_offline.log').write_text(run.stdout+run.stderr)
        record=dict(first_start_seconds=first_seconds,managed_python_downloaded=True,isolated_application_copy=True,all_dependencies_installed=True,gui_opened_and_closed=True,
                    subsequent_start_offline=True,readiness_marker_unchanged=True,platform='macOS',windows_native_tested=False)
        (out/'rezultat.json').write_text(json.dumps(record,indent=2))
        print('CLEAN START OK:',record,flush=True)

if __name__=='__main__':main()
