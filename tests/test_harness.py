import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[1] / "game_harness.py")

class HandoffTests(unittest.TestCase):
    def test_handoff_and_reinitialization(self):
        with tempfile.TemporaryDirectory() as folder:
            def run(*args):
                return subprocess.run([sys.executable, SCRIPT, "--project", folder, *args], capture_output=True, text=True)
            self.assertEqual(run("init", "--idea", "Vietnam game").returncode, 0)
            self.assertEqual(run("decision", "Third person").returncode, 0)
            self.assertEqual(run("checkpoint", "--task", "NPC", "Dialogue pending").returncode, 0)
            result = run("context", "--task", "NPC")
            self.assertIn("Third person", result.stdout)
            self.assertIn("Dialogue pending", result.stdout)
            self.assertNotIn("Dialogue pending", run("context", "--task", "OTHER").stdout)
            self.assertEqual(run("init", "--idea", "Overwrite").returncode, 2)
            self.assertIn("Vietnam game", run("context", "--task", "NPC").stdout)
            result = run("run", "--task", "NPC", "--", sys.executable, "-c",
                         "import sys; assert 'Third person' in sys.stdin.read(); sys.exit(7)")
            self.assertEqual(result.returncode, 7)

if __name__ == "__main__":
    unittest.main()
