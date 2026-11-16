from dataclasses import replace
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request
from signalstudio.update_service import check_latest,download_release,GitHubRedirect,REPOSITORY
from signalstudio.github_credentials import validate_token,_mac,_windows
from teste.actualizari.test_updates import release


class PrivateReleaseTests(unittest.TestCase):
    def test_authentication_headers_and_private_asset_api(self):
        token='ghp_example_for_test_only_0000';data=b'installer bytes'
        for system,machine in [('Windows','AMD64'),('Darwin','x86_64'),('Darwin','arm64')]:
            with self.subTest(system=system,machine=machine):
                r=replace(release(data,system,machine),asset_id=123)
                payload=dict(tag_name='v9.0.0',assets=[dict(name=r.name,browser_download_url=r.url,
                    digest='sha256:'+r.sha256,size=r.size,id=123)])
                seen=[]
                def opener(request,**kwargs):
                    seen.append(request)
                    return io.BytesIO(data if request.full_url.endswith('/123') else json.dumps(payload).encode())
                with patch('signalstudio.update_service.platform.system',return_value=system),patch('signalstudio.update_service.platform.machine',return_value=machine):
                    result=check_latest('1.0.0',opener,token,private=True)
                self.assertEqual(result.name,r.name)
                self.assertEqual(seen[0].get_header('Authorization'),'Bearer '+token)
                self.assertNotIn(token,seen[0].full_url)
                with TemporaryDirectory() as d:
                    path=download_release(result,d,opener=opener,token=token)
                    self.assertEqual(path.read_bytes(),data)
                    self.assertEqual(seen[-1].full_url,f'https://api.github.com/repos/{REPOSITORY}/releases/assets/123')
                    self.assertEqual(seen[-1].get_header('Accept'),'application/octet-stream')
                self.assertNotIn(token,json.dumps(result.payload()))

    def test_private_404_does_not_report_no_update(self):
        def missing(*args,**kwargs):raise HTTPError('url',404,'missing',None,None)
        with self.assertRaisesRegex(ValueError,'privat'):check_latest('1.0.0',missing,private=True)

    def test_credentials_never_follow_redirects_to_download_cdn(self):
        request=Request('https://api.github.com/releases/assets/123',headers={'Authorization':'Bearer secret'})
        handler=GitHubRedirect()
        redirected=handler.redirect_request(request,None,302,'found',{},'https://release-assets.githubusercontent.com/asset.zip')
        self.assertIsNone(redirected.get_header('Authorization'))
        for url in ('http://api.github.com/file','https://github.com.evil.invalid/file'):
            with self.assertRaises(ValueError):handler.redirect_request(request,None,302,'found',{},url)

    def test_token_validation_and_mac_secret_not_in_process_arguments(self):
        token='ghp_example_for_test_only_000000'
        for bad in ('short','abc\nInjectedCommand','abc ; shell command'):
            with self.assertRaises(ValueError):validate_token(bad)
        first=subprocess.CompletedProcess([],0,'','');second=subprocess.CompletedProcess([],0,token+'\n','')
        with patch('signalstudio.github_credentials.subprocess.run',side_effect=[first,second]) as run:
            _mac('write',token)
        self.assertNotIn(token,str(run.call_args_list[0].args))
        self.assertIn(token,run.call_args_list[0].kwargs['input'])
        self.assertNotIn('shell',run.call_args_list[0].kwargs)

    @unittest.skipUnless(sys.platform=='win32','Windows Credential Manager requires native Windows')
    def test_windows_native_credential_roundtrip(self):
        import uuid
        service='SignalStudio.Test.'+uuid.uuid4().hex;token='ghp_dummy_test_0000000000000000'
        try:
            _windows('write',token,service);self.assertEqual(_windows('read',service=service),token)
        finally:_windows('delete',service=service)
        self.assertIsNone(_windows('read',service=service))

    @unittest.skipUnless(sys.platform=='win32','Windows Credential Manager requires native Windows')
    def test_windows_native_oauth_record_roundtrip(self):
        import uuid
        from signalstudio.github_signin import Login
        from teste.actualizari.test_signin import CLIENT,TOKEN,REFRESH
        service='SignalStudio.Test.OAuth.'+uuid.uuid4().hex
        login=Login(CLIENT,TOKEN,REFRESH,1800000000,'invited-user')
        record='sslogin_'+login.serialize().encode('utf-8').hex()
        try:
            _windows('write',record,service)
            restored=_windows('read',service=service)
            self.assertEqual(Login.parse(bytes.fromhex(restored[8:]).decode('utf-8')),login)
        finally:_windows('delete',service=service)
        self.assertIsNone(_windows('read',service=service))


if __name__=='__main__':unittest.main()
