"""Build the WorldWard installer for Windows (WorldWard-<edition>-Setup.exe).

The installer holds exactly the Windows package (package_windows.py: the verified
development inventory plus the pinned official Python), wrapped by NSIS with a
Start menu shortcut, an optional desktop shortcut and an uninstaller, and adds
WorldWard.exe, which opens the game in its own window instead of a browser tab. It installs
for the current user without an administrator prompt. Uninstalling removes only
the files listed at build time, so saves are kept unless the player asks.

By default the game's code and data are sealed: stored scrambled, and unscrambled
only as the game reads them (tools/windows_installer/seal). Every file the game reads
is byte for byte the released one, so its own integrity checks pass unchanged. It is a
cover against casual browsing, not protection. --plain leaves the files readable.

Needs NSIS 3 (makensis): `apt install nsis` on Linux, or https://nsis.sourceforge.io
on Windows. Never includes user data, saves or settings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import zipfile

from verify_development import ROOT

sys.path.insert(0, str(Path(__file__).resolve().parent / 'windows_installer' / 'seal'))
import _worldward_pack as pack  # noqa: E402

PREFIX = 'WorldWard/'
INSTALLER = ROOT / 'tools' / 'windows_installer'
# Files the installer adds itself; a package entry may not use these names.
RESERVED = {'uninstall.exe', 'worldward.ico', 'worldward.exe', 'worldward-window.ps1'}
# Windows allows 259 characters in a path. The default folder
# (C:\Users\<name>\AppData\Local\Programs\WorldWard\) leaves this much for ours.
MAX_RELATIVE_PATH = 180


def find_makensis(explicit: Path | None) -> str:
    if explicit:
        return str(explicit)
    found = shutil.which('makensis')
    if found:
        return found
    for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')):
        candidate = Path(base) / 'NSIS' / 'makensis.exe' if base else None
        if candidate and candidate.is_file():
            return str(candidate)
    raise SystemExit('NSIS (makensis) was not found. Install NSIS 3, or pass --makensis.')


def version4(version: str) -> str:
    numbers = version.split('-')[0].split('.')
    return '.'.join((numbers + ['0'] * 4)[:4])


def stage_package(package: Path, stage: Path) -> list[str]:
    """Unpack the Windows package into stage and return its file paths."""
    files: list[str] = []
    with zipfile.ZipFile(package) as archive:
        for entry in archive.infolist():
            name = entry.filename
            if entry.is_dir():
                continue
            if not name.startswith(PREFIX) or '\\' in name or ':' in name:
                raise SystemExit('Unexpected package path: ' + name)
            relative = name[len(PREFIX):]
            parts = PurePosixPath(relative).parts
            if not parts or any(part in {'', '.', '..'} for part in parts):
                raise SystemExit('Unsafe package path: ' + name)
            if len(relative) > MAX_RELATIVE_PATH:
                raise SystemExit('Path too long for a Windows install: ' + relative)
            if relative.lower() in RESERVED or '$' in relative or '"' in relative:
                raise SystemExit('Package path cannot be installed: ' + relative)
            target = stage.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(entry))
            files.append(relative)
    for needed in ('Start-WorldWard.cmd', 'runtime/python/python.exe', 'WorldWard/server.py',
                   'FulcrumEngine/Start-WorldWard-Host.ps1'):
        if needed not in files:
            raise SystemExit('The Windows package lacks ' + needed)
    return files


# Left readable: the packaged Python, the launchers, the pages the browser loads, the
# licences and notices people must be able to read, the edition, and the split
# historical archive (binary pieces whose size and identity the game checks on disk).
PLAIN_FOLDERS = ('runtime/', 'WorldWard/static/', 'catalog/historical_details/parts/')
PLAIN_FILES = {'LICENSE', 'LICENSE.txt', 'THIRD_PARTY_NOTICES.md', 'VERSION.json'}
PLAIN_SUFFIXES = ('.cmd', '.ps1', '.exe', '.ico')
SITE_PACKAGES = 'runtime/python/Lib/site-packages'


def stays_plain(relative: str) -> bool:
    return (relative.startswith(PLAIN_FOLDERS) or relative in PLAIN_FILES
            or relative.lower().endswith(PLAIN_SUFFIXES) or 'licenses' in PurePosixPath(relative).parts)


def seal_stage(stage: Path, files: list[str], seed: str) -> tuple[list[str], dict[str, str]]:
    """Seal the staged game files in place. Returns the files added and each sealed
    file's original SHA-256, for the check that follows."""
    key = pack.make_key(seed)
    originals: dict[str, str] = {}
    data_files: list[str] = []
    for relative in sorted(files):
        if stays_plain(relative):
            continue
        path = stage.joinpath(*PurePosixPath(relative).parts)
        content = path.read_bytes()
        if not content:
            continue
        originals[relative] = hashlib.sha256(content).hexdigest()
        if relative.endswith('.py'):
            path.write_bytes(pack.seal_python(content))
        else:
            path.write_bytes(pack.combine(content, 0, key))
            data_files.append(relative)
    site = stage.joinpath(*PurePosixPath(SITE_PACKAGES).parts)
    if not site.is_dir():
        raise SystemExit('The packaged Python has no site-packages folder')
    added = []
    for name in ('_worldward_pack.py', 'sitecustomize.py'):
        if (site / name).exists():
            raise SystemExit('The packaged Python already has ' + name)
        (site / name).write_bytes((INSTALLER / 'seal' / name).read_bytes())
        added.append(SITE_PACKAGES + '/' + name)
    (site / '_worldward_sealed.txt').write_text('\n'.join([seed] + data_files) + '\n', encoding='utf-8')
    added.append(SITE_PACKAGES + '/_worldward_sealed.txt')
    return added, originals


CHECK_SEALED = r'''
import hashlib, json, pathlib, sys
import _worldward_pack as pack
root = pathlib.Path(sys.argv[1])
originals = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))
assert open is pack.sealed_open, 'the sealed-file reader did not start'
for name, expected in originals.items():
    path = root.joinpath(*name.split('/'))
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit('Sealed file does not read back as released: ' + name)
    with open(path, 'rb') as stream:   # in pieces, from the middle, as some readers do
        stream.seek(max(0, path.stat().st_size // 2 - 7)); middle = stream.tell(); piece = stream.read(5000)
    if not name.endswith('.py') and hashlib.sha256(path.read_bytes()[middle:middle + 5000]).digest() != hashlib.sha256(piece).digest():
        raise SystemExit('Sealed file does not read back in pieces: ' + name)
    raw = pack._real_open(path, 'rb').read()
    if len(raw) > 64 and hashlib.sha256(raw).hexdigest() == expected:
        raise SystemExit('File was not sealed: ' + name)
print(json.dumps({'sealed_files_read_back': len(originals)}))
'''


def check_sealed_stage(stage: Path, originals: dict[str, str], work: Path, expected: set[str]) -> None:
    """Read every sealed file back through the reader, then run the game's own checks
    and start its host from the sealed files. Uses the packaged Python on Windows."""
    site = stage.joinpath(*PurePosixPath(SITE_PACKAGES).parts)
    packaged = stage / 'runtime' / 'python' / 'python.exe'
    python = str(packaged) if os.name == 'nt' else sys.executable
    environment = {**os.environ, 'PYTHONPATH': str(site), 'PYTHONDONTWRITEBYTECODE': '1'}
    record = work / 'originals.json'
    record.write_text(json.dumps(originals), encoding='utf-8')
    checks = [
        [python, '-B', '-c', CHECK_SEALED, str(stage), str(record)],
        [python, '-B', str(stage / 'FulcrumEngine' / 'runtime' / 'irgs.py'), 'verify'],
        [python, '-B', str(stage / 'WorldWard' / 'app_integrity.py')],
        [python, '-B', str(stage / 'catalog' / 'verify_catalog.py')],
        [python, '-B', '-c', HOST_CHECK, str(stage / 'WorldWard')],
    ]
    for command in checks:
        result = subprocess.run(command, capture_output=True, text=True, env=environment, cwd=str(stage / 'WorldWard'))
        if result.returncode != 0:
            raise SystemExit('The sealed package failed its check (' + ' '.join(command[2:4])[:80] + '):\n'
                             + result.stdout[-2000:] + result.stderr[-3000:])
    # The checks must leave nothing behind: no caches, logs or saves reach the installer.
    for leftover in sorted(stage.rglob('*'), key=lambda path: -len(path.parts)):
        relative = leftover.relative_to(stage).as_posix()
        if leftover.is_file() and relative not in expected:
            leftover.unlink()
        elif leftover.is_dir() and not any(leftover.iterdir()):
            leftover.rmdir()


HOST_CHECK = r'''
import json, pathlib, sys, tempfile, threading, urllib.request
sys.path.insert(0, sys.argv[1])
import server   # also puts the Engine on the import path
from release_integrity import verify_release
from app_integrity import verify_app
from catalog_paths import verify_catalog
verify_release(); verify_app(); verify_catalog()
with tempfile.TemporaryDirectory() as saves:
    host = server.make_server(port=0, folder=pathlib.Path(saves))
    threading.Thread(target=host.serve_forever, daemon=True).start()
    try:
        base = 'http://127.0.0.1:%d' % host.server_port
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        assert json.load(opener.open(base + '/api/catalog', timeout=30))['core']['id'] == 'IRGS-CORE-3.3'
        assert opener.open(base + '/', timeout=30).status == 200
        assert 'campaigns' in json.load(opener.open(base + '/api/campaigns', timeout=30))
    finally:
        host.shutdown(); host.server_close()
print(json.dumps({'sealed_host': 'answered'}))
'''


def removal_list(files: list[str]) -> str:
    """NSIS macros that remove exactly the installed files, then folders left empty."""
    folders = {PurePosixPath(*PurePosixPath(f).parts[:n]).as_posix()
               for f in files for n in range(1, len(PurePosixPath(f).parts))}
    lines = ['; Generated by tools/package_windows_installer.py.', '!macro WORLDWARD_REMOVE_INSTALLED_FILES']
    lines += ['  Delete "$INSTDIR\\' + f.replace('/', '\\') + '"' for f in sorted(files)]
    lines += ['!macroend', '!macro WORLDWARD_REMOVE_INSTALLED_FOLDERS']
    # Deepest first. RMDir without /r removes a folder only when it is empty.
    lines += ['  RMDir "$INSTDIR\\' + d.replace('/', '\\') + '"'
              for d in sorted(folders, key=lambda d: (-d.count('/'), d))]
    lines += ['!macroend', '']
    return '\n'.join(lines)


def run_makensis(makensis: str, script: Path, defines: dict[str, object], output: Path) -> None:
    option = '/' if os.name == 'nt' else '-'
    command = [makensis, option + 'V2', option + 'INPUTCHARSET', 'UTF8']
    command += [f'{option}D{key}={value}' for key, value in {**defines, 'OUTPUT': output}.items()]
    result = subprocess.run(command + [str(script)], capture_output=True, text=True)
    if result.returncode != 0 or not output.is_file():
        raise SystemExit('NSIS could not build ' + output.name + ':\n' + result.stdout[-3000:] + result.stderr[-3000:])


def add_window_launcher(makensis: str, stage: Path, common: dict[str, object]) -> list[str]:
    """Add WorldWard.exe and its script, which open the game in its own window."""
    script = INSTALLER / 'WorldWard-Window.ps1'
    text = script.read_bytes()
    if not text.isascii():
        raise SystemExit('WorldWard-Window.ps1 must stay plain ASCII for Windows PowerShell')
    (stage / script.name).write_bytes(text)
    run_makensis(makensis, INSTALLER / 'Launcher.nsi', common, stage / 'WorldWard.exe')
    return [script.name, 'WorldWard.exe']


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--package', type=Path, help='an existing package_windows.py ZIP; built when omitted')
    parser.add_argument('--python-nupkg', type=Path, help='local copy of the pinned NuGet package')
    parser.add_argument('--makensis', type=Path)
    parser.add_argument('--plain', action='store_true', help='leave the game files readable (no sealing)')
    args = parser.parse_args()
    version = json.loads((ROOT / 'VERSION.json').read_text(encoding='utf-8'))['version']
    output = (args.output or ROOT.parent / f'WorldWard-{version}-Setup.exe').resolve()
    if output.is_relative_to(ROOT):
        raise SystemExit('Write the installer outside the source checkout')
    makensis = find_makensis(args.makensis)
    with tempfile.TemporaryDirectory(prefix='worldward-installer-') as work_name:
        work = Path(work_name)
        package = args.package
        if not package:
            package = work / 'package.zip'
            command = [sys.executable, '-B', str(ROOT / 'tools' / 'package_windows.py'), '--output', str(package)]
            if args.python_nupkg:
                command += ['--python-nupkg', str(args.python_nupkg)]
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        package_sha256 = hashlib.sha256(package.read_bytes()).hexdigest()
        stage = work / 'stage'
        files = stage_package(package, stage)
        if not args.plain:
            added, originals = seal_stage(stage, files, 'edition ' + version)
            files += added
            check_sealed_stage(stage, originals, work, set(files))
        common = {'VERSION': version, 'VERSION4': version4(version), 'ICON': INSTALLER / 'worldward.ico'}
        files += add_window_launcher(makensis, stage, common)
        file_list = work / 'installed_files.nsh'
        file_list.write_text(removal_list(files), encoding='utf-8')
        temporary = output.with_name(output.name + '.tmp')
        # NSIS on Windows finds no files unless the pattern uses the platform's own separator.
        run_makensis(makensis, INSTALLER / 'WorldWard.nsi', {
            **common, 'STAGE_FILES': str(stage) + os.sep + '*', 'FILELIST': file_list,
            'LICENSE_FILE': stage / 'LICENSE'}, temporary)
        temporary.replace(output)
    digest = hashlib.sha256()
    with output.open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    checksum = digest.hexdigest()
    output.with_name(output.name + '.sha256').write_text(checksum + '  ' + output.name + '\n', encoding='utf-8')
    print(json.dumps({'status': 'packaged', 'installer': str(output), 'sha256': checksum, 'bytes': output.stat().st_size,
                      'installed_files': len(files), 'sealed': not args.plain, 'windows_package_sha256': package_sha256, 'edition': version}))


if __name__ == '__main__':
    main()
