import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


class WorkerCLITests(unittest.TestCase):
    def test_dispatch_claims_once_validates_result_and_leaves_review_to_lead(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".game").mkdir()
            plan = {"phase": "slice", "goal": "Test the cart", "exit_criteria": ["review"],
                    "tasks": [{"id": "wheel", "role": "audio", "goal": "Produce a check report",
                               "writes": ["audio"], "acceptance": ["report exists"]}]}
            (root / "plan.json").write_text(json.dumps(plan))
            worker = root / "worker.py"
            worker.write_text("""
import json
from pathlib import Path
import sys
data = json.loads(sys.stdin.buffer.read())
assert data["assignment"]["task"]["id"] == "wheel"
assert "token" not in data
Path("audio").mkdir()
Path("audio/check.txt").write_text("fixture")
report = dict(summary="Checked", changed=["audio/check.txt"], evidence=["audio/check.txt"],
              checks=[dict(criterion="report exists", status="pass", observation="Written for this run")])
Path(data["result_file"]).write_text(json.dumps(report))
""")
            def run(script, *args):
                return subprocess.run([sys.executable, str(SOURCE / script), "--project",
                                       str(root), *args], cwd=root, capture_output=True, text=True)
            self.assertEqual(0, run("task_harness.py", "plan", "plan.json").returncode)
            args = ("--worker", "local", "slice", "wheel", "--", sys.executable, str(worker))
            completed = run("task_worker.py", *args)
            self.assertEqual(0, completed.returncode, completed.stderr)
            self.assertEqual("submitted", json.loads(completed.stdout)["submission"]["state"])
            self.assertNotEqual(0, run("task_worker.py", *args).returncode)
            self.assertEqual(0, run("task_harness.py", "review", "slice", "wheel",
                                    "--decision", "accept", "--note", "Inspected fixture").returncode)

    def test_failed_worker_keeps_claim_and_log_for_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".game").mkdir()
            plan = {"phase": "slice", "goal": "Verify recovery", "exit_criteria": ["review"],
                    "tasks": [{"id": "wheel", "role": "qa", "goal": "check wheel", "acceptance": ["passed"]}]}
            (root / "plan.json").write_text(json.dumps(plan))
            base = [sys.executable, str(SOURCE / "task_harness.py"), "--project", str(root)]
            subprocess.run([*base, "plan", "plan.json"], check=True, capture_output=True)
            failed = subprocess.run([sys.executable, str(SOURCE / "task_worker.py"), "--project", str(root),
                                     "--worker", "qa", "slice", "wheel", "--", sys.executable,
                                     "-c", "import sys; print('diagnostic'); sys.exit(7)"], capture_output=True)
            self.assertNotEqual(0, failed.returncode)
            run_dir, = (root / ".game/worker-runs").iterdir()
            self.assertIn("diagnostic", (run_dir / "worker.log").read_text())
            self.assertEqual(1, json.loads((run_dir / "claim.json").read_text())["attempt"])
            state = json.loads(subprocess.check_output([*base, "status", "slice"]))
            self.assertEqual("running", state["tasks"][0]["state"])
