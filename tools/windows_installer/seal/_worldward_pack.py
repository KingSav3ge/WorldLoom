"""Reads WorldWard's sealed files. Installed into the packaged Python by the installer.

The player installer stores the game's code and data scrambled, so opening a file in
Notepad or a browser shows nothing readable. This module unscrambles a file only as the
game reads it, and hands back exactly the released bytes, so every integrity check in
the Engine, App and Catalog still sees the reviewed release. It changes no game
behaviour and never touches a file opened for writing (saves, logs, settings).

This is a cover against casual browsing, not protection: the key is in this folder.

Two forms:
- Data files keep their length. Each byte is combined with a repeating key. The sealed
  files are listed in _worldward_sealed.txt beside this module.
- Python files become a short valid script that asks this module to run the real
  source, followed by that source, compressed, in one comment line. They still work
  when Python is given the file directly, when imported and when read and checked.
"""
import base64
import builtins
import hashlib
import io
import os
import zlib

PY_HEAD = b'#WWPACK1\n'
PY_CALL = b"__import__('_worldward_pack').run(__file__,globals())\n#"
KEY_BYTES = 4096

_HERE = os.path.dirname(os.path.abspath(__file__))
# <install>/runtime/python/Lib/site-packages -> <install>
ROOT = os.path.normcase(os.path.abspath(os.path.join(_HERE, '..', '..', '..', '..')))
_real_open = io.open
_key = b''
_sealed = frozenset()


def make_key(seed):
    return hashlib.shake_256(b'WorldWard sealed files ' + seed.encode('utf-8')).digest(KEY_BYTES)


def combine(data, position, key):
    """Combine data, which starts at byte `position` of its file, with the key."""
    if not data:
        return data
    start = position % len(key)
    stream = (key[start:] + key * (len(data) // len(key) + 1))[:len(data)]
    return (int.from_bytes(data, 'little') ^ int.from_bytes(stream, 'little')).to_bytes(len(data), 'little')


def seal_python(source):
    return PY_HEAD + PY_CALL + base64.b64encode(zlib.compress(source, 9)) + b'\n'


def unseal_python(sealed):
    if not sealed.startswith(PY_HEAD + PY_CALL):
        raise ValueError('Not a sealed WorldWard Python file')
    return zlib.decompress(base64.b64decode(sealed[len(PY_HEAD) + len(PY_CALL):]))


def run(path, namespace):
    """Run the real source of a sealed Python file in the module that asked."""
    with _real_open(path, 'rb') as stream:
        source = unseal_python(stream.read())
    exec(compile(source, path, 'exec', dont_inherit=True), namespace)


class _SealedData(io.FileIO):
    """A real, seekable file whose bytes are unscrambled as they are read."""

    def readinto(self, buffer):
        position = self.tell()
        count = super().readinto(buffer)
        if count:
            view = memoryview(buffer).cast('B')
            view[:count] = combine(bytes(view[:count]), position, _key)
        return count

    def read(self, size=-1):
        position = self.tell()
        return combine(super().read(size), position, _key)

    def readall(self):
        position = self.tell()
        return combine(super().readall(), position, _key)


def _kind(file):
    """'data' or 'python' for a sealed file of this install, else None."""
    try:
        path = os.path.normcase(os.path.abspath(os.fspath(file)))
    except (TypeError, ValueError):
        return None
    if not isinstance(path, str) or not path.startswith(ROOT + os.sep):
        return None
    if path[len(ROOT) + 1:].replace(os.sep, '/') in _sealed:
        return 'data'
    if path.endswith('.py'):
        try:
            with _real_open(path, 'rb') as stream:
                if stream.read(len(PY_HEAD)) == PY_HEAD:
                    return 'python'
        except OSError:
            return None
    return None


def sealed_open(file, mode='r', buffering=-1, encoding=None, errors=None, newline=None,
                closefd=True, opener=None):
    if (isinstance(file, (str, bytes, os.PathLike)) and opener is None and isinstance(mode, str)
            and not set(mode) & set('wax+')):
        kind = _kind(file)
        if kind:
            binary = 'b' in mode
            if binary and (encoding is not None or errors is not None or newline is not None):
                raise ValueError("binary mode doesn't take text arguments")
            if kind == 'data':
                raw = _SealedData(file, 'r')
                if binary and buffering == 0:
                    return raw
                stream = io.BufferedReader(raw)
            else:
                with _real_open(file, 'rb') as sealed:
                    stream = io.BytesIO(unseal_python(sealed.read()))
                stream.name = os.fspath(file)
            if binary:
                return stream
            return io.TextIOWrapper(stream, io.text_encoding(encoding), errors, newline)
    return _real_open(file, mode, buffering, encoding, errors, newline, closefd, opener)


def install():
    """Start reading sealed files. Does nothing in a folder that has none."""
    global _key, _sealed
    listing = os.path.join(_HERE, '_worldward_sealed.txt')
    if not os.path.isfile(listing) or io.open is sealed_open:
        return
    with _real_open(listing, 'r', encoding='utf-8') as stream:
        lines = stream.read().splitlines()
    _key = make_key(lines[0])
    _sealed = frozenset(os.path.normcase(name).replace(os.sep, '/') for name in lines[1:] if name)
    io.open = sealed_open
    builtins.open = sealed_open
