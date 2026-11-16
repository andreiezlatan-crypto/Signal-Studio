from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys
import unittest
from unittest.mock import patch
from signalstudio import runtime_diagnostics


class RuntimeDiagnosticsTests(unittest.TestCase):
    def test_existing_font_cache_is_reused_on_windows_and_macos(self):
        with TemporaryDirectory() as directory:
            home=Path(directory);legacy=home/'.matplotlib';legacy.mkdir()
            source=legacy/'fontlist-v3.11.0.json';source.write_text('{"test":"existing font cache"}')
            for system in ('win32','darwin'):
                with patch.dict(os.environ,{'LOCALAPPDATA':str(home/'AppData/Local')}),patch.object(runtime_diagnostics.sys,'platform',system),patch.object(runtime_diagnostics.Path,'home',return_value=home):
                    os.environ.pop('MPLCONFIGDIR',None)
                    runtime_diagnostics.prepare_environment()
                    migrated=Path(os.environ['MPLCONFIGDIR'])/source.name
                    self.assertEqual(migrated.read_bytes(),source.read_bytes())

    def test_exception_and_startup_timings_survive_without_a_console(self):
        with TemporaryDirectory() as directory:
            folder=Path(directory)
            env=dict(os.environ,SIGNAL_STUDIO_LOG_DIR=str(folder/'logs'),MPLCONFIGDIR=str(folder/'existing-cache'))
            code="""
import os
from signalstudio.runtime_diagnostics import start,mark,log_directory
start();start();mark('test ready')
assert os.environ['MPLCONFIGDIR'].endswith('existing-cache')
raise RuntimeError('diagnostic test failure')
"""
            result=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,timeout=20)
            self.assertNotEqual(result.returncode,0)
            text=(folder/'logs/startup.log').read_text()
            self.assertEqual(text.count('Python entry:'),1)
            self.assertIn('test ready',text);self.assertIn('diagnostic test failure',text)
            self.assertTrue((folder/'logs/fatal-crash.log').is_file())

    def test_empty_workspace_import_does_not_load_full_scipy_signal(self):
        # Exercise the real startup environment before scientific/GUI imports.
        # Fresh hosted runners may need a first-time font scan and native-library
        # loading. This checks deferred imports, not a 30-second speed budget.
        code="""
import faulthandler
import sys
from signalstudio.runtime_diagnostics import start
start()
faulthandler.dump_traceback_later(60, repeat=True)
try:
    from signalstudio.signal_studio import Studio
    assert 'scipy.signal' not in sys.modules, 'scipy.signal loaded before PLL/eye analysis'
finally:
    faulthandler.cancel_dump_traceback_later()
"""
        with TemporaryDirectory() as directory:
            env=dict(os.environ,SIGNAL_STUDIO_LOG_DIR=str(Path(directory)/'logs'),
                     MPLCONFIGDIR=str(Path(directory)/'matplotlib'),QT_QPA_PLATFORM='offscreen')
            try:
                result=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,timeout=180)
            except subprocess.TimeoutExpired as exc:
                trace=exc.stderr or b''
                if isinstance(trace,bytes):trace=trace.decode('utf-8',errors='replace')
                self.fail(f'Workspace import stalled for 180 seconds. Child stacks:\n{trace}')
        self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
