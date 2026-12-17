"""'Link this computer' against a stand-in account server (work order B4 calls)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import device_link
from device_link import DeviceLink, MemoryKeyStore, PrivateFileKeyStore, load_link_settings, link_from_path
from server import make_server

# Synthetic values for the stand-in server only. Nothing real.
KEY = 'standin-device-token-' + 'k' * 43
DEVICE_CODE = 'standin-device-code-' + 'c' * 40
USER_CODE = 'WXYZ-2345'


class StandIn:
    """A tiny account server: start, poll, me. The test presses 'Approve' by setting .answer."""
    def __init__(self):
        self.answer = 'pending'       # pending | refused | expired | approved | garbage
        self.linked = True
        self.down = False
        self.seen = []
        self.reply_style = 'object'   # or 'word': a bare JSON string
        self.verify_host = None
        self.redirect_me = None
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, data, headers=()):
                raw = json.dumps(data).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                for name, value in headers:
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', '0'))) or b'{}')
                outer.seen.append((self.path, body, self.headers.get('Authorization')))
                if outer.down:
                    return self.send(503, {'error': 'down'})
                if self.path == '/api/devices/link/start':
                    base = outer.verify_host or outer.url
                    return self.send(200, {'device_code': DEVICE_CODE, 'user_code': USER_CODE,
                        'verify_url': base + '/link?code=' + USER_CODE, 'expires_in': 600, 'interval': 1})
                if self.path == '/api/devices/link/poll':
                    if body.get('device_code') != DEVICE_CODE:
                        return self.send(400, {'status': 'expired'})
                    if outer.answer == 'approved':
                        return self.send(200, {'device_token': KEY, 'account': {'user_id': 'u-1', 'name': 'Test Player'}})
                    if outer.answer == 'garbage':
                        return self.send(200, {'device_token': 'short', 'account': {}})
                    word = outer.answer
                    return self.send(200, word if outer.reply_style == 'word' else {'status': word})
                self.send(404, {})

            def do_GET(self):
                outer.seen.append((self.path, None, self.headers.get('Authorization')))
                if outer.down:
                    return self.send(503, {'error': 'down'})
                if self.path == '/api/devices/me':
                    if outer.redirect_me:
                        return self.send(302, {}, [('Location', outer.redirect_me)])
                    if self.headers.get('Authorization') != 'Bearer ' + KEY or not outer.linked:
                        return self.send(401, {'linked': False})
                    return self.send(200, {'linked': True, 'account': {'user_id': 'u-1', 'name': 'Test Player'}})
                self.send(404, {})

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0

    def __call__(self):
        return self.now


class LinkCase(unittest.TestCase):
    def setUp(self):
        self.standin = StandIn()
        self.addCleanup(self.standin.close)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.saves = self.tmp / 'saves'
        self.saves.mkdir()
        self.private = self.tmp / 'private'
        self.clock = Clock()
        self.keys = MemoryKeyStore()
        self.opened = []

    def settings(self, **changes):
        base = {'enabled': True, 'required': True, 'server': self.standin.url,
                'private_dir': self.private, 'open_browser': True, 'recheck_hours': 24}
        return {**base, **changes}

    def link(self, **changes):
        return DeviceLink(self.settings(**changes), key_store=self.keys, edition='4.1.0',
                          device_name='TEST-PC', clock=self.clock, opener=self.opened.append)

    def linked(self):
        link = self.link()
        link.start()
        self.standin.answer = 'approved'
        self.assertEqual(link.check()['state'], 'linked')
        return link


class DeviceLinkTests(LinkCase):
    def test_off_without_settings(self):
        link = DeviceLink(None)
        status = link.status()
        self.assertEqual((status['enabled'], status['state'], status['must_link']), (False, 'off', False))
        link.require_for_new_game()
        with self.assertRaises(PermissionError):
            link.start()
        self.assertIsNone(link.recheck_in_background())
        self.assertEqual(self.standin.seen, [])

    def test_enabled_false_in_settings_is_off(self):
        link = DeviceLink(self.settings(enabled=False))
        self.assertEqual(link.status()['state'], 'off')
        link.require_for_new_game()

    def test_link_once_then_offline(self):
        link = self.link()
        self.assertTrue(link.status()['must_link'])
        with self.assertRaises(PermissionError):
            link.require_for_new_game()
        started = link.start()
        self.assertEqual(started['state'], 'pending')
        self.assertEqual(started['user_code'], USER_CODE)
        self.assertEqual(self.opened, [started['verify_url']])
        self.assertEqual(self.standin.seen[0][:2], ('/api/devices/link/start',
                         {'device_name': 'TEST-PC', 'app_edition': '4.1.0'}))
        self.assertEqual(link.check()['state'], 'pending')
        self.standin.answer = 'approved'
        self.assertEqual(link.check()['state'], 'pending', 'asked again sooner than the server allows')
        self.clock.now += 2
        done = link.check()
        self.assertEqual((done['state'], done['must_link'], done['account_name']), ('linked', False, 'Test Player'))
        link.require_for_new_game()
        self.assertEqual(self.keys.read(), KEY)
        # Next start, with no internet at all: still linked, still playable.
        self.standin.down = True
        again = self.link()
        self.assertEqual(again.status()['state'], 'linked')
        self.clock.now += 40 * 86400
        self.assertEqual(again.recheck()['state'], 'linked')
        self.assertEqual(again.status()['last_check'], 'offline')
        again.require_for_new_game()

    def test_account_server_closed_port_counts_as_offline(self):
        link = self.linked()
        self.standin.close()
        self.standin.close = lambda: None
        self.assertEqual(link.recheck(force=True)['state'], 'linked')
        fresh = DeviceLink(self.settings(), key_store=MemoryKeyStore(), device_name='TEST-PC', clock=self.clock)
        self.assertEqual(fresh.start()['notice'], 'offline')

    def test_unlinked_on_the_account_page_is_found_when_online(self):
        link = self.linked()
        self.assertEqual(link.recheck()['state'], 'linked')       # checked moments ago: no request
        self.assertFalse([c for c in self.standin.seen if c[0] == '/api/devices/me'])
        self.clock.now += 25 * 3600
        self.assertEqual(link.recheck()['last_check'], 'standing')
        self.standin.linked = False
        self.clock.now += 25 * 3600
        gone = link.recheck()
        self.assertEqual((gone['state'], gone['notice'], gone['must_link']), ('unlinked', 'removed', True))
        self.assertIsNone(self.keys.read())
        self.assertFalse((self.private / 'link-state.json').exists())
        with self.assertRaises(PermissionError):
            link.require_for_new_game()

    def test_refused_expired_and_unreadable(self):
        for answer, style in (('refused', 'object'), ('expired', 'word'), ('garbage', 'object')):
            self.standin.answer, self.standin.reply_style = 'pending', style
            link = self.link()
            link.start()
            self.standin.answer = answer
            result = link.check()
            self.assertEqual(result['state'], 'unlinked')
            self.assertEqual(result['notice'], 'unreadable' if answer == 'garbage' else answer)
            self.assertIsNone(self.keys.read())

    def test_code_runs_out_locally(self):
        link = self.link()
        link.start()
        self.clock.now += 601
        self.assertEqual(link.check()['notice'], 'expired')

    def test_only_the_account_servers_own_address_is_shown_or_opened(self):
        self.standin.verify_host = 'https://elsewhere.example'
        link = self.link()
        result = link.start()
        self.assertEqual((result['state'], result['notice']), ('unlinked', 'unreadable'))
        self.assertEqual(self.opened, [])

    def test_key_is_never_followed_to_another_address(self):
        other = StandIn()
        self.addCleanup(other.close)
        link = self.linked()
        self.standin.redirect_me = other.url + '/api/devices/me'
        self.assertEqual(link.recheck(force=True)['state'], 'linked')
        self.assertEqual(other.seen, [])

    def test_forget_and_cancel(self):
        link = self.link()
        link.start()
        self.assertEqual(link.cancel()['state'], 'unlinked')
        link = self.linked()
        forgotten = link.forget()
        self.assertEqual((forgotten['state'], forgotten['notice']), ('unlinked', 'forgotten'))
        self.assertIsNone(self.keys.read())

    def test_state_file_without_key_is_not_a_link(self):
        self.linked()
        self.keys.delete()
        self.assertEqual(self.link().status()['state'], 'unlinked')

    def test_a_store_that_cannot_keep_the_key_links_nothing(self):
        class Broken(MemoryKeyStore):
            def write(self, key):
                raise OSError('no')
        self.keys = Broken()
        link = self.link()
        link.start()
        self.standin.answer = 'approved'
        result = link.check()
        self.assertEqual((result['state'], result['notice']), ('unlinked', 'store'))

    def test_status_and_state_file_never_hold_the_key(self):
        link = self.link()
        seen = [json.dumps(link.start())]
        self.standin.answer = 'approved'
        seen.append(json.dumps(link.check()))
        seen.append(json.dumps(link.recheck(force=True)))
        seen.append((self.private / 'link-state.json').read_text())
        for text in seen:
            self.assertNotIn(KEY, text)
            self.assertNotIn(DEVICE_CODE, text)
            self.assertNotIn('token', text.lower())

    @unittest.skipIf(os.name == 'nt', 'owner-only file store is for systems without Credential Manager')
    def test_private_file_store(self):
        store = PrivateFileKeyStore(self.private)
        self.assertIsNone(store.read())
        store.write(KEY)
        self.assertEqual(store.read(), KEY)
        self.assertEqual((self.private / 'link.key').stat().st_mode & 0o777, 0o600)
        os.chmod(self.private / 'link.key', 0o644)
        self.assertIsNone(store.read(), 'a key others can read is not trusted')
        store.delete()
        store.delete()
        self.assertFalse((self.private / 'link.key').exists())


class SettingsTests(LinkCase):
    def write(self, folder=None, **changes):
        data = {'schema_version': 1, 'enabled': True, 'server': 'https://account.example',
                'required': True, 'private_dir': str(self.private)}
        data.update(changes)
        path = (folder or self.tmp) / 'link.json'
        path.write_text(json.dumps({k: v for k, v in data.items() if v is not None}))
        return path

    def test_good_settings(self):
        settings = load_link_settings(self.write(), self.saves)
        self.assertEqual(settings['server'], 'https://account.example')
        self.assertEqual((settings['recheck_hours'], settings['open_browser']), (24, True))

    def test_bad_settings_are_refused(self):
        app = Path(device_link.__file__).resolve().parent
        cases = [dict(server='http://account.example'), dict(server='http://127.0.0.1:9'),
                 dict(server='https://user:pw@account.example'), dict(server='https://account.example/path'),
                 dict(schema_version=2), dict(enabled='yes'), dict(required=None),
                 dict(private_dir='relative'), dict(private_dir=str(self.saves / 'x')),
                 dict(private_dir=str(app / 'private')), dict(device_token='anything'),
                 dict(recheck_hours=0)]
        for case in cases:
            with self.assertRaises(ValueError, msg=case):
                load_link_settings(self.write(**case), self.saves)
        with self.assertRaises(ValueError):
            load_link_settings(self.write(folder=self.saves), self.saves)
        with self.assertRaises(ValueError):
            load_link_settings(self.tmp / 'missing.json', self.saves)

    def test_unreadable_settings_fail_closed(self):
        link = link_from_path(self.tmp / 'missing.json', self.saves)
        status = link.status()
        self.assertEqual((status['enabled'], status['configuration_error']), (False, True))
        with self.assertRaises(PermissionError):
            link.require_for_new_game()
        self.assertEqual(link_from_path(None, self.saves).status()['configuration_error'], False)


class HostLinkTests(LinkCase):
    def host(self, link):
        buffer = io.StringIO()
        self.log = buffer
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stderr(buffer))
        stack.enter_context(contextlib.redirect_stdout(buffer))
        server = make_server(0, self.saves, **({'device_link': link} if link is not None else {}))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def stop():
            server.shutdown(); server.server_close(); thread.join()
        self.addCleanup(stop)
        self.url = f'http://127.0.0.1:{server.server_port}'
        self.token = self.call('/api/campaigns')['token']

    def call(self, path, data=None, token=None):
        headers = {'Content-Type': 'application/json', 'X-IRGS-Token': token or getattr(self, 'token', '')}
        request = Request(self.url + path, data=json.dumps(data).encode() if data is not None else None, headers=headers)
        with urlopen(request) as response:
            return json.load(response)

    def refused(self, path, data, token=None):
        with self.assertRaises(HTTPError) as caught:
            self.call(path, data, token)
        body = json.load(caught.exception)
        caught.exception.close()
        return caught.exception.code, body['error']

    def test_host_is_unchanged_while_switched_off(self):
        self.host(None)
        status = self.call('/api/link/status')
        self.assertEqual((status['enabled'], status['must_link']), (False, False))
        self.assertEqual(self.refused('/api/link/start', {})[0], 403)
        created = self.call('/api/create', {'name': 'No account needed', 'mode': 'creator'})
        self.assertEqual(created['name'], 'No account needed')
        self.assertEqual(self.standin.seen, [])
        with urlopen(self.url + '/link') as page:
            self.assertIn('Link this computer', page.read().decode())
        for name in ('/link.js', '/link.css', '/link-gate.js'):
            with urlopen(self.url + name) as page:
                self.assertTrue(page.read())

    def test_link_through_the_host_and_nothing_secret_reaches_saves_or_logs(self):
        # A game saved before linking was switched on.
        self.host(None)
        old = self.call('/api/create', {'name': 'Saved before', 'mode': 'creator'})
        link = self.link()
        self.host(link)
        self.assertTrue(self.call('/api/link/status')['must_link'])
        code, message = self.refused('/api/create', {'name': 'Too soon', 'mode': 'creator'})
        self.assertEqual(code, 403)
        self.assertIn('Link this computer', message)
        self.assertEqual(self.refused('/api/living-rise/create', {'name': 'Too soon'})[0], 403)
        self.assertEqual(self.refused('/api/fork', {'id': old['id'], 'mode': 'creator'})[0], 403)
        # The saved game is still listed, opens and can be changed.
        self.assertEqual([c['id'] for c in self.call('/api/campaigns')['campaigns']], [old['id']])
        self.assertEqual(self.call('/api/campaign/' + old['id'] + '?mode=creator')['name'], 'Saved before')
        self.assertEqual(self.refused('/api/link/start', {}, token='wrong')[0], 403)
        self.assertEqual(self.refused('/api/link/start', {'device_token': 'x'})[0], 400)
        started = self.call('/api/link/start', {})
        self.assertEqual((started['state'], started['user_code']), ('pending', USER_CODE))
        self.standin.answer = 'approved'
        self.clock.now += 2
        self.assertEqual(self.call('/api/link/check', {})['state'], 'linked')
        created = self.call('/api/create', {'name': 'After linking', 'mode': 'creator'})
        self.assertEqual(self.call('/api/link/recheck_now', {})['last_check'], 'standing')
        self.assertEqual(self.call('/api/link/status')['account_name'], 'Test Player')
        full = self.call('/api/campaign/' + created['id'] + '?mode=creator')
        everything = [self.log.getvalue(), json.dumps(full), json.dumps(self.call('/api/campaigns'))]
        for path in self.tmp.rglob('*'):
            if path.is_file():
                everything.append(path.read_text(encoding='utf-8', errors='replace'))
        for text in everything:
            self.assertNotIn(KEY, text)
            self.assertNotIn(DEVICE_CODE, text)
        for word in ('Test Player', 'TEST-PC', 'u-1'):
            self.assertNotIn(word, json.dumps(full), 'a save holds nothing about who owns it')
        self.assertEqual(self.keys.read(), KEY)


if __name__ == '__main__':
    unittest.main()
