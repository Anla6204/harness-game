import importlib.util
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

spec = importlib.util.spec_from_file_location('installer', Path(__file__).resolve().parents[1] / 'install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)

class InstallTests(unittest.TestCase):
    def test_clients_preserve_instructions_and_repeat(self):
        for client, (directory, instructions) in installer.CLIENTS.items():
            with self.subTest(client=client), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                (root / instructions).write_text('Existing rules', encoding='utf-8')
                installer.install(root, client)
                first = (root / instructions).read_bytes()
                installer.install(root, client)
                self.assertEqual(first, (root / instructions).read_bytes())
                self.assertTrue(first.startswith(b'Existing rules'))
                self.assertTrue((root / directory / 'harness-game/SKILL.md').exists())
                self.assertTrue((root / '.harness-game/game_harness.py').exists())
                self.assertTrue((root / '.harness-game/media_harness.py').exists())
                self.assertTrue((root / '.harness-game/media_providers.py').exists())
                self.assertTrue((root / '.harness-game/examples/media/model3d.json').exists())
                self.assertTrue((root / directory / 'harness-game/references/media-providers.md').exists())

    def test_update_backs_up_media_runtime_and_preserves_project_jobs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            installer.install(root, 'codex')
            target = root / '.harness-game/media_harness.py'
            target.write_text('old media runtime')
            state = root / '.game/media/jobs.sqlite3'
            state.parent.mkdir(parents=True)
            state.write_bytes(b'user state must survive upgrade')
            installer.install(root, 'codex', update=True)
            backups = list((root / '.harness-game/backups').rglob('media_harness.py'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(), 'old media runtime')
            self.assertEqual(state.read_bytes(), b'user state must survive upgrade')
            result = subprocess.run([sys.executable, str(target), 'doctor'], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('tripo', result.stdout)

    def test_conflict_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / '.agents/skills/harness-game/SKILL.md'
            path.parent.mkdir(parents=True)
            path.write_text('custom')
            with self.assertRaises(ValueError):
                installer.install(root, 'codex')
            self.assertEqual(path.read_text(), 'custom')
            self.assertFalse((root / 'AGENTS.md').exists())

