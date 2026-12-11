import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import package_windows_installer as installer  # noqa: E402

pack = installer.pack
MODULE = b'"""A module."""\nfrom __future__ import annotations\nVALUE = 6 * 7\nif __name__ == "__main__":\n    print(VALUE, __doc__)\n'
READER = r'''
import hashlib, json, os, pathlib, sys, zipfile
import _worldward_pack as pack
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / 'game'))
import module
data = root / 'game' / 'data' / 'rules.json'
with open(data, 'rb') as stream:
    stream.seek(5000); piece = stream.read(3000); size = os.fstat(stream.fileno()).st_size
saved = root / 'game' / 'saves' / 'save.json'
saved.parent.mkdir()
saved.write_text('{"kept": true}', encoding='utf-8')
print(json.dumps({'value': module.VALUE, 'doc': module.__doc__,
    'source': hashlib.sha256((root / 'game' / 'module.py').read_bytes()).hexdigest(),
    'data': hashlib.sha256(data.read_bytes()).hexdigest(), 'text': json.loads(data.read_text(encoding='utf-8'))['n'],
    'piece': hashlib.sha256(piece).hexdigest(), 'size': size, 'stat': data.stat().st_size,
    'plain': (root / 'LICENSE').read_text(encoding='utf-8'), 'save': saved.read_text(encoding='utf-8'),
    'save_raw': pack._real_open(saved, 'rb').read().decode()}))
'''


class SealedFilesTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.stage = Path(self.folder.name)
        self.rules = json.dumps({'n': 12, 'pad': 'grain ' * 3000}).encode()
        files = {'game/module.py': MODULE, 'game/data/rules.json': self.rules, 'LICENSE': b'All rights reserved.',
                 'runtime/python/python.exe': b'MZ', 'WorldWard/static/app.js': b'let page = 1;',
                 'catalog/historical_details/parts/a.part0001': b'PK' * 40}
        for name, content in files.items():
            path = self.stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        self.site = self.stage / installer.SITE_PACKAGES
        self.site.mkdir(parents=True)
        self.added, self.originals = installer.seal_stage(self.stage, list(files), 'edition test')

    def tearDown(self):
        self.folder.cleanup()

    def run_python(self, *arguments):
        environment = {**os.environ, 'PYTHONPATH': str(self.site)}
        return subprocess.run([sys.executable, '-B', *arguments], capture_output=True, text=True, env=environment, check=True)

    def test_sealed_files_are_not_readable_but_keep_their_place_and_length(self):
        self.assertEqual(sorted(self.originals), ['game/data/rules.json', 'game/module.py'])
        raw = (self.stage / 'game/data/rules.json').read_bytes()
        self.assertEqual(len(raw), len(self.rules))
        self.assertNotIn(b'grain', raw)
        self.assertNotIn(b'VALUE', (self.stage / 'game/module.py').read_bytes())
        for name in ('LICENSE', 'runtime/python/python.exe', 'WorldWard/static/app.js',
                     'catalog/historical_details/parts/a.part0001'):
            self.assertNotIn(name, self.originals)
        self.assertEqual((self.stage / 'LICENSE').read_bytes(), b'All rights reserved.')

    def test_the_game_reads_exactly_the_released_bytes_and_saves_stay_plain(self):
        seen = json.loads(self.run_python('-c', READER, str(self.stage)).stdout)
        self.assertEqual((seen['value'], seen['doc'], seen['text']), (42, 'A module.', 12))
        self.assertEqual(seen['source'], hashlib.sha256(MODULE).hexdigest())
        self.assertEqual(seen['data'], hashlib.sha256(self.rules).hexdigest())
        self.assertEqual(seen['piece'], hashlib.sha256(self.rules[5000:8000]).hexdigest())
        self.assertEqual((seen['size'], seen['stat']), (len(self.rules), len(self.rules)))
        self.assertEqual(seen['plain'], 'All rights reserved.')
        self.assertEqual((seen['save'], seen['save_raw']), ('{"kept": true}', '{"kept": true}'))

    def test_a_sealed_python_file_runs_when_given_to_python_directly(self):
        self.assertEqual(self.run_python(str(self.stage / 'game/module.py')).stdout.strip(), '42 A module.')

    def test_reading_from_any_position_matches(self):
        key = pack.make_key('x')
        data = bytes(range(256)) * 40
        sealed = pack.combine(data, 0, key)
        for start in (0, 1, 4095, 4096, 5000, 10239):
            self.assertEqual(pack.combine(sealed[start:start + 777], start, key), data[start:start + 777])
        self.assertEqual(pack.unseal_python(pack.seal_python(MODULE)), MODULE)


if __name__ == '__main__':
    unittest.main()
