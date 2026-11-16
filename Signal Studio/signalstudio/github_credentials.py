"""Individual GitHub credentials in OS storage, never in sessions or installers."""
import ctypes
from ctypes import wintypes
import os
import re
import subprocess
import sys

SERVICE='SignalStudio.GitHub.andreiezlatan-crypto.Signal-Studio'


def validate_token(token):
    token=token.strip()
    if not re.fullmatch(r'[A-Za-z0-9_]{10,1024}',token):
        raise ValueError('Introdu un token GitHub valid, fără spații sau rânduri noi.')
    return token


def validate_secret(value):
    if isinstance(value,str) and value.startswith('sslogin_') and len(value)<16384:
        from .github_signin import Login
        Login.parse(bytes.fromhex(value[8:]).decode('utf-8'))
        return value
    return validate_token(value)


def _mac(action,token=None,service=SERVICE):
    if action=='read':
        result=subprocess.run(['/usr/bin/security','find-generic-password','-s',service,'-a','GitHub','-w'],capture_output=True,text=True,timeout=20)
        if result.returncode==44:return None
        if result.returncode:raise RuntimeError('Keychain nu a permis citirea credentialului GitHub.')
        return result.stdout.strip() or None
    if action=='delete':
        result=subprocess.run(['/usr/bin/security','delete-generic-password','-s',service,'-a','GitHub'],capture_output=True,timeout=20)
        if result.returncode not in (0,44):raise RuntimeError('Keychain nu a permis ștergerea credentialului GitHub.')
        return
    # The secret is passed on stdin, never in process arguments or a shell.
    token=validate_secret(token)
    result=subprocess.run(['/usr/bin/security','-i'],input=f'add-generic-password -U -s {service} -a GitHub -w {token}\nquit\n',
                          capture_output=True,text=True,timeout=30)
    if result.returncode or _mac('read',service=service)!=token:
        raise RuntimeError('Tokenul nu a putut fi păstrat în Keychain. Poți folosi autentificarea numai pentru sesiunea curentă.')


def _windows(action,token=None,service=SERVICE):
    class Credential(ctypes.Structure):
        _fields_=[('Flags',wintypes.DWORD),('Type',wintypes.DWORD),('TargetName',wintypes.LPWSTR),
            ('Comment',wintypes.LPWSTR),('LastWritten',wintypes.FILETIME),('CredentialBlobSize',wintypes.DWORD),
            ('CredentialBlob',ctypes.POINTER(ctypes.c_ubyte)),('Persist',wintypes.DWORD),('AttributeCount',wintypes.DWORD),
            ('Attributes',ctypes.c_void_p),('TargetAlias',wintypes.LPWSTR),('UserName',wintypes.LPWSTR)]
    api=ctypes.WinDLL('Advapi32.dll',use_last_error=True);pointer=ctypes.POINTER(Credential)
    api.CredReadW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.POINTER(pointer)];api.CredReadW.restype=wintypes.BOOL
    api.CredWriteW.argtypes=[pointer,wintypes.DWORD];api.CredWriteW.restype=wintypes.BOOL
    api.CredDeleteW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD];api.CredDeleteW.restype=wintypes.BOOL
    api.CredFree.argtypes=[ctypes.c_void_p];api.CredFree.restype=None
    if action=='read':
        found=pointer()
        if not api.CredReadW(service,1,0,ctypes.byref(found)):
            if ctypes.get_last_error()==1168:return None
            raise RuntimeError('Credential Manager nu a permis citirea tokenului GitHub.')
        try:return ctypes.string_at(found.contents.CredentialBlob,found.contents.CredentialBlobSize).decode('utf-8')
        finally:api.CredFree(found)
    if action=='delete':
        if not api.CredDeleteW(service,1,0) and ctypes.get_last_error()!=1168:raise RuntimeError('Credential Manager nu a permis ștergerea tokenului.')
        return
    value=validate_secret(token).encode('utf-8');buffer=(ctypes.c_ubyte*len(value)).from_buffer_copy(value)
    item=Credential();item.Type=1;item.TargetName=service;item.UserName='GitHub'
    item.CredentialBlobSize=len(value);item.CredentialBlob=buffer;item.Persist=2
    if not api.CredWriteW(ctypes.byref(item),0):raise RuntimeError('Tokenul nu a putut fi păstrat în Credential Manager.')


def credential(action,token=None):
    if sys.platform=='darwin':return _mac(action,token)
    if sys.platform=='win32':return _windows(action,token)
    if action=='read':return None
    raise RuntimeError('Stocarea securizată este disponibilă pe Windows și macOS.')


def read_token():
    value=os.environ.get('SIGNAL_STUDIO_GITHUB_TOKEN')
    return validate_token(value) if value else credential('read')


def oauth_credential(action,login=None):
    """Atomic token + refresh token record in a separate OS credential entry."""
    from .github_signin import Login
    # An encoded record remains one argument in macOS security's interactive
    # command parser. JSON quotes/spaces must never be interpreted as commands.
    value='sslogin_'+login.serialize().encode('utf-8').hex() if login is not None else None
    service=SERVICE+'.DeviceLogin'
    if sys.platform=='darwin':result=_mac(action,value,service)
    elif sys.platform=='win32':result=_windows(action,value,service)
    elif action=='read':return None
    else:raise RuntimeError('Stocarea securizată este disponibilă pe Windows și macOS.')
    return Login.parse(bytes.fromhex(result[8:]).decode('utf-8')) if action=='read' and result else None
