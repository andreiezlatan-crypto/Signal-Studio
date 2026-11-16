from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import zipfile
from signalstudio.release_history import version_tuple,history,release_notes
from signalstudio.update_service import (Release,RELEASES_URL,parse_release,asset_name,
    download_release,verify_download,check_latest,validate_app_zip,install_command)
from signalstudio.version import __version__


def release(data=b'installer bytes',system='Darwin',machine='arm64'):
    name=asset_name('9.0.0',system,machine)
    return Release('9.0.0','Notes',RELEASES_URL+'/tag/v9.0.0',name,
        RELEASES_URL+'/download/v9.0.0/'+name,hashlib.sha256(data).hexdigest(),len(data))


class UpdateTests(unittest.TestCase):
    def test_semantic_versions_and_documented_history(self):
        self.assertGreater(version_tuple('1.20.0'),version_tuple('1.9.9'))
        for value in ('1.2','v01.0.0','1.2.3-beta','../../2.0.0'):
            with self.assertRaises(ValueError):version_tuple(value)
        entries=history();self.assertEqual(entries[0]['version'],__version__)
        self.assertEqual(len(entries),len({e['version'] for e in entries}))
        self.assertGreater(len(entries),35)
        self.assertIn('1.19.0',release_notes('1.19.0'))
        with self.assertRaises(ValueError):release_notes('0.0.0')

    def test_bootstrap_bundle_launches_cached_environment_with_spaces_and_quotes(self):
        import os,runpy,subprocess,sys
        if sys.platform!='darwin':return
        root=Path(__file__).resolve().parents[2]
        functions=runpy.run_path(str(root/'scripts/build_desktop.py'))
        with TemporaryDirectory(prefix="Signal Studio 'quote' ") as d:
            temporary=Path(d);app=functions['bootstrap_app'](temporary/'package')
            base=temporary/'User data';target=base/__version__;python=target/'.venv/bin/python'
            python.parent.mkdir(parents=True)
            python.write_text('#!/bin/sh\nprintf "%s\\n" "$SIGNAL_STUDIO_APP_BUNDLE" "$@" > "$STUDIO_TEST_RESULT"\n')
            python.chmod(0o755);result=temporary/'result.txt'
            env=dict(os.environ,SIGNAL_STUDIO_DESKTOP_ROOT=str(base),STUDIO_TEST_RESULT=str(result))
            subprocess.run([str(app/'Contents/MacOS/SignalStudio')],env=env,check=True)
            lines=result.read_text().splitlines()
            self.assertEqual(Path(lines[0]).resolve(),app.resolve())
            self.assertEqual(lines[1:],['-m','signalstudio'])
            self.assertTrue((target/'docs/CHANGELOG.md').is_file())
            import plistlib
            info=plistlib.loads((app/'Contents/Info.plist').read_bytes())
            self.assertEqual(info['CFBundleIconFile'],'signalstudio.icns')
            self.assertTrue((app/'Contents/Resources'/info['CFBundleIconFile']).is_file())

    def test_release_platform_digest_and_downgrade_policy(self):
        r=release();payload=dict(tag_name='v9.0.0',body='Notes',assets=[dict(name=r.name,
            browser_download_url=r.url,digest='sha256:'+r.sha256,size=r.size)])
        parsed=parse_release(payload,'1.0.0','Darwin','arm64');self.assertEqual(parsed,r)
        self.assertIsNone(parse_release(payload,'9.0.0'))
        self.assertIsNone(parse_release(dict(payload,prerelease=True),'1.0.0'))
        self.assertIsNone(parse_release(dict(payload,draft=True),'1.0.0'))
        self.assertFalse(parse_release(payload,'1.0.0','Windows','AMD64').name)
        payload['assets'][0]['browser_download_url']='https://github.com.evil.invalid/installer.zip'
        self.assertFalse(parse_release(payload,'1.0.0','Darwin','arm64').name)
        payload['assets'][0]['browser_download_url']=r.url;payload['assets'][0]['digest']=None
        self.assertFalse(parse_release(payload,'1.0.0','Darwin','arm64').name)

    def test_download_integrity_incomplete_cancelled_and_hash_failures(self):
        data=b'installer bytes';r=release(data)
        with TemporaryDirectory() as d:
            def opener(*args,**kwargs):return io.BytesIO(data)
            path=download_release(r,d,opener=opener);self.assertEqual(path.read_bytes(),data)
            for bad in (replace(r,sha256='0'*64),replace(r,size=len(data)+1),replace(r,size=2)):
                with self.assertRaises(ValueError):download_release(bad,d,opener=opener)
                self.assertFalse(path.with_suffix('.zip.part').exists())
                self.assertEqual(path.read_bytes(),data)
            stop=threading.Event();stop.set()
            with self.assertRaises(RuntimeError):download_release(r,d,opener=opener,cancelled=stop)
            self.assertEqual(path.read_bytes(),data)

    def test_api_not_found_and_network_failure_do_not_invent_update(self):
        def missing(*args,**kwargs):raise HTTPError('url',404,'missing',None,None)
        self.assertIsNone(check_latest('1.0.0',missing))
        def offline(*args,**kwargs):raise OSError('offline')
        with self.assertRaises(OSError):check_latest('1.0.0',offline)
        def too_big(*args,**kwargs):return io.BytesIO(b'x'*(2*1024*1024+1))
        with self.assertRaises(ValueError):check_latest('1.0.0',too_big)

    def test_zip_traversal_external_symlink_and_write_through_link_rejected(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'app.zip'
            with zipfile.ZipFile(path,'w') as z:z.writestr('Signal Studio.app/Contents/Info.plist','plist')
            validate_app_zip(path)
            for name in ('../outside','/absolute','Signal Studio.app/../outside','Other.app/file','Signal Studio.app\\bad'):
                with zipfile.ZipFile(path,'w') as z:z.writestr(name,'x')
                with self.assertRaises(ValueError):validate_app_zip(path)
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('Signal Studio.app/Contents/Info.plist','plist')
                link=zipfile.ZipInfo('Signal Studio.app/escape');link.create_system=3;link.external_attr=(stat.S_IFLNK|0o777)<<16
                z.writestr(link,'../../outside')
            with self.assertRaises(ValueError):validate_app_zip(path)
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('Signal Studio.app/Contents/Info.plist','plist')
                z.writestr(link,'Contents');z.writestr('Signal Studio.app/escape/file','x')
            with self.assertRaises(ValueError):validate_app_zip(path)

    def test_windows_handoff_waits_and_does_not_run_without_installer_marker(self):
        data=b'installer';r=release(data,'Windows','AMD64')
        with TemporaryDirectory() as d:
            root=Path(d);path=root/r.name;path.write_bytes(data);exe=root/'SignalStudio.exe'
            with self.assertRaises(ValueError):install_command(path,r,root/'cache',exe,'Windows')
            (root/'install.json').write_text('{}')
            command=install_command(path,r,root/'cache',exe,'Windows')
            self.assertIn('-File',command);self.assertEqual(command[-1],str(path))
            script=(root/'cache/apply-update.ps1').read_text()
            self.assertIn('Get-Process',script);self.assertIn('/RESTART=1',script)

    def test_mac_handoff_preserves_previous_app_and_quotes_paths_as_arguments(self):
        with TemporaryDirectory(prefix='Signal Studio test ') as d:
            root=Path(d);app=root/'Signal Studio.app';exe=app/'Contents/MacOS/SignalStudio'
            exe.parent.mkdir(parents=True);exe.write_text('old')
            path=root/'app.zip'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('Signal Studio.app/Contents/Info.plist','plist')
                z.writestr('Signal Studio.app/Contents/MacOS/SignalStudio','new')
            r=release(path.read_bytes())
            # Exercise real archive extraction on macOS without closing/replacing the running app.
            import sys
            if sys.platform!='darwin':return
            command=install_command(path,r,root/'cache',exe,'Darwin')
            self.assertEqual(Path(command[3]),app.resolve())
            self.assertEqual((Path(command[4])/'Contents/MacOS/SignalStudio').read_text(),'new')
            self.assertEqual(exe.read_text(),'old')
            self.assertIn('previous.app',command[5])
            # Failed replacement must restore the old app, without launching anything.
            import subprocess
            command[2]='999999999';command[4]=str(root/'missing.app')
            result=subprocess.run(command,capture_output=True)
            self.assertNotEqual(result.returncode,0);self.assertEqual(exe.read_text(),'old')


if __name__=='__main__':unittest.main()
