"""Exercise the project CLI from separate processes, as independent workers use it."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
PHASE = 'market-day'
CHECK = 'Approved proportions are preserved'


def task(name, *, reads=(), writes=(), resources=(), depends_on=()):
    return {'id': name, 'role': 'assets', 'goal': f'Prepare {name}',
            'reads': list(reads), 'writes': list(writes), 'resources': list(resources),
            'depends_on': list(depends_on), 'tools': [], 'acceptance': [CHECK]}


class TaskWorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        subprocess.run([sys.executable, str(REPO / 'game_harness.py'), '--project', str(self.project),
                        'init', '--idea', 'Street vendor game'], capture_output=True, check=True)
        self.cli = [sys.executable, str(REPO / 'task_harness.py'), '--project', str(self.project)]

    def run_cli(self, *args):
        return subprocess.run(self.cli + list(args), cwd=self.project, capture_output=True, text=True, timeout=20)

    def success(self, *args):
        proc = self.run_cli(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        return json.loads(proc.stdout)

    def rejects(self, *args):
        proc = self.run_cli(*args)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn('Traceback', proc.stderr, proc.stderr)

    def write_json(self, path, payload):
        target = self.project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload), encoding='utf-8')
        return path

    def plan_file(self, tasks, limit=2):
        return self.write_json('.game/plan.json', {'phase': PHASE, 'goal': 'Playable cart',
                               'exit_criteria': ['Review the integrated build'], 'max_parallel': limit,
                               'tasks': tasks})

    def claim(self, name, worker='worker-one'):
        return self.success('claim', PHASE, name, '--worker', worker)

    def result_file(self, status='pass', changed=('Art/cart.md',), evidence=('Art/render.txt',)):
        return self.write_json('.game/submission.json', {'summary': 'Cart model ready for integration',
                               'changed': list(changed), 'evidence': list(evidence), 'media_jobs': [],
                               'checks': [{'criterion': CHECK, 'status': status, 'observation': 'Compared dimensions'}],
                               'next_action': 'Inspect in scene'})

    def artifacts(self):
        (self.project / 'Art').mkdir(exist_ok=True)
        (self.project / 'Art/cart.md').write_text('1:1 proportions', encoding='utf-8')
        (self.project / 'Art/render.txt').write_text('Bounds inspection result', encoding='utf-8')

    def test_results_require_lead_acceptance_before_unlocking_dependents(self):
        self.success('plan', self.plan_file([task('cart', writes=['Art']),
                     task('integrate', depends_on=['cart'], writes=['Scene'])]))
        self.rejects('claim', PHASE, 'integrate', '--worker', 'lead')
        token = self.claim('cart')['token']
        self.artifacts()
        self.rejects('submit', PHASE, 'cart', '--token', 'wrong-token', '--result', self.result_file())
        self.rejects('submit', PHASE, 'cart', '--token', token, '--result',
                     self.result_file(evidence=['Art/missing.txt']))
        self.rejects('submit', PHASE, 'cart', '--token', token, '--result',
                     self.result_file(changed=['Scene/cart.unity']))
        self.success('submit', PHASE, 'cart', '--token', token, '--result', self.result_file(status='pending'))
        self.rejects('claim', PHASE, 'integrate', '--worker', 'lead')
        self.rejects('review', PHASE, 'cart', '--decision', 'accept', '--note', 'Tries to accept pending evidence')
        self.success('review', PHASE, 'cart', '--decision', 'rework', '--note', 'Inspect corrected scale')
        new_token = self.claim('cart', 'worker-two')['token']
        self.assertNotEqual(token, new_token)
        self.rejects('submit', PHASE, 'cart', '--token', token, '--result', self.result_file())
        self.success('submit', PHASE, 'cart', '--token', new_token, '--result', self.result_file())
        self.success('review', PHASE, 'cart', '--decision', 'accept', '--note', 'Inspected bounds and source')
        self.assertFalse(self.success('status', PHASE)['ready_for_phase_review'])
        self.claim('integrate', 'lead')

    def test_pause_handoff_and_recovery_invalidate_old_worker(self):
        self.success('plan', self.plan_file([task('cart', writes=['Art']), task('sound', writes=['Audio'])]))
        old = self.claim('cart', 'codex')
        self.success('pause', PHASE, '--note', 'Remaining quota 4% according to host')
        self.rejects('claim', PHASE, 'sound', '--worker', 'another')
        handoff = json.dumps(self.success('handoff', PHASE))
        self.assertIn('cart', handoff)
        self.assertNotIn(old['token'], handoff)
        self.rejects('release', PHASE, 'cart', '--attempt', '1', '--note', 'worker might still be active')
        self.success('resume', PHASE)
        self.success('release', PHASE, 'cart', '--attempt', '1', '--stopped', '--note', 'Original worker exited')
        new = self.claim('cart', 'gemini')
        self.rejects('release', PHASE, 'cart', '--attempt', '1', '--stopped', '--note', 'Stale recovery command')
        self.artifacts()
        self.rejects('submit', PHASE, 'cart', '--token', old['token'], '--result', self.result_file())
        self.success('submit', PHASE, 'cart', '--token', new['token'], '--result', self.result_file())

    def test_parallel_processes_cannot_claim_same_work_or_exceed_phase_capacity(self):
        self.success('plan', self.plan_file([task('cart', writes=['Art']), task('sound', writes=['Audio'])], limit=1))
        with subprocess.Popen(self.cli + ['claim', PHASE, 'cart', '--worker', 'a'], cwd=self.project,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as a, \
             subprocess.Popen(self.cli + ['claim', PHASE, 'cart', '--worker', 'b'], cwd=self.project,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as b:
            traces = [p.communicate(timeout=20) for p in (a, b)]
            self.assertEqual(sum(p.returncode == 0 for p in (a, b)), 1, traces)
        self.rejects('claim', PHASE, 'sound', '--worker', 'c')
        self.success('release', PHASE, 'cart', '--attempt', '1', '--stopped', '--note', 'Both processes have exited')
        with subprocess.Popen(self.cli + ['claim', PHASE, 'cart', '--worker', 'a'], cwd=self.project,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as a, \
             subprocess.Popen(self.cli + ['claim', PHASE, 'sound', '--worker', 'b'], cwd=self.project,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as b:
            traces = [p.communicate(timeout=20) for p in (a, b)]
            self.assertEqual(sum(p.returncode == 0 for p in (a, b)), 1, traces)

    def test_review_retains_directory_and_exclusive_resource_until_accepted(self):
        tasks = [task('cart', writes=['Art'], resources=['unity-editor']),
                 task('thumbnail', reads=['Art/cart.md'], writes=['Thumbnails']),
                 task('import', writes=['Other'], resources=['unity-editor']),
                 task('sound', writes=['Audio'])]
        self.success('plan', self.plan_file(tasks, limit=4))
        claim = self.claim('cart')
        self.artifacts()
        self.success('submit', PHASE, 'cart', '--token', claim['token'], '--result', self.result_file())
        self.rejects('claim', PHASE, 'thumbnail', '--worker', 'artist')
        self.rejects('claim', PHASE, 'import', '--worker', 'engine')
        self.claim('sound', 'audio')
        self.success('review', PHASE, 'cart', '--decision', 'accept', '--note', 'Viewed integration sample')
        self.claim('thumbnail', 'artist')
        self.claim('import', 'engine')

    def test_modified_evidence_cannot_unlock_dependent_work(self):
        self.success('plan', self.plan_file([task('cart', writes=['Art']), task('integrate', depends_on=['cart'])]))
        token = self.claim('cart')['token']
        self.artifacts()
        self.success('submit', PHASE, 'cart', '--token', token, '--result', self.result_file())
        (self.project / 'Art/render.txt').write_text('Different asset revision', encoding='utf-8')
        self.rejects('review', PHASE, 'cart', '--decision', 'accept', '--note', 'Earlier report passed')
        self.rejects('claim', PHASE, 'integrate', '--worker', 'lead')

    def test_asset_and_unity_meta_share_scope_across_phase_plans(self):
        self.success('plan', self.plan_file([task('mesh', writes=['Assets/Cart.fbx'])]))
        self.claim('mesh')
        second = {'phase': 'new-map', 'goal': 'Integrate map', 'exit_criteria': ['Imported scene'],
                  'tasks': [task('metadata', writes=['assets/cart.fbx.meta']),
                            task('other', writes=['Assets/Cartography'])]}
        self.success('plan', self.write_json('second.json', second))
        self.rejects('claim', 'new-map', 'metadata', '--worker', 'engine')
        self.success('claim', 'new-map', 'other', '--worker', 'artist')

    def test_invalid_plans_leave_phase_available_and_reapplying_preserves_active_claim(self):
        for tasks in ([task('A', depends_on=['B']), task('B', depends_on=['A'])],
                      [task('A', depends_on=['missing'])], [task('A'), task('A')],
                      [task('A', writes=['../outside'])]):
            with self.subTest(tasks=tasks):
                self.rejects('plan', self.plan_file(tasks))
        good = self.plan_file([task('cart', writes=['Art'])])
        self.success('plan', good)
        claim = self.claim('cart')
        self.success('plan', good)
        self.rejects('claim', PHASE, 'cart', '--worker', 'steal')
        self.artifacts()
        self.success('submit', PHASE, 'cart', '--token', claim['token'], '--result', self.result_file())
        self.success('review', PHASE, 'cart', '--decision', 'accept', '--note', 'Checked')
        self.assertTrue(self.success('status', PHASE)['ready_for_phase_review'])
