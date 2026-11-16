import io
import json
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from signalstudio import github_signin as g
from signalstudio.github_credentials import oauth_credential, validate_secret
from signalstudio.update_service import REPOSITORY


CLIENT = 'Iv1_example12345'
TOKEN = 'ghu_example_test_token_1234567890'
REFRESH = 'ghr_example_test_refresh_1234567890'


class Clock:
    def __init__(self):self.value=0;self.waits=[];self.cancelled=False
    def now(self):return self.value
    def wait(self,seconds):self.waits.append(seconds);self.value+=seconds;return self.cancelled
    def is_set(self):return self.cancelled


class DeviceSigninTests(unittest.TestCase):
    def device(self,clock=None):
        return g.DeviceCode(CLIENT,'device_code_example12345','ABCD-1234',900,5)

    def test_begin_uses_app_id_without_repo_scope_or_secret(self):
        seen=[]
        def request(url,form):
            seen.append((url,form))
            return dict(device_code='device_code_example12345',user_code='ABCD-1234',
                        verification_uri=g.VERIFY_URL,expires_in=900,interval=5)
        device=g.begin(CLIENT,request,lambda:100)
        self.assertEqual(device.deadline,1000)
        self.assertEqual(seen[0][1],{'client_id':CLIENT})
        self.assertNotIn(device.device_code,repr(device))
        for uri in ('http://github.com/login/device','https://github.com.evil/login/device'):
            with self.assertRaises(g.SigninError):
                g.begin(CLIENT,lambda *a:dict(device_code='device_code_example12345',user_code='ABCD-1234',verification_uri=uri,expires_in=900,interval=5))
        with self.assertRaisesRegex(g.SigninError,'configurată'):g.begin('')

    def test_pending_slowdown_identity_and_repository_verification(self):
        clock=Clock();responses=iter([{'error':'authorization_pending'},{'error':'slow_down'},
            {'access_token':TOKEN,'refresh_token':REFRESH,'expires_in':28800,'token_type':'bearer'}])
        seen=[]
        def request(url,form=None,token=None):
            seen.append((url,form,token))
            if url==g.TOKEN_URL:return next(responses)
            if url.endswith('/user'):return {'login':'invited-user'}
            return {'full_name':REPOSITORY}
        login=g.complete(self.device(),clock,request,clock.now)
        self.assertEqual(clock.waits,[5,5,10])
        self.assertEqual(login.login,'invited-user')
        self.assertEqual(seen[-1][2],TOKEN)
        self.assertEqual(seen[0][1]['grant_type'],'urn:ietf:params:oauth:grant-type:device_code')
        self.assertNotIn('client_secret',str(seen))
        self.assertNotIn(TOKEN,repr(login));self.assertNotIn(REFRESH,repr(login))

    def test_denial_expiry_cancellation_and_wrong_repository(self):
        for error in ('access_denied','expired_token','device_flow_disabled','incorrect_client_credentials'):
            clock=Clock()
            with self.subTest(error=error),self.assertRaises(g.SigninError) as caught:
                g.complete(self.device(),clock,lambda *a,**k:{'error':error,'error_description':TOKEN},clock.now)
            self.assertNotIn(TOKEN,str(caught.exception))
        clock=Clock();clock.cancelled=True
        with self.assertRaisesRegex(g.SigninError,'anulată'):
            g.complete(self.device(),clock,lambda *a:self.fail('Cancelled request'),clock.now)
        clock=Clock();clock.value=901
        with self.assertRaisesRegex(g.SigninError,'expirat'):
            g.complete(self.device(),clock,lambda *a:self.fail('Expired request'),clock.now)
        def request(url,form=None,token=None):
            if url==g.TOKEN_URL:return {'access_token':TOKEN,'token_type':'bearer'}
            return {'login':'user','full_name':'wrong/repo'}
        clock=Clock()
        with self.assertRaisesRegex(g.SigninError,'acces'):
            g.complete(self.device(),clock,request,clock.now)

    def test_refresh_rotation_without_client_secret_and_record_roundtrip(self):
        login=g.Login(CLIENT,TOKEN,REFRESH,100,'invited-user')
        with patch.object(g,'request_json'):
            self.assertIs(g.refresh(login,now=lambda:0),login)
        seen=[]
        def request(url,form):
            seen.append(form)
            return {'access_token':TOKEN+'new','refresh_token':REFRESH+'new','expires_in':28800,'token_type':'bearer'}
        fresh=g.refresh(login,request,lambda:100)
        self.assertEqual(fresh.expires_at,28900)
        self.assertEqual(fresh.login,'invited-user')
        self.assertEqual(seen,[dict(client_id=CLIENT,refresh_token=REFRESH,grant_type='refresh_token')])
        self.assertEqual(g.Login.parse(fresh.serialize()),fresh)
        with self.assertRaisesRegex(g.SigninError,'nou'):
            g.refresh(login,lambda *a:{'error':'bad_refresh_token'},lambda:100)

    def test_os_store_uses_separate_entry_and_safe_encoded_record(self):
        login=g.Login(CLIENT,TOKEN,REFRESH,100,'invited-user')
        with patch('signalstudio.github_credentials.sys.platform','darwin'),patch('signalstudio.github_credentials._mac') as backend:
            oauth_credential('write',login)
            args=backend.call_args.args
            self.assertEqual(args[0],'write');self.assertTrue(args[2].endswith('.DeviceLogin'))
            self.assertRegex(args[1],r'^sslogin_[a-f0-9]+$')
            self.assertEqual(validate_secret(args[1]),args[1])
            backend.return_value=args[1]
            self.assertEqual(oauth_credential('read'),login)

    def test_transport_posts_secrets_only_in_body_and_rejects_redirects(self):
        opener=unittest.mock.Mock();response=io.BytesIO(b'{"error":"authorization_pending"}')
        response.__enter__=lambda s:s
        opener.open.return_value=response
        with patch.object(g,'build_opener',return_value=opener):
            g.request_json(g.TOKEN_URL,{'device_code':'not_in_url','client_id':CLIENT})
        request=opener.open.call_args.args[0]
        self.assertNotIn('not_in_url',request.full_url)
        self.assertIn(b'not_in_url',request.data)
        with self.assertRaises(g.SigninError):g.NoRedirect().redirect_request(None,None,302,'',{},'https://evil.invalid')
        with patch.object(g,'build_opener',return_value=opener):
            opener.open.side_effect=HTTPError(g.TOKEN_URL,401,TOKEN,None,None)
            with self.assertRaises(g.SigninError) as caught:g.request_json(g.TOKEN_URL,{})
        self.assertNotIn(TOKEN,str(caught.exception))


if __name__=='__main__':unittest.main()
