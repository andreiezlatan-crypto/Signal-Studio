"""GitHub App device authorization. No client secret or Qt dependency.

Protocol: https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app
"""
from dataclasses import dataclass, field, asdict
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, HTTPRedirectHandler, HTTPSHandler, build_opener

from .paths import ASSETS_DIR
from .github_credentials import validate_token
from .update_service import REPOSITORY, tls_context
from .network_support import network_error_message

VERIFY_URL = 'https://github.com/login/device'
TOKEN_URL = 'https://github.com/login/oauth/access_token'


class SigninError(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise SigninError('GitHub a redirecționat autentificarea. Încearcă din nou.')


def client_id():
    value = os.environ.get('SIGNAL_STUDIO_GITHUB_CLIENT_ID', '').strip()
    if not value:
        value = json.loads((ASSETS_DIR / 'github_app.json').read_text(encoding='utf-8')).get('client_id', '').strip()
    if value and not re.fullmatch(r'[A-Za-z0-9_]{6,128}', value):
        raise SigninError('Client ID GitHub invalid. Consultă ghidul GITHUB_SIGNIN.md.')
    return value


def request_json(url, form=None, token=None):
    # Fixed GitHub endpoints only. Authorization and device codes never follow redirects.
    if url not in (TOKEN_URL, 'https://github.com/login/device/code',
                   'https://api.github.com/user', 'https://api.github.com/repos/' + REPOSITORY):
        raise SigninError('Adresă GitHub nepermisă.')
    headers = {'Accept': 'application/json', 'User-Agent': 'SignalStudio-SignIn'}
    data = None
    if form is not None:
        data = urlencode(form).encode('ascii')
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
    if token:
        headers['Authorization'] = 'Bearer ' + validate_token(token)
    request = Request(url, data=data, headers=headers)
    try:
        with build_opener(HTTPSHandler(context=tls_context()), NoRedirect()).open(request, timeout=12) as response:
            raw = response.read(1024 * 1024 + 1)
    except HTTPError as error:
        if error.code in (401, 403, 404):
            raise SigninError('Acces GitHub refuzat. Reconectează contul și verifică invitația și instalarea GitHub App pe repository.') from None
        raise SigninError('GitHub nu poate finaliza conectarea acum. Încearcă din nou.') from None
    except (URLError, TimeoutError, OSError) as error:
        from urllib.parse import urlsplit
        raise SigninError(network_error_message(error, urlsplit(url).hostname)) from None
    if len(raw) > 1024 * 1024:
        raise SigninError('Răspuns GitHub prea mare.')
    try:
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise ValueError()
        return value
    except (ValueError, UnicodeError):
        raise SigninError('Răspuns GitHub invalid.') from None


def oauth_error(payload):
    messages = {
        'access_denied': 'Conectarea a fost refuzată în GitHub.',
        'expired_token': 'Codul GitHub a expirat. Apasă din nou Conectează-te cu GitHub.',
        'token_expired': 'Codul GitHub a expirat. Apasă din nou Conectează-te cu GitHub.',
        'device_flow_disabled': 'Proprietarul trebuie să activeze Enable Device Flow în GitHub App.',
        'incorrect_client_credentials': 'Client ID nu este acceptat de GitHub. Verifică înregistrarea aplicației.',
        'bad_refresh_token': 'Autorizarea GitHub a expirat sau a fost revocată. Conectează-te din nou.',
    }
    # Do not display arbitrary server text, which could contain credentials.
    raise SigninError(messages.get(payload.get('error'), 'GitHub nu a acceptat autorizarea. Conectează-te din nou.'))


@dataclass(frozen=True)
class DeviceCode:
    client_id: str
    device_code: str = field(repr=False)
    user_code: str
    deadline: float
    interval: float


@dataclass(frozen=True)
class Login:
    client_id: str
    access_token: str = field(repr=False)
    refresh_token: str = field(default='', repr=False)
    expires_at: float = 0
    login: str = ''

    def serialize(self):
        return json.dumps(asdict(self))

    @classmethod
    def parse(cls, text):
        data = json.loads(text)
        obj = cls(**data)
        validate_token(obj.access_token)
        if obj.refresh_token:
            validate_token(obj.refresh_token)
        if not re.fullmatch(r'[A-Za-z0-9_]{6,128}', obj.client_id):
            raise ValueError('Client ID invalid.')
        if type(obj.expires_at) not in (int, float) or not 0 <= obj.expires_at < 1e12:
            raise ValueError('Expirare invalidă.')
        if not isinstance(obj.login, str) or len(obj.login) > 100:
            raise ValueError('Cont invalid.')
        return obj


def begin(client, request=request_json, now=time.monotonic):
    if not client:
        raise SigninError('Conectarea GitHub nu este configurată încă. Proprietarul trebuie să adauge Client ID; vezi GITHUB_SIGNIN.md.')
    payload = request('https://github.com/login/device/code', {'client_id': client})
    if 'error' in payload:
        oauth_error(payload)
    try:
        if payload['verification_uri'] != VERIFY_URL:
            raise ValueError()
        code = payload['user_code']
        device = payload['device_code']
        expiry = int(payload['expires_in'])
        interval = int(payload['interval'])
        if (not re.fullmatch(r'[A-Z0-9]{4}-[A-Z0-9]{4}', code) or
                not re.fullmatch(r'[A-Za-z0-9_\-]{10,256}', device) or
                not 1 <= expiry <= 1800 or not 1 <= interval <= 900):
            raise ValueError()
        return DeviceCode(client, device, code, now() + expiry, interval)
    except (KeyError, TypeError, ValueError):
        raise SigninError('Codul de autorizare primit de la GitHub nu este valid.') from None


def token_login(payload, client, login='', now=time.time):
    if 'error' in payload:
        oauth_error(payload)
    try:
        token = validate_token(payload['access_token'])
        refresh = validate_token(payload['refresh_token']) if payload.get('refresh_token') else ''
        expires = int(payload.get('expires_in', 0))
        if payload.get('token_type', '').lower() != 'bearer' or not 0 <= expires <= 365 * 86400:
            raise ValueError()
        return Login(client, token, refresh, now() + expires if expires else 0, login)
    except (KeyError, TypeError, ValueError):
        raise SigninError('Credentialul primit de la GitHub nu este valid.') from None


def complete(device, cancelled, request=request_json, now=time.monotonic):
    interval = device.interval
    while now() < device.deadline:
        if cancelled.wait(min(interval, max(0, device.deadline - now()))):
            raise SigninError('Conectarea GitHub a fost anulată.')
        if now() >= device.deadline:
            break
        payload = request(TOKEN_URL, {'client_id': device.client_id, 'device_code': device.device_code,
                                     'grant_type': 'urn:ietf:params:oauth:grant-type:device_code'})
        if cancelled.is_set():
            raise SigninError('Conectarea GitHub a fost anulată.')
        if payload.get('error') == 'authorization_pending':
            continue
        if payload.get('error') == 'slow_down':
            interval += 5
            continue
        result = token_login(payload, device.client_id)
        user = request('https://api.github.com/user', token=result.access_token)
        repo = request('https://api.github.com/repos/' + REPOSITORY, token=result.access_token)
        if repo.get('full_name', '').casefold() != REPOSITORY.casefold() or not user.get('login'):
            raise SigninError('Contul nu are acces la repository-ul Signal Studio.')
        return Login(result.client_id, result.access_token, result.refresh_token, result.expires_at, str(user['login']))
    raise SigninError('Codul GitHub a expirat. Apasă din nou Conectează-te cu GitHub.')


def refresh(login, request=request_json, now=time.time):
    if not login.expires_at or now() < login.expires_at - 60:
        return login
    if not login.refresh_token:
        raise SigninError('Autorizarea GitHub a expirat. Conectează-te din nou.')
    return token_login(request(TOKEN_URL, {'client_id': login.client_id, 'refresh_token': login.refresh_token,
                                         'grant_type': 'refresh_token'}), login.client_id, login.login, now)
