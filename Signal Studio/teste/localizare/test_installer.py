"""Installation checks must fail clearly and keep the user's existing environment."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
from scripts import setup_env


class InstallerTests(unittest.TestCase):
    def test_python_versions_and_architecture(self):
        for version in ((3,12),(3,13),(3,14)):
            with patch.object(setup_env.sys,'version_info',version),patch.object(setup_env.sys,'maxsize',2**63-1):setup_env.check_python()
        for version in ((3,11),(3,15)):
            with patch.object(setup_env.sys,'version_info',version),self.assertRaisesRegex(RuntimeError,'3.12'):setup_env.check_python()
        with patch.object(setup_env.sys,'version_info',(3,13)),patch.object(setup_env.sys,'maxsize',2**31-1),self.assertRaisesRegex(RuntimeError,'64-bit'):setup_env.check_python()

    def test_cross_platform_environment_is_not_overwritten(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);(root/'.venv').mkdir()
            with patch.object(setup_env,'ROOT',root),patch.object(setup_env,'environment_python',return_value=root/'.venv'/'missing'),patch.object(setup_env,'run') as run:
                with self.assertRaisesRegex(RuntimeError,'another OS'):setup_env.main([])
                run.assert_not_called()

    def test_setup_commands_use_the_environment_python(self):
        with TemporaryDirectory(prefix='Signal Studio ') as temp:
            root=Path(temp);python=root/'.venv'/'bin'/'python'
            with patch.object(setup_env,'ROOT',root),patch.object(setup_env,'environment_python',return_value=python),patch.object(setup_env,'run') as run:
                self.assertEqual(setup_env.main([]),0)
                commands=[call.args[0] for call in run.call_args_list]
                self.assertEqual(commands[0][-2:],['venv',root/'.venv'])
                self.assertTrue(any(cmd[:5]==[python,'-m','pip','install','--only-binary=:all:'] for cmd in commands))
                self.assertEqual(commands[-1][-1],'--check')


if __name__=='__main__':unittest.main()
