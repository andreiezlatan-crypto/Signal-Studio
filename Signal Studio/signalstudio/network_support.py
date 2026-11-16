"""Verified HTTPS and credential-free error explanations for desktop/source builds."""
import errno
import importlib
import socket
import ssl
from urllib.error import URLError
from .paths import ASSETS_DIR


def tls_context():
    # Preserve OS/admin trust settings, then add public roots. A python.org
    # macOS installation may have no default CA file until its certificate
    # setup is run. Source launchers install pip, whose CA bundle can be used
    # without modifying the global Python installation.
    context = ssl.create_default_context()
    bundled = ASSETS_DIR / 'cacert.pem'
    if bundled.is_file():
        context.load_verify_locations(cafile=str(bundled))
    else:
        try:
            certifi = importlib.import_module('pip._vendor.certifi')
        except ImportError:
            certifi = None
        if certifi is not None:
            context.load_verify_locations(cafile=certifi.where())
    if not context.cert_store_stats()['x509_ca']:
        raise ValueError('TLS: Python nu are certificate CA disponibile. Repară mediul cu Start Signal Studio --repair sau configurează SSL_CERT_FILE cu un certificat CA valid.')
    return context


def network_error_message(error, host='GitHub'):
    reason = error.reason if isinstance(error, URLError) else error
    if isinstance(reason, ssl.SSLCertVerificationError):
        return 'TLS: certificatul HTTPS pentru '+host+' nu poate fi verificat. Verifică data calculatorului și certificatele CA; un proxy de firmă poate necesita certificatul organizației în SSL_CERT_FILE.'
    if isinstance(reason, ssl.SSLError):
        return 'TLS: conexiunea securizată la '+host+' a eșuat. Verifică proxy-ul, certificatele și data calculatorului.'
    if isinstance(reason, socket.gaierror):
        return 'DNS: adresa '+host+' sau a proxy-ului nu poate fi rezolvată. Verifică DNS-ul, VPN-ul și proxy-ul. Aceasta nu dovedește lipsa accesului general la Internet.'
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return 'Timeout: '+host+' nu a răspuns la timp. Reîncearcă și verifică VPN-ul, proxy-ul sau firewall-ul.'
    code = getattr(reason, 'errno', None)
    if isinstance(reason, PermissionError) or code in (errno.EACCES, errno.EPERM):
        return 'Acces de rețea blocat pentru procesul aplicației. Deschide proiectul direct din Finder cu Start Signal Studio.command și verifică permisiunile sau firewall-ul.'
    if code in (errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ECONNREFUSED, errno.ECONNRESET):
        return 'Conexiunea la '+host+' este blocată sau întreruptă. Verifică VPN-ul, proxy-ul și firewall-ul.'
    # Never include exception text: proxy URLs, headers or tokens can appear there.
    return 'Conexiunea HTTPS la '+host+' a eșuat. Folosește Diagnostic conexiune pentru verificarea separată a serverelor GitHub.'


def diagnose_github(opener=None):
    from .update_service import github_open
    from urllib.request import Request
    from urllib.error import HTTPError
    from urllib.parse import urlsplit
    opener = opener or github_open
    lines = ['Diagnostic GitHub · fără token sau autentificare']
    try:
        context = tls_context()
        lines.append('Certificate CA încărcate: ' + str(context.cert_store_stats()['x509_ca']))
    except (OSError, ValueError) as error:
        return '\n'.join(lines + [str(error)])
    for url in ('https://github.com/login/device', 'https://api.github.com/'):
        host = urlsplit(url).hostname
        try:
            with opener(Request(url, headers={'User-Agent': 'SignalStudio-Diagnostics'}), timeout=8, context=context) as response:
                response.read(1)
            lines.append(host + ': HTTPS OK')
        except HTTPError as error:
            lines.append(host + ': server accesibil, HTTP ' + str(error.code))
        except (URLError, OSError, ValueError) as error:
            message = str(error) if isinstance(error, ValueError) else network_error_message(error, host)
            lines.append(host + ': ' + message)
    lines.append('Acest test verifică transportul HTTPS, nu accesul contului la repository sau instalarea GitHub App.')
    return '\n'.join(lines)
