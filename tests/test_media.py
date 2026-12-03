import base64
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from media_harness import Ledger, digest
import media_providers as providers

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl6fWQAAAAASUVORK5CYII=')
scene = b'{"asset":{"version":"2.0"}}'
scene += b' ' * (-len(scene) % 4)
GLB = b'glTF' + struct.pack('<II', 2, 20 + len(scene)) + struct.pack('<I', len(scene)) + b'JSON' + scene
MP3 = b'ID3' + b'\0' * 50  # Header fixture only: never used as listening evidence.


class FakeHTTP:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if not self.responses:
            raise AssertionError('Unexpected extra network call')
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return (json.dumps(result).encode() if isinstance(result, dict) else result), {}


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / '.game').mkdir()
        (self.root / '.game/art.md').write_text('Approved style and budgets', encoding='utf-8')
        (self.root / 'ref.png').write_bytes(PNG)
        self.ledger = Ledger(self.root)
        self.env = patch.dict(os.environ, {'OPENAI_API_KEY': 'test-secret', 'TRIPO_API_KEY': 'test-secret', 'ELEVENLABS_API_KEY': 'test-secret'})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.ledger.close()
        self.temp.cleanup()

    def recipe(self, **changes):
        value = {'asset_id': 'cart-r1', 'phase': 'slice', 'provider': 'openai', 'model': 'gpt-image-1.5',
                 'operation': 'image.generate', 'prompt': 'A cart', 'references': [], 'params': {},
                 'art_direction': '.game/art.md', 'acceptance': ['Matches direction', 'Fits engine budget'],
                 'license_note': 'Check provider terms before release'}
        value.update(changes)
        (self.root / 'recipe.json').write_text(json.dumps(value), encoding='utf-8')
        return self.ledger.prepare('recipe.json')

    def allow(self, n=3):
        self.ledger.budget('slice', n, 'Test fixture authorization')

    def image_response(self):
        return {'data': [{'b64_json': base64.b64encode(PNG).decode()}], 'usage': {'total_tokens': 12}}

    def test_prepare_offline_idempotent_and_context_changes_make_new_job(self):
        one = self.recipe()
        self.assertEqual(one['id'], self.recipe()['id'])
        (self.root / '.game/art.md').write_text('Revised direction')
        self.assertNotEqual(one['id'], self.recipe()['id'])

    def test_input_change_blocks_before_charge(self):
        job = self.recipe(operation='image.edit', references=['ref.png'])
        self.allow()
        (self.root / 'ref.png').write_bytes(PNG + b'changed')
        http = FakeHTTP()
        with self.assertRaisesRegex(ValueError, 'Input changed'):
            self.ledger.submit(job['id'], http)
        self.assertEqual(http.calls, [])
        self.assertEqual(self.ledger.get(job['id'])['status'], 'prepared')

    def test_multiview_allowed_for_external_only(self):
        (self.root / 'back.png').write_bytes(PNG)
        job = self.recipe(provider='external', external_tool='native-tripo', model='actual-model',
                          operation='model3d.image', references=['ref.png', 'back.png'])
        self.assertEqual(len(job['recipe']['references']), 2)
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            self.recipe(provider='tripo', model='actual-model', operation='model3d.image', references=['ref.png', 'back.png'])

    def test_invalid_recipes_fail_before_any_job(self):
        bad = [{'acceptance': []}, {'references': ['../outside.png']}, {'operation': 'unknown'},
               {'params': {'script': 'bad'}}, {'params': {'face_limit': -1}},
               {'operation': 'image.edit'}, {'params': {'quality': 6}},
               {'provider': 'external', 'external_tool': ''}]
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.recipe(**changes)
        self.assertEqual(self.ledger.summary(), [])

    def test_no_budget_and_missing_key_do_not_call_network(self):
        job = self.recipe()
        http = FakeHTTP()
        with self.assertRaisesRegex(ValueError, 'authorized submissions'):
            self.ledger.submit(job['id'], http)
        self.allow()
        with patch.dict(os.environ, {'OPENAI_API_KEY': ''}), self.assertRaisesRegex(ValueError, 'OPENAI_API_KEY'):
            self.ledger.submit(job['id'], http)
        self.assertEqual(http.calls, [])
        self.assertEqual(self.ledger.db.execute('SELECT reserved FROM jobs').fetchone()[0], 0)

    def test_sync_success_duplicate_submit_and_source_preserved(self):
        job = self.recipe()
        self.allow()
        http = FakeHTTP(self.image_response())
        completed = self.ledger.submit(job['id'], http)
        self.assertEqual(completed['status'], 'generated')
        self.assertEqual(completed['quality'], 'pending')
        self.assertEqual((self.root / completed['output']).read_bytes(), PNG)
        self.assertEqual(self.ledger.submit(job['id'], http)['id'], job['id'])
        self.assertEqual(len(http.calls), 1)
        self.assertNotIn('test-secret', self.ledger.db.execute('SELECT data FROM jobs').fetchone()[0])

    def test_ambiguous_submit_never_retries_and_keeps_reservation(self):
        self.allow(1)
        job = self.recipe()
        http = FakeHTTP(providers.ProviderError('Network failure'))
        with self.assertRaises(providers.ProviderError):
            self.ledger.submit(job['id'], http)
        self.assertEqual(self.ledger.submit(job['id'], http)['status'], 'uncertain')
        self.assertEqual(len(http.calls), 1)
        next_job = self.recipe(asset_id='cart-r2')
        with self.assertRaisesRegex(ValueError, 'authorized submissions'):
            self.ledger.submit(next_job['id'], FakeHTTP())
        self.assertEqual(self.ledger.ingest(job['id'], 'ref.png')['status'], 'generated')

    def test_tripo_resume_after_new_process_never_resubmits(self):
        job = self.recipe(provider='tripo', model='v3.1-20260211', operation='model3d.image', references=['ref.png'], params={'face_limit': 20000, 'pbr': True})
        self.allow()
        http = FakeHTTP({'code': 0, 'data': {'file_token': 'upload-1'}}, {'code': 0, 'data': {'task_id': 'task-1'}})
        submitted = self.ledger.submit(job['id'], http)
        self.assertEqual(submitted['remote_id'], 'task-1')
        self.assertEqual(submitted['upload_token'], 'upload-1')
        self.assertIn(b'filename="reference-0.png"', http.calls[0][1]['raw'])
        self.ledger.close()
        self.ledger = Ledger(self.root)
        http = FakeHTTP({'code': 0, 'data': {'status': 'running'}},
                        {'code': 0, 'data': {'status': 'success', 'output': {'model_url': 'https://cdn.example/model.glb'}, 'credits_consumed': 30}}, GLB)
        self.assertEqual(self.ledger.resume(job['id'], http)['status'], 'running')
        final = self.ledger.resume(job['id'], http)
        self.assertEqual(final['status'], 'generated')
        self.assertEqual(final['quality'], 'pending')
        self.assertEqual(final['usage']['credits_consumed'], 30)
        self.assertNotIn('headers', http.calls[-1][1])
        self.assertTrue(all(call[1].get('method', 'GET') == 'GET' for call in http.calls))

    def test_lost_tripo_id_can_be_attached_but_not_overwritten(self):
        job = self.recipe(provider='tripo', model='test-model', operation='model3d.text')
        self.allow()
        with self.assertRaises(providers.ProviderError):
            self.ledger.submit(job['id'], FakeHTTP(providers.ProviderError('lost response')))
        self.ledger.attach(job['id'], 'recovered-task')
        with self.assertRaises(ValueError):
            self.ledger.attach(job['id'], 'different-task')
        done = self.ledger.resume(job['id'], FakeHTTP({'code': 0, 'data': {'status': 'failed'}}))
        self.assertEqual(done['status'], 'failed')

    def test_failed_poll_preserves_id_and_does_not_spend_again(self):
        job = self.recipe(provider='tripo', model='test-model', operation='model3d.text')
        self.allow()
        self.ledger.submit(job['id'], FakeHTTP({'code': 0, 'data': {'task_id': 'task-2'}}))
        with self.assertRaises(providers.ProviderError):
            self.ledger.resume(job['id'], FakeHTTP(providers.ProviderError('HTTP 429')))
        self.assertEqual(self.ledger.get(job['id'])['remote_id'], 'task-2')
        self.ledger.resume(job['id'], FakeHTTP({'code': 0, 'data': {'status': 'running'}}))

    def test_external_tool_ingest_wrong_type_rejected_then_review(self):
        self.allow()
        job = self.recipe(provider='external', model='actual-model', external_tool='actual MCP tool')
        self.assertEqual(self.ledger.submit(job['id'], FakeHTTP())['status'], 'awaiting_external')
        (self.root / 'wrong.glb').write_bytes(GLB)
        with self.assertRaisesRegex(ValueError, 'media type'):
            self.ledger.ingest(job['id'], 'wrong.glb')
        completed = self.ledger.ingest(job['id'], 'ref.png')
        evidence = {'job_id': job['id'], 'output_sha256': completed['output_sha256'], 'inspector': 'test fixture',
                    'engine_build': 'test engine fixture', 'captures': ['ref.png'],
                    'checks': {'Matches direction': {'status': 'pass', 'observation': 'fixture'},
                               'Fits engine budget': {'status': 'pending', 'observation': 'Not measured'}}}
        (self.root / 'review.json').write_text(json.dumps(evidence))
        self.assertEqual(self.ledger.review(job['id'], 'review.json')['quality'], 'pending')
        evidence['checks']['Fits engine budget'] = {'status': 'fail', 'observation': 'Over fixture budget'}
        (self.root / 'review.json').write_text(json.dumps(evidence))
        self.assertEqual(self.ledger.review(job['id'], 'review.json')['quality'], 'fail')
        evidence['checks']['Fits engine budget'] = {'status': 'pass', 'observation': 'Measured fixture evidence'}
        (self.root / 'review.json').write_text(json.dumps(evidence))
        self.assertEqual(self.ledger.review(job['id'], 'review.json')['quality'], 'pass')
        evidence['output_sha256'] = 'wrong'
        (self.root / 'review.json').write_text(json.dumps(evidence))
        with self.assertRaisesRegex(ValueError, 'exact source hash'):
            self.ledger.review(job['id'], 'review.json')

    def test_corrupt_provider_artifact_never_marked_generated(self):
        self.allow()
        job = self.recipe()
        response = {'data': [{'b64_json': base64.b64encode(b'<html>error</html>').decode()}]}
        with self.assertRaisesRegex(ValueError, 'signature'):
            self.ledger.submit(job['id'], FakeHTTP(response))
        self.assertEqual(self.ledger.get(job['id'])['status'], 'uncertain')

    def test_audio_routes_and_image_edit_payload(self):
        self.allow(5)
        variants = [
            ('audio.sfx', {'duration_seconds': 5, 'loop': True}, '/v1/sound-generation', 'duration_seconds', 5),
            ('audio.music', {'duration_seconds': 30, 'instrumental': True}, '/v1/music', 'music_length_ms', 30000),
            ('audio.speech', {'voice_id': 'voice-1', 'language_code': 'vi'}, '/v1/text-to-speech/voice-1', 'language_code', 'vi')]
        for op, params, endpoint, key, value in variants:
            job = self.recipe(asset_id=op, provider='elevenlabs', model='test-model', operation=op, params=params)
            http = FakeHTTP(MP3)
            self.assertEqual(self.ledger.submit(job['id'], http)['status'], 'generated')
            self.assertIn(endpoint, http.calls[0][0])
            self.assertEqual(http.calls[0][1]['payload'][key], value)
        job = self.recipe(asset_id='edit', operation='image.edit', references=['ref.png'])
        http = FakeHTTP(self.image_response())
        self.ledger.submit(job['id'], http)
        self.assertIn('/images/edits', http.calls[0][0])
        self.assertIn(b'name="image[]"', http.calls[0][1]['raw'])

    def test_parallel_jobs_cannot_overspend_count(self):
        self.allow(1)
        jobs = [self.recipe(asset_id='item-' + str(i), provider='external', external_tool='native', model='test')['id'] for i in range(2)]
        def start(job_id):
            ledger = Ledger(self.root)
            try:
                return ledger.submit(job_id)['status']
            except ValueError:
                return 'blocked'
            finally:
                ledger.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(start, jobs))
        self.assertCountEqual(results, ['awaiting_external', 'blocked'])

    def test_duplicate_lock_and_invalid_remote_id(self):
        job = self.recipe()
        with self.ledger.lock(job['id']):
            with self.assertRaisesRegex(ValueError, 'locked'):
                self.ledger.submit(job['id'], FakeHTTP())
        self.assertEqual(self.ledger.get(job['id'])['status'], 'prepared')

    def test_cli_list_and_doctor(self):
        script = str(Path(__file__).resolve().parents[1] / 'media_harness.py')
        for command in ('list', 'doctor'):
            result = subprocess.run([sys.executable, script, '--project', str(self.root), command], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            json.loads(result.stdout)
            self.assertNotIn('test-secret', result.stdout)


if __name__ == '__main__':
    unittest.main()
