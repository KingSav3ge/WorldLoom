"""'Link this computer': joins this installation to the player's account, once.

Ian's choice of 16 December 2026 is "link once, then offline": the first start
needs internet and an account, and after that the app plays offline.

This module is switched off unless the host is started with a link settings
file (WORLDLOOM_LINK_CONFIG or --link-config). With no settings file the host
behaves exactly as it did before this module existed.

What is kept where:
- The link key (the account server's device token) goes only to the key store:
  Windows Credential Manager on Windows, an owner-only file elsewhere. It is
  never written to a save, to the settings file, to the state file or to a log,
  and it is never sent to a page.
- The short-lived device code of a link in progress is held in memory only.
- The state file holds what a page may show: the account's display name, the
  computer's name and the dates. No key.

The account never reaches the Engine. A saved game holds nothing about who
owns it, and the link decides no outcome in play.

Standard library only. Built against the calls proposed to Emergent in
EMERGENT_WORK_ORDER_BATCH_3.md, step B4.
"""
import ctypes
import hashlib
import json
import os
import platform
import re
import stat
import threading
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SCHEMA = 'worldloom-link-1'
SETTINGS_FIELDS = {'schema_version', 'enabled', 'server', 'required', 'private_dir'}
OPTIONAL_SETTINGS = {'open_browser', 'recheck_hours'}
MAX_REPLY_BYTES = 65536
TIMEOUT_SECONDS = 10
# How often an online computer asks whether its link still stands. Not a game
# rule. The number is the builder's, kept in the settings file (recheck_hours).
DEFAULT_RECHECK_HOURS = 24
TOKEN_PATTERN = re.compile(r'[\x21-\x7e]{20,4096}')
CODE_PATTERN = re.compile(r'[\x21-\x7e]{8,512}')
USER_CODE_PATTERN = re.compile(r'[A-Za-z0-9][A-Za-z0-9 -]{2,23}')


class LinkError(Exception):
    """A link step failed. The message is fixed text and never carries a key."""


def _fail():
    raise ValueError('Invalid link settings')


# ---------------------------------------------------------------- settings

def load_link_settings(path, save_folder, *, allow_loopback_http=False):
    """Read and check the settings file. It holds no key and makes no request."""
    source = Path(__file__).resolve().parent.parent
    saves = Path(save_folder).resolve()
    path = Path(path).expanduser()
    if not path.is_absolute():
        _fail()
    path = path.resolve()
    if _inside(path, source) or _inside(path, saves):
        _fail()
    try:
        raw = path.read_bytes()
        if len(raw) > 16384:
            _fail()
        data = json.loads(raw.decode('utf-8-sig'))
    except (OSError, UnicodeError, ValueError):
        _fail()
    if (not isinstance(data, dict) or not SETTINGS_FIELDS <= set(data)
            or set(data) - SETTINGS_FIELDS - OPTIONAL_SETTINGS):
        _fail()
    if (type(data['schema_version']) is not int or data['schema_version'] != 1
            or type(data['enabled']) is not bool or type(data['required']) is not bool):
        _fail()
    server = _checked_server(data['server'], allow_loopback_http)
    if not isinstance(data['private_dir'], str) or not Path(data['private_dir']).is_absolute():
        _fail()
    private = Path(data['private_dir']).expanduser().resolve()
    if _inside(private, source) or _inside(private, saves):
        _fail()
    open_browser = data.get('open_browser', True)
    hours = data.get('recheck_hours', DEFAULT_RECHECK_HOURS)
    if type(open_browser) is not bool or type(hours) is not int or not 1 <= hours <= 24 * 90:
        _fail()
    return {'enabled': data['enabled'], 'required': data['required'], 'server': server,
            'private_dir': private, 'open_browser': open_browser, 'recheck_hours': hours}


def _inside(path, folder):
    return path == folder or folder in path.parents


def _checked_server(value, allow_loopback_http):
    if not isinstance(value, str) or len(value) > 200:
        _fail()
    parts = urlsplit(value)
    try:
        port = parts.port
    except ValueError:
        _fail()
    if (parts.username or parts.password or parts.query or parts.fragment
            or parts.path not in ('', '/') or not parts.hostname):
        _fail()
    loopback = parts.scheme == 'http' and parts.hostname == '127.0.0.1' and allow_loopback_http
    if parts.scheme != 'https' and not loopback:
        _fail()
    return f'{parts.scheme}://{parts.hostname}' + (f':{port}' if port else '')


# ---------------------------------------------------------------- key stores

class MemoryKeyStore:
    """For tests only: nothing is kept after the process ends."""
    def __init__(self):
        self.value = None

    def read(self):
        return self.value

    def write(self, key):
        self.value = key

    def delete(self):
        self.value = None


class PrivateFileKeyStore:
    """Owner-only file, for systems without Windows Credential Manager."""
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.folder / 'link.key'

    def read(self):
        try:
            if self.path.is_symlink():
                return None
            info = self.path.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_size > 8192:
                return None
            return self.path.read_text(encoding='ascii').strip() or None
        except (OSError, UnicodeError):
            return None

    def write(self, key):
        self.folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='ascii') as stream:
            stream.write(key)
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def delete(self):
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


class WindowsCredentialKeyStore:
    """Windows Credential Manager, a generic credential for this user on this computer.

    Windows keeps it encrypted for the signed-in Windows user. It does not roam
    to other computers (CRED_PERSIST_LOCAL_MACHINE).
    """
    CRED_TYPE_GENERIC = 1
    CRED_PERSIST_LOCAL_MACHINE = 2
    ERROR_NOT_FOUND = 1168

    def __init__(self, server):
        self.target = 'WorldLoom/link/' + hashlib.sha256(server.encode()).hexdigest()[:16]
        from ctypes import wintypes

        class CREDENTIAL(ctypes.Structure):
            _fields_ = [('Flags', wintypes.DWORD), ('Type', wintypes.DWORD),
                        ('TargetName', wintypes.LPWSTR), ('Comment', wintypes.LPWSTR),
                        ('LastWritten', wintypes.FILETIME), ('CredentialBlobSize', wintypes.DWORD),
                        ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)), ('Persist', wintypes.DWORD),
                        ('AttributeCount', wintypes.DWORD), ('Attributes', ctypes.c_void_p),
                        ('TargetAlias', wintypes.LPWSTR), ('UserName', wintypes.LPWSTR)]
        self.CREDENTIAL = CREDENTIAL
        api = ctypes.WinDLL('advapi32', use_last_error=True)
        api.CredWriteW.argtypes = [ctypes.POINTER(CREDENTIAL), wintypes.DWORD]
        api.CredWriteW.restype = wintypes.BOOL
        api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
        api.CredReadW.restype = wintypes.BOOL
        api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
        api.CredDeleteW.restype = wintypes.BOOL
        api.CredFree.argtypes = [ctypes.c_void_p]
        api.CredFree.restype = None
        self.api = api

    def read(self):
        pointer = ctypes.POINTER(self.CREDENTIAL)()
        if not self.api.CredReadW(self.target, self.CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
            return None
        try:
            item = pointer.contents
            raw = ctypes.string_at(item.CredentialBlob, item.CredentialBlobSize)
            return raw.decode('ascii') or None
        except (UnicodeError, ValueError):
            return None
        finally:
            self.api.CredFree(pointer)

    def write(self, key):
        raw = key.encode('ascii')
        blob = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
        item = self.CREDENTIAL()
        item.Type = self.CRED_TYPE_GENERIC
        item.TargetName = self.target
        item.Comment = 'WorldLoom link for this computer'
        item.CredentialBlobSize = len(raw)
        item.CredentialBlob = ctypes.cast(blob, ctypes.POINTER(ctypes.c_ubyte))
        item.Persist = self.CRED_PERSIST_LOCAL_MACHINE
        item.UserName = 'WorldLoom'
        if not self.api.CredWriteW(ctypes.byref(item), 0):
            raise OSError('Windows could not keep the link key')

    def delete(self):
        if not self.api.CredDeleteW(self.target, self.CRED_TYPE_GENERIC, 0):
            if ctypes.get_last_error() != self.ERROR_NOT_FOUND:
                raise OSError('Windows could not remove the link key')


def default_key_store(settings):
    if os.name == 'nt':
        return WindowsCredentialKeyStore(settings['server'])
    return PrivateFileKeyStore(settings['private_dir'])


# ---------------------------------------------------------------- account server calls

class _NoRedirect(HTTPRedirectHandler):
    # A redirect could carry the link key to another address. Refuse them all.
    def redirect_request(self, *args, **kwargs):
        return None


class LinkClient:
    def __init__(self, server):
        self.server = server
        self.opener = build_opener(_NoRedirect)

    def call(self, method, path, body=None, key=None):
        """Return (status, data). Raises LinkError('offline') when nothing answered."""
        headers = {'Accept': 'application/json', 'User-Agent': 'WorldLoom-local-host'}
        raw = None
        if body is not None:
            raw = json.dumps(body).encode()
            headers['Content-Type'] = 'application/json'
        if key is not None:
            headers['Authorization'] = 'Bearer ' + key
        request = Request(self.server + path, data=raw, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status, text = response.status, response.read(MAX_REPLY_BYTES + 1)
        except HTTPError as error:
            status = error.code
            try:
                text = error.read(MAX_REPLY_BYTES + 1)
            except OSError:
                text = b''
            finally:
                error.close()
        except (URLError, OSError, ValueError):
            # Deliberately no detail: an error text could echo a request.
            raise LinkError('offline') from None
        if len(text) > MAX_REPLY_BYTES:
            raise LinkError('unreadable')
        try:
            data = json.loads(text.decode('utf-8')) if text.strip() else None
        except (UnicodeError, ValueError):
            data = None
        return status, data


# ---------------------------------------------------------------- the service

MESSAGES = {
    'off': 'Account linking is switched off on this computer.',
    'unlinked': 'This computer is not linked to an account yet.',
    'pending': 'Waiting for you to approve this computer on your account page.',
    'linked': 'This computer is linked. You can play without internet.',
    'refused': 'The link was refused on the account page. Nothing was linked.',
    'expired': 'The code ran out before it was approved. Start again for a new code.',
    'offline': 'The account service could not be reached. Check the internet connection and try again.',
    'unreadable': 'The account service sent an answer this app could not read. Nothing was linked.',
    'removed': 'This computer was unlinked from the account. Link it again to start new games.',
    'forgotten': 'This computer has forgotten its link. To finish, also unlink it on your account page.',
    'store': 'Windows could not keep the link safely, so nothing was linked.',
    'gate': 'Link this computer to your account before starting a new game. Your saved games stay open.',
}


class DeviceLink:
    """One per host. Every method is safe to call from any request thread."""

    def __init__(self, settings=None, *, key_store=None, edition=None, device_name=None,
                 clock=time.time, opener=None):
        self.lock = threading.RLock()
        self.settings = settings if settings and settings['enabled'] else None
        self.error = False
        self.pending = None
        self.notice = None
        self.clock = clock
        self.opener = opener
        self.edition = edition if isinstance(edition, str) else 'unknown'
        self.checking = False
        if self.settings is None:
            return
        self.device_name = _clean_name(device_name or platform.node() or 'This computer')
        self.client = LinkClient(self.settings['server'])
        self.state_path = self.settings['private_dir'] / 'link-state.json'
        try:
            self.keys = key_store or default_key_store(self.settings)
            self.state = self._read_state()
            if self.state is not None and self.keys.read() is None:
                # A state file without its key is not a link.
                self._clear()
        except (OSError, AttributeError):
            self.error, self.state = True, None

    @classmethod
    def broken(cls):
        """Settings were given but could not be used: fail closed and say so."""
        link = cls(None)
        link.error = True
        return link

    # ---- what a page may see
    def status(self):
        with self.lock:
            if self.settings is None:
                return {'schema': SCHEMA, 'enabled': False, 'required': False, 'state': 'off',
                        'must_link': False, 'configuration_error': self.error,
                        'message': 'Account linking is switched on but its settings could not be read.'
                                   if self.error else MESSAGES['off']}
            state = 'linked' if self.state else 'pending' if self.pending else 'unlinked'
            result = {'schema': SCHEMA, 'enabled': True, 'required': self.settings['required'],
                      'state': state, 'must_link': self.settings['required'] and state != 'linked',
                      'configuration_error': self.error, 'device_name': self.device_name,
                      'account_site': self.settings['server'],
                      'message': MESSAGES[self.notice or state], 'notice': self.notice}
            if self.state:
                result.update(account_name=self.state['account_name'], linked_at=self.state['linked_at'],
                              last_checked_at=self.state.get('last_checked_at'),
                              last_check=self.state.get('last_check'))
            elif self.pending:
                result.update(user_code=self.pending['user_code'], verify_url=self.pending['verify_url'],
                              expires_in=max(0, int(self.pending['expires_at'] - self.clock())),
                              interval=self.pending['interval'])
            return result

    def require_for_new_game(self):
        """New games wait for the link. Saved games are never locked by it."""
        with self.lock:
            if self.settings is None and self.error:
                raise PermissionError('Account linking is switched on but its settings could not be read. '
                                      'New games are held until that is put right. Your saved games stay open.')
            if self.settings is not None and self.settings['required'] and not self.state:
                raise PermissionError(MESSAGES['gate'])

    # ---- linking
    def start(self):
        with self.lock:
            self._enabled()
            if self.state:
                return self.status()
            self.notice = None
            self.pending = None
            status, data = self._call('POST', '/api/devices/link/start',
                                      {'device_name': self.device_name, 'app_edition': self.edition})
            if status is None:
                return self.status()
            try:
                if status != 200 or not isinstance(data, dict):
                    raise ValueError
                code, user_code, url = data['device_code'], data['user_code'], data['verify_url']
                expires, interval = data['expires_in'], data.get('interval', 5)
                if (not isinstance(code, str) or not CODE_PATTERN.fullmatch(code)
                        or not isinstance(user_code, str) or not USER_CODE_PATTERN.fullmatch(user_code)
                        or type(expires) not in (int, float) or not 30 <= expires <= 3600
                        or type(interval) not in (int, float) or not 1 <= interval <= 60
                        or not self._own_address(url)):
                    raise ValueError
            except (KeyError, ValueError, TypeError):
                self.notice = 'unreadable'
                return self.status()
            self.pending = {'device_code': code, 'user_code': user_code, 'verify_url': url,
                            'expires_at': self.clock() + expires, 'interval': interval, 'next_poll': 0.0}
            if self.settings['open_browser'] and self.opener is not None:
                try:
                    self.opener(url)
                except Exception:   # the page also shows the address, so this is a convenience only
                    pass
            return self.status()

    def check(self):
        """Ask the account server once whether the code was approved."""
        with self.lock:
            self._enabled()
            pending = self.pending
            if self.state or pending is None:
                return self.status()
            now = self.clock()
            if now >= pending['expires_at']:
                self.pending, self.notice = None, 'expired'
                return self.status()
            if now < pending['next_poll']:
                return self.status()
            pending['next_poll'] = now + pending['interval']
            try:
                status, data = self.client.call('POST', '/api/devices/link/poll',
                                                {'device_code': pending['device_code']})
            except LinkError:
                return self.status()     # keep waiting: the code may still be approved
            word = data if isinstance(data, str) else data.get('status') if isinstance(data, dict) else None
            if isinstance(data, dict) and 'device_token' in data and status == 200:
                account = data.get('account')
                key = data['device_token']
                name = account.get('name') if isinstance(account, dict) else None
                if not isinstance(key, str) or not TOKEN_PATTERN.fullmatch(key) or not isinstance(name, str):
                    self.pending, self.notice = None, 'unreadable'
                    return self.status()
                try:
                    self.keys.write(key)
                    if self.keys.read() != key:
                        raise OSError
                    stamp = _stamp(now)
                    self.state = {'schema_version': 1, 'server': self.settings['server'],
                                  'device_name': self.device_name, 'account_name': _clean_name(name),
                                  'linked_at': stamp, 'last_checked_at': stamp, 'last_check': 'standing'}
                    self._write_state()
                except OSError:
                    self._clear()
                    self.pending, self.notice = None, 'store'
                    return self.status()
                self.pending = None
            elif word in ('refused', 'expired'):
                self.pending, self.notice = None, word
            elif word != 'pending':
                self.pending, self.notice = None, 'unreadable'
            return self.status()

    def cancel(self):
        with self.lock:
            self._enabled()
            self.pending, self.notice = None, None
            return self.status()

    def forget(self):
        """Remove the key from this computer. The account page still lists it until unlinked there."""
        with self.lock:
            self._enabled()
            self._clear()
            self.pending, self.notice = None, 'forgotten'
            return self.status()

    # ---- does the link still stand?
    def recheck(self, *, force=False):
        """When online, ask whether this computer is still linked. Offline changes nothing."""
        with self.lock:
            if self.settings is None or not self.state:
                return self.status()
            last = _unstamp(self.state.get('last_checked_at'))
            if not force and last is not None and self.clock() - last < self.settings['recheck_hours'] * 3600:
                return self.status()
            key = self.keys.read()
        if key is None:
            with self.lock:
                self._clear()
                self.notice = 'removed'
                return self.status()
        try:
            # The request runs outside the lock so a slow network never holds up play.
            status, data = self.client.call('GET', '/api/devices/me', key=key)
        except LinkError:
            status, data = None, None
        finally:
            key = None
        with self.lock:
            if not self.state:
                return self.status()
            gone = status in (401, 403, 404, 410) or (
                status == 200 and isinstance(data, dict) and data.get('linked') is False)
            if gone:
                # Only a clear answer from the account server unlinks. Saves are untouched.
                self._clear()
                self.notice = 'removed'
            elif status == 200:
                self.state.update(last_checked_at=_stamp(self.clock()), last_check='standing')
                name = data.get('account', {}).get('name') if isinstance(data, dict) and isinstance(
                    data.get('account'), dict) else None
                if isinstance(name, str) and name.strip():
                    self.state['account_name'] = _clean_name(name)
                self._write_state_quietly()
            else:
                self.state['last_check'] = 'offline'
            return self.status()

    def recheck_now(self):
        self._enabled()
        return self.recheck(force=True)

    def recheck_in_background(self):
        with self.lock:
            if self.settings is None or not self.state or self.checking:
                return None
            self.checking = True

        def run():
            try:
                self.recheck()
            except Exception:
                pass
            finally:
                self.checking = False
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    # ---- inside
    def _enabled(self):
        if self.settings is None or self.error:
            raise PermissionError(MESSAGES['off'] if not self.error else
                                  'Account linking is switched on but its settings could not be read.')

    def _call(self, method, path, body):
        try:
            return self.client.call(method, path, body)
        except LinkError as error:
            self.notice = str(error) if str(error) in MESSAGES else 'offline'
            return None, None

    def _own_address(self, url):
        """Only ever show or open an address on the account server named in the settings."""
        if not isinstance(url, str) or len(url) > 500 or any(c in url for c in '\r\n\t "<>\\'):
            return False
        try:
            parts, own = urlsplit(url), urlsplit(self.settings['server'])
            return (parts.scheme == own.scheme and parts.hostname == own.hostname
                    and parts.port == own.port and not parts.username and not parts.password)
        except ValueError:
            return False

    def _read_state(self):
        try:
            data = json.loads(self.state_path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return None
        except (OSError, UnicodeError, ValueError):
            return None
        if (not isinstance(data, dict) or data.get('schema_version') != 1
                or data.get('server') != self.settings['server']
                or not isinstance(data.get('account_name'), str)
                or not isinstance(data.get('linked_at'), str)):
            return None
        keep = ('schema_version', 'server', 'device_name', 'account_name', 'linked_at',
                'last_checked_at', 'last_check')
        return {name: data[name] for name in keep if isinstance(data.get(name), (str, int))}

    def _write_state(self):
        folder = self.state_path.parent
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        tmp = self.state_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(self.state_path)

    def _write_state_quietly(self):
        try:
            self._write_state()
        except OSError:
            pass

    def _clear(self):
        self.state = None
        try:
            self.keys.delete()
        except OSError:
            pass
        try:
            self.state_path.unlink()
        except OSError:
            pass


def _clean_name(value):
    text = ''.join(c for c in str(value) if c.isprintable()).strip()
    return text[:64] or 'This computer'


def _stamp(seconds):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(seconds))


def _unstamp(text):
    try:
        import calendar
        return calendar.timegm(time.strptime(text, '%Y-%m-%dT%H:%M:%SZ'))
    except (TypeError, ValueError):
        return None


def open_in_browser(url):
    import webbrowser
    webbrowser.open(url, new=2)


def link_from_path(path, save_folder, *, edition=None):
    """The host's way in: None means switched off, exactly as before."""
    if path is None:
        return DeviceLink(None)
    try:
        settings = load_link_settings(path, save_folder)
    except (ValueError, TypeError, OSError):
        return DeviceLink.broken()
    return DeviceLink(settings, edition=edition, opener=open_in_browser)
