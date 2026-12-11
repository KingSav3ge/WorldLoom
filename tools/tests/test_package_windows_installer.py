import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import package_windows_installer as installer  # noqa: E402

NEEDED = ['Start-WorldWard.cmd', 'runtime/python/python.exe', 'WorldWard/server.py',
          'FulcrumEngine/Start-WorldWard-Host.ps1']


def package(folder, names):
    path = Path(folder) / 'package.zip'
    with zipfile.ZipFile(path, 'w') as archive:
        for name in names:
            archive.writestr(name, b'x')
    return path


class PackageWindowsInstallerTests(unittest.TestCase):
    def test_version_always_has_four_numbers(self):
        self.assertEqual(installer.version4('3.5.9.7'), '3.5.9.7')
        self.assertEqual(installer.version4('3.6.0'), '3.6.0.0')

    def test_stages_exactly_the_package_files(self):
        with tempfile.TemporaryDirectory() as folder:
            names = NEEDED + ['WorldWard/static/app.js']
            stage = Path(folder) / 'stage'
            files = installer.stage_package(package(folder, ['WorldWard/' + n for n in names]), stage)
            self.assertEqual(sorted(files), sorted(names))
            self.assertEqual(sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()),
                             sorted(names))

    def test_refuses_unsafe_incomplete_or_reserved_packages(self):
        full = ['WorldWard/' + n for n in NEEDED]
        for names in (full + ['elsewhere/file.txt'], full + ['WorldWard/../escape.txt'],
                      full + ['WorldWard/Uninstall.exe'], full + ['WorldWard/WorldWard.exe'], full + ['WorldWard/a$b.txt'],
                      full + ['WorldWard/' + 'd/' * 100 + 'f.txt'], full[1:]):
            with tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(SystemExit):
                    installer.stage_package(package(folder, names), Path(folder) / 'stage')

    def test_uninstall_removes_only_listed_files_and_never_whole_folders(self):
        text = installer.removal_list(['WorldWard/server.py', 'WorldWard/static/app.js', 'LICENSE'])
        self.assertIn('Delete "$INSTDIR\\WorldWard\\static\\app.js"', text)
        self.assertIn('Delete "$INSTDIR\\LICENSE"', text)
        self.assertNotIn('/r', text)
        self.assertNotIn('saves', text)
        # A folder is removed after the folders inside it, and only when empty.
        self.assertLess(text.index('RMDir "$INSTDIR\\WorldWard\\static"'), text.index('RMDir "$INSTDIR\\WorldWard"'))

    def test_installer_script_keeps_saves_by_default_and_needs_no_administrator(self):
        script = (installer.INSTALLER / 'WorldWard.nsi').read_text(encoding='utf-8')
        self.assertIn('RequestExecutionLevel user', script)
        self.assertIn('/SD IDNO IDNO KeepData', script)
        self.assertTrue((installer.INSTALLER / 'worldward.ico').read_bytes().startswith(b'\x00\x00\x01\x00'))

    def test_own_window_launcher_starts_the_usual_host_and_stops_only_what_it_started(self):
        script = (installer.INSTALLER / 'WorldWard-Window.ps1').read_text(encoding='ascii')
        self.assertIn("WorldWard\\Start-WorldWard.ps1", script)
        self.assertIn('-NoBrowser', script)
        self.assertIn('/PID $Process.Id /T /F', script)
        self.assertNotIn('Stop-Process', script)
        # The game window must never sign in to the player's Microsoft account or sync.
        self.assertIn('--disable-sync --disable-features=msImplicitSignin', script)
        nsi = (installer.INSTALLER / 'WorldWard.nsi').read_text(encoding='utf-8')
        self.assertIn('"$INSTDIR\\WorldWard.exe"', nsi)
        self.assertIn('WorldLoom (in browser).lnk', nsi)
        # Shown as WorldLoom; the folder, program file and Windows entry keep their names
        # so an earlier install and its saves carry over.
        self.assertIn('!define APP_NAME "WorldLoom"', nsi)
        self.assertIn('InstallDir "$LOCALAPPDATA\\Programs\\WorldWard"', nsi)
        self.assertIn('Uninstall\\WorldWard"', nsi)


if __name__ == '__main__':
    unittest.main()
