"""GitHub Releases transport and verified installer staging (no Qt dependency)."""
from dataclasses import dataclass, asdict
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import ssl
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import zipfile
from .release_history import version_tuple
from .paths import ASSETS_DIR

REPOSITORY = 'andreiezlatan-crypto/Signal-Studio'
RELEASES_URL = 'https://github.com/'+REPOSITORY+'/releases'
API_URL = 'https://api.github.com/repos/'+REPOSITORY+'/releases/latest'
MAX_DOWNLOAD = 2*1024**3


def tls_context():
    bundled=ASSETS_DIR/'cacert.pem'
    return ssl.create_default_context(cafile=str(bundled) if bundled.is_file() else None)


@dataclass(frozen=True)
class Release:
    version: str
    notes: str
    page: str
    name: str = ''
    url: str = ''
    sha256: str = ''
    size: int = 0

    def payload(self): return asdict(self)


def asset_name(version, system=None, machine=None):
    version_tuple(version)
    system = system or platform.system(); machine = (machine or platform.machine()).lower()
    if system == 'Windows' and machine in ('amd64', 'x86_64', 'x64'):
        return f'SignalStudio-{version}-windows-x64-setup.exe'
    if system == 'Darwin' and machine in ('arm64', 'aarch64', 'x86_64', 'amd64'):
        arch = 'arm64' if machine in ('arm64', 'aarch64') else 'x64'
        return f'SignalStudio-{version}-macos-{arch}.zip'
    return ''


def trusted_download_url(url, version):
    return isinstance(url, str) and url.startswith(RELEASES_URL+'/download/v'+version+'/')


def parse_release(payload, current, system=None, machine=None):
    if payload.get('draft') or payload.get('prerelease'): return None
    tag = payload.get('tag_name', '')
    version_tuple(tag); version = tag.removeprefix('v')
    if version_tuple(version) <= version_tuple(current): return None
    expected = asset_name(version, system, machine)
    page = RELEASES_URL+'/tag/v'+version
    for asset in payload.get('assets', []):
        digest = asset.get('digest') or ''
        if (expected and asset.get('name') == expected and
                trusted_download_url(asset.get('browser_download_url'), version) and
                re.fullmatch(r'sha256:[a-fA-F0-9]{64}', digest)):
            size = asset.get('size', 0)
            if type(size) is not int or not 0 < size <= MAX_DOWNLOAD:
                raise ValueError('Dimensiune installer invalidă.')
            return Release(version, str(payload.get('body') or ''), page, expected,
                           asset['browser_download_url'], digest[7:].lower(), size)
    return Release(version, str(payload.get('body') or ''), page)


def check_latest(current, opener=urlopen):
    request = Request(API_URL, headers={'Accept':'application/vnd.github+json',
        'User-Agent':'SignalStudio/'+current, 'X-GitHub-Api-Version':'2022-11-28'})
    try:
        with opener(request, timeout=12, context=tls_context()) as response: raw = response.read(2*1024*1024+1)
    except HTTPError as error:
        if error.code == 404: return None
        raise
    if len(raw) > 2*1024*1024: raise ValueError('Răspuns GitHub prea mare.')
    return parse_release(json.loads(raw), current)


def verify_download(path, release):
    path = Path(path)
    if path.stat().st_size != release.size: raise ValueError('Installer incomplet.')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''): digest.update(block)
    if digest.hexdigest() != release.sha256: raise ValueError('Verificarea SHA-256 a installerului a eșuat.')
    return path


def download_release(release, cache, opener=urlopen, progress=None, cancelled=None):
    if not release.name or not trusted_download_url(release.url, release.version):
        raise ValueError('Nu există installer verificabil pentru acest sistem.')
    if Path(release.name).name != release.name or not re.fullmatch(r'[\w.\-]+', release.name):
        raise ValueError('Nume installer invalid.')
    folder = Path(cache)/release.version; folder.mkdir(parents=True, exist_ok=True)
    target = folder/release.name; temporary = target.with_suffix(target.suffix+'.part')
    try:
        request = Request(release.url, headers={'User-Agent':'SignalStudio-Updater'})
        with opener(request, timeout=20, context=tls_context()) as response, temporary.open('wb') as output:
            count = 0
            while True:
                if cancelled is not None and cancelled.is_set(): raise RuntimeError('Descărcare anulată.')
                block = response.read(1024*1024)
                if not block: break
                count += len(block)
                if count > release.size or count > MAX_DOWNLOAD: raise ValueError('Installer mai mare decât dimensiunea publicată.')
                output.write(block)
                if progress: progress(count, release.size)
            output.flush(); os.fsync(output.fileno())
        verify_download(temporary, release); os.replace(temporary, target)
        return target
    finally: temporary.unlink(missing_ok=True)


def validate_app_zip(path):
    """Permit bundle-relative symlinks, never links or entries outside the app."""
    with zipfile.ZipFile(path) as archive:
        size = 0
        links={PurePosixPath(item.filename) for item in archive.infolist() if stat.S_ISLNK(item.external_attr >> 16)}
        for item in archive.infolist():
            name = PurePosixPath(item.filename)
            if (name.is_absolute() or '..' in name.parts or '\\' in item.filename or
                    not name.parts or name.parts[0] != 'Signal Studio.app'):
                raise ValueError('Arhiva conține o cale în afara aplicației.')
            if any(parent in links for parent in name.parents):
                raise ValueError('Arhiva scrie printr-o legătură simbolică.')
            size += item.file_size
            if size > 5*MAX_DOWNLOAD: raise ValueError('Arhiva dezarhivată este prea mare.')
            if stat.S_ISLNK(item.external_attr >> 16):
                target = archive.read(item).decode('utf-8')
                if target.startswith('/') or '\\' in target: raise ValueError('Legătură invalidă în arhivă.')
                normalized = os.path.normpath(str(name.parent/PurePosixPath(target)))
                if normalized.split('/')[0] != 'Signal Studio.app': raise ValueError('Legătură în afara aplicației.')
        if 'Signal Studio.app/Contents/Info.plist' not in archive.namelist():
            raise ValueError('Lipsește aplicația macOS din arhivă.')


def install_command(path, release, cache, executable=None, system=None):
    """Prepare a detached helper; caller saves and closes the app before swap."""
    path = verify_download(path, release)
    executable = Path(executable or sys.executable).resolve()
    system = system or platform.system(); cache = Path(cache); cache.mkdir(parents=True, exist_ok=True)
    if system == 'Darwin':
        app = next((p for p in executable.parents if p.suffix == '.app'), None)
        if app is None and os.environ.get('SIGNAL_STUDIO_APP_BUNDLE'):
            app=Path(os.environ['SIGNAL_STUDIO_APP_BUNDLE']).resolve()
            if app.suffix!='.app' or not (app/'Contents/Info.plist').is_file():app=None
        if app is None: raise ValueError('Instalarea automată necesită aplicația .app instalată; folosește Releases pentru versiunea din surse.')
        if not os.access(app.parent, os.W_OK): raise ValueError('Folderul aplicației nu permite actualizare. Instalează în ~/Applications sau folosește installerul manual.')
        validate_app_zip(path)
        stage = Path(tempfile.mkdtemp(prefix='.signalstudio-update-', dir=app.parent))
        subprocess.run(['/usr/bin/ditto', '-x', '-k', str(path), str(stage)], check=True)
        fresh = stage/'Signal Studio.app'
        if not (fresh/'Contents/MacOS/SignalStudio').is_file(): raise ValueError('Executabil macOS lipsă.')
        helper = cache/'apply-update.sh'
        helper.write_text('''#!/bin/sh
set -eu
pid="$1"; app="$2"; fresh="$3"; backup="$4"; log="$5"
exec >>"$log" 2>&1
count=0
while kill -0 "$pid" 2>/dev/null; do
  count=$((count+1)); [ "$count" -lt 600 ] || exit 1
  sleep 1
done
mv "$app" "$backup"
if ! mv "$fresh" "$app"; then mv "$backup" "$app"; exit 1; fi
/usr/bin/open "$app"
''', encoding='utf-8')
        return ['/bin/sh', str(helper), str(os.getpid()), str(app), str(fresh),
                str(stage/'previous.app'), str(cache/'install.log')]
    if system == 'Windows':
        if not (executable.parent/'install.json').is_file():
            raise ValueError('Instalarea automată necesită versiunea instalată cu Setup.exe.')
        helper = cache/'apply-update.ps1'
        helper.write_text('''param([int]$ParentId, [string]$Installer)
$ErrorActionPreference = 'Stop'
$limit = (Get-Date).AddMinutes(10)
while (Get-Process -Id $ParentId -ErrorAction SilentlyContinue) {
  if ((Get-Date) -gt $limit) { exit 1 }
  Start-Sleep -Seconds 1
}
$process = Start-Process -FilePath $Installer -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/RESTART=1' -Wait -PassThru
exit $process.ExitCode
''', encoding='utf-8')
        return ['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(helper),
                '-ParentId',str(os.getpid()),'-Installer',str(path)]
    raise ValueError('Actualizarea automată nu este disponibilă pentru acest sistem.')
