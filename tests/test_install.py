import importlib.util
from pathlib import Path
import tempfile
import unittest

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
