import errno
import io
from pathlib import Path
import socket
import ssl
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock
from urllib.error import URLError, HTTPError

from signalstudio import network_support as network
from signalstudio import github_signin


class NetworkTests(unittest.TestCase):
    def test_source_python_with_no_default_roots_loads_available_ca_bundle(self):
        # Reproduce python.org macOS: SSL context has zero roots initially.
        empty=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.assertEqual(empty.cert_store_stats()['x509_ca'],0)
        with TemporaryDirectory() as folder,patch.object(network,'ASSETS_DIR',Path(folder)),patch.object(network.ssl,'create_default_context',return_value=empty):
            context=network.tls_context()
        self.assertGreater(context.cert_store_stats()['x509_ca'],0)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)

    def test_packaged_bundle_adds_to_default_trust_without_pip(self):
        from pip._vendor import certifi
        with TemporaryDirectory() as folder:
            target=Path(folder)/'cacert.pem';target.write_bytes(Path(certifi.where()).read_bytes())
            with patch.object(network,'ASSETS_DIR',Path(folder)),patch.object(network.importlib,'import_module',side_effect=AssertionError('Packaged app must not import pip')):
                context=network.tls_context()
            self.assertGreater(context.cert_store_stats()['x509_ca'],0)
            self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)

    def test_empty_trust_without_bundle_fails_closed_with_certificate_message(self):
        empty=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with TemporaryDirectory() as folder,patch.object(network,'ASSETS_DIR',Path(folder)),patch.object(network.ssl,'create_default_context',return_value=empty),patch.object(network.importlib,'import_module',side_effect=ImportError()):
            with self.assertRaisesRegex(ValueError,'certificate CA'):network.tls_context()
        self.assertEqual(empty.verify_mode,ssl.CERT_REQUIRED)

    def test_error_classification_never_exposes_exception_text(self):
        secret='ghu_private_example_123456789'
        errors=[(socket.gaierror(8,secret),'DNS:'),
                (ssl.SSLCertVerificationError(1,secret),'TLS:'),
                (ssl.SSLError(1,secret),'TLS:'),(TimeoutError(secret),'Timeout:'),
                (PermissionError(errno.EPERM,secret),'blocat'),
                (ConnectionRefusedError(errno.ECONNREFUSED,secret),'întreruptă'),
                (OSError(secret),'Diagnostic conexiune')]
        for error,expected in errors:
            with self.subTest(expected=expected):
                message=network.network_error_message(URLError(error),'github.com')
                self.assertIn(expected,message);self.assertNotIn(secret,message)

    def test_diagnostics_are_unauthenticated_and_check_both_hosts(self):
        seen=[]
        def opener(request,**kwargs):
            seen.append(request)
            if request.full_url.startswith('https://github.com/'):
                raise URLError(socket.gaierror(8,'secret-proxy-password'))
            raise HTTPError(request.full_url,403,'secret-header',None,None)
        report=network.diagnose_github(opener)
        self.assertIn('github.com: DNS:',report)
        self.assertIn('api.github.com: server accesibil, HTTP 403',report)
        self.assertNotIn('secret',report)
        self.assertEqual(len(seen),2)
        self.assertTrue(all(request.get_header('Authorization') is None and request.data is None for request in seen))

    def test_signin_preserves_actionable_tls_and_dns_categories(self):
        for error,expected in [(ssl.SSLCertVerificationError(1,'secret'),'TLS:'),(socket.gaierror(8,'secret'),'DNS:')]:
            opener=Mock();opener.open.side_effect=URLError(error)
            with patch.object(github_signin,'build_opener',return_value=opener),self.assertRaisesRegex(github_signin.SigninError,expected):
                github_signin.request_json(github_signin.TOKEN_URL,{'device_code':'secret'})


if __name__=='__main__':unittest.main()
