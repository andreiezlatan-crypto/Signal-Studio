from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json,sys,unittest,os
from scripts import start


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(prefix='Signal Studio startup ');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();(self.root/'requirements.txt').write_text('numpy==1.2.3\n')
        (self.root/'.venv').mkdir();self.python=start.setup_env.environment_python(self.root)
        self.info=dict(version=[3,13,1],bits=64,prefix=str(self.root/'.venv'),machine='test',versions={'numpy':'1.2.3'})

    def ready(self):
        marker=self.root/'.venv/.signal-studio-ready.json'
        marker.write_text(json.dumps(dict(fingerprint=start.fingerprint(self.root,self.info))))

    def test_ready_start_is_offline_and_never_runs_pip(self):
        self.ready()
        with patch.object(start,'probe',return_value=self.info),patch.object(start,'call') as call:
            python,log=start.ensure_environment(self.root)
        self.assertEqual(python,self.python);call.assert_not_called()

    def test_missing_package_installs_then_checks_and_marks_ready(self):
        bad=dict(self.info,versions={'numpy':None})
        with patch.object(start,'probe',side_effect=[bad,self.info]),patch.object(start,'call') as call:
            start.ensure_environment(self.root)
        commands=[c.args[0] for c in call.call_args_list]
        self.assertEqual(len(commands),2);self.assertEqual(commands[0][-1],self.root/'scripts/setup_env.py')
        self.assertEqual(commands[1][-1],'--check')
        self.assertTrue((self.root/'.venv/.signal-studio-ready.json').is_file())

    def test_foreign_or_broken_environment_is_backed_up_not_deleted(self):
        original=self.root/'.venv/my-existing-file.txt';original.write_text('keep this')
        def fake_setup(command,*args):
            if command[-1]==self.root/'scripts/setup_env.py':(self.root/'.venv').mkdir()
        with patch.object(start,'probe',side_effect=[None,self.info]),patch.object(start,'call',side_effect=fake_setup):
            start.ensure_environment(self.root)
        backups=list((self.root/'runtime/backups').glob('venv-*'))
        self.assertEqual(len(backups),1);self.assertEqual((backups[0]/original.name).read_text(),'keep this')

    def test_repair_is_explicit_and_failure_never_creates_ready_marker(self):
        with patch.object(start,'probe',return_value=self.info),patch.object(start,'call',side_effect=RuntimeError('offline')) as call:
            with self.assertRaisesRegex(RuntimeError,'offline'):start.ensure_environment(self.root,repair=True)
        self.assertEqual(call.call_args.args[0][-1],'--repair')
        self.assertFalse((self.root/'.venv/.signal-studio-ready.json').exists())

    def test_changed_dependency_file_rechecks_even_with_same_installed_versions(self):
        self.ready();(self.root/'requirements.txt').write_text('# new dependency file\nnumpy==1.2.3\n')
        with patch.object(start,'probe',return_value=self.info),patch.object(start,'call') as call:start.ensure_environment(self.root)
        self.assertEqual(len(call.call_args_list),1);self.assertEqual(call.call_args.args[0][-1],'--check')

    def test_probe_reports_missing_packages_without_requiring_them_to_import(self):
        info=start.probe(sys.executable,{'signal-studio-this-package-does-not-exist':'0'},self.root)
        self.assertIsNotNone(info);self.assertIsNone(info['versions']['signal-studio-this-package-does-not-exist'])

    def test_runtime_identity_uses_filesystem_identity_not_path_spelling(self):
        alias=self.root/'venv alias'
        try:alias.symlink_to(self.root/'.venv',target_is_directory=True)
        except OSError:self.skipTest('Symlinks are unavailable for this user.')
        self.assertTrue(start.same_environment(dict(prefix=str(alias)),self.root/'.venv'))
        self.assertFalse(start.same_environment(dict(prefix=str(self.root/'missing')),self.root/'.venv'))

    def test_external_python_qt_paths_are_isolated_without_mutating_the_parent(self):
        with patch.dict(os.environ,{'PYTHONHOME':'wrong-home','PYTHONPATH':'wrong-path','QT_PLUGIN_PATH':'old-qt'}):
            env=start.isolated_environment()
            self.assertNotIn('PYTHONHOME',env);self.assertNotIn('PYTHONPATH',env);self.assertNotIn('QT_PLUGIN_PATH',env)
            self.assertEqual(os.environ['PYTHONHOME'],'wrong-home')
            info=start.probe(sys.executable,{},self.root)
            self.assertIsNotNone(info)

    def test_lock_is_released_even_after_setup_error(self):
        with self.assertRaises(RuntimeError):
            with start.setup_lock(self.root):raise RuntimeError('failed')
        with start.setup_lock(self.root,timeout=.1):pass

if __name__=='__main__':unittest.main()
