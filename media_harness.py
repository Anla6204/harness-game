"""Portable media job ledger and CLI for game agents. Python 3.10+."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import uuid

import media_providers as providers


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def project_file(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError('Expected an existing file inside the game project: ' + str(name))
    return path


def snapshot(root, name, maximum=20 * 1024 * 1024):
    path = project_file(root, name)
    if path.stat().st_size > maximum:
        raise ValueError('Input exceeds size limit: ' + name)
    return {'path': path.relative_to(root).as_posix(), 'sha256': digest(path.read_bytes())}


def normalize(root, source):
    value = json.loads(project_file(root, source).read_text(encoding='utf-8-sig'))
    allowed = {'asset_id', 'phase', 'provider', 'model', 'operation', 'prompt', 'references',
               'params', 'art_direction', 'acceptance', 'license_note', 'external_tool'}
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError('Recipe must be an object with documented fields only.')
    for key in ('asset_id', 'phase', 'provider', 'model', 'operation', 'prompt', 'license_note'):
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise ValueError('Missing recipe field: ' + key)
    for key in ('asset_id', 'phase'):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', value[key]):
            raise ValueError(key + ' must be a short stable identifier.')
    value.setdefault('params', {})
    value.setdefault('references', [])
    if not isinstance(value['params'], dict) or not isinstance(value['references'], list):
        raise ValueError('params must be an object and references a list.')
    if not all(isinstance(item, str) for item in value['references']):
        raise ValueError('references must contain project-relative file paths.')
    acceptance = value.get('acceptance')
    if not isinstance(acceptance, list) or not acceptance or not all(isinstance(x, str) and x.strip() for x in acceptance):
        raise ValueError('Record nonempty observable acceptance criteria.')
    if len(set(acceptance)) != len(acceptance):
        raise ValueError('Acceptance criteria must be unique.')
    if not isinstance(value.get('art_direction'), str):
        raise ValueError('Record the project art/audio direction file first.')
    value['art_direction'] = snapshot(root, value['art_direction'])
    value['references'] = [snapshot(root, item) for item in value['references']]
    for item in value['references']:
        path = root / item['path']
        providers.validate_artifact(path.read_bytes(), path.suffix.lower())
        if path.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
            raise ValueError('Reference must be PNG, JPEG or WebP.')
    if value['provider'] == 'external' and (not isinstance(value.get('external_tool'), str) or not value['external_tool'].strip()):
        raise ValueError('Name the actual MCP/CLI/plugin tool in external_tool.')
    providers.validate_options(value)
    canonical(value)  # Reject NaN/Infinity before saving or sending.
    return value


class Ledger:
    def __init__(self, root):
        self.root = Path(root).resolve()
        if not (self.root / '.game').is_dir():
            raise ValueError('Initialize the game project with game_harness.py init first.')
        self.folder = self.root / '.game/media'
        self.folder.mkdir(exist_ok=True)
        self.db = sqlite3.connect(self.folder / 'jobs.sqlite3', timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS budgets (phase TEXT PRIMARY KEY, max_jobs INTEGER NOT NULL, note TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, phase TEXT NOT NULL,
                reserved INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL);
        ''')

    def close(self):
        self.db.close()

    def get(self, job_id):
        row = self.db.execute('SELECT data FROM jobs WHERE id=?', (job_id,)).fetchone()
        if row is None:
            raise ValueError('Unknown media job.')
        return json.loads(row['data'])

    def save(self, job):
        job['updated_at'] = now()
        self.db.execute('UPDATE jobs SET data=? WHERE id=?', (canonical(job), job['id']))

    def update(self, job_id, **fields):
        with self.db:
            job = self.get(job_id)
            job.update(fields)
            self.save(job)
        return job

    @contextmanager
    def lock(self, job_id):
        # Cross-process lock held for a single operation, including HTTP and file writes.
        # Never automatically remove a stale lock: another agent may still be working.
        if not re.fullmatch('[a-f0-9]{32}', job_id):
            raise ValueError('Invalid job ID.')
        path = self.folder / (job_id + '.lock')
        try:
            with path.open('x', encoding='utf-8') as handle:
                handle.write(now())
        except FileExistsError:
            raise ValueError('Job is locked. Verify no process is using it before removing its .lock file.') from None
        try:
            yield
        finally:
            path.unlink(missing_ok=True)

    def budget(self, phase, maximum, note):
        if maximum < 0 or not note.strip():
            raise ValueError('Budget requires a nonnegative job count and the existing user authorization.')
        with self.db:
            self.db.execute('INSERT INTO budgets VALUES (?, ?, ?) ON CONFLICT(phase) DO UPDATE SET max_jobs=excluded.max_jobs,note=excluded.note', (phase, maximum, note))
        return {'phase': phase, 'max_paid_jobs': maximum, 'authorization': note,
                'meaning': 'total submission count for this phase, not a monetary or account quota limit'}

    def prepare(self, recipe_path):
        recipe = normalize(self.root, recipe_path)
        fingerprint = digest(canonical(recipe).encode())
        existing = self.db.execute('SELECT id FROM jobs WHERE fingerprint=?', (fingerprint,)).fetchone()
        if existing:
            return self.get(existing['id'])
        job = {'id': uuid.uuid4().hex, 'recipe': recipe, 'status': 'prepared',
               'quality': 'pending', 'created_at': now(), 'updated_at': now()}
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO jobs(id,fingerprint,phase,data) VALUES (?,?,?,?)', (job['id'], fingerprint, recipe['phase'], canonical(job)))
        row = self.db.execute('SELECT id FROM jobs WHERE fingerprint=?', (fingerprint,)).fetchone()
        return self.get(row['id'])

    def reserve(self, job_id):
        # Serialize budget admission across different jobs and different agent processes.
        self.db.execute('BEGIN IMMEDIATE')
        try:
            job = self.get(job_id)
            if job['status'] != 'prepared':
                raise ValueError('Job already started; resume or reconcile it instead of submitting again.')
            phase = job['recipe']['phase']
            limit = self.db.execute('SELECT max_jobs FROM budgets WHERE phase=?', (phase,)).fetchone()
            used = self.db.execute('SELECT COALESCE(SUM(reserved),0) FROM jobs WHERE phase=?', (phase,)).fetchone()[0]
            if limit is None or used >= limit[0]:
                raise ValueError('No remaining authorized submissions in this phase. Record an agreed batch budget first.')
            job.update(status='submitting', submitted_at=now())
            self.save(job)
            self.db.execute('UPDATE jobs SET reserved=1 WHERE id=?', (job_id,))
            self.db.commit()
            return job
        except BaseException:
            self.db.rollback()
            raise

    def check_inputs(self, recipe):
        for item in [recipe['art_direction'], *recipe['references']]:
            if snapshot(self.root, item['path']) != item:
                raise ValueError('Input changed after preparation; prepare a new recipe before submitting.')

    def finish(self, job_id, result):
        data, suffix = result['bytes'], result['extension']
        providers.validate_artifact(data, suffix)
        op = self.get(job_id)['recipe']['operation'].split('.')[0]
        formats = {'image': ('.png', '.jpg', '.jpeg', '.webp'), 'model3d': ('.glb',), 'audio': ('.mp3', '.wav', '.ogg')}
        if suffix not in formats[op]:
            raise ValueError('Output media type does not match the job.')
        folder = self.folder / 'assets' / job_id
        folder.mkdir(parents=True, exist_ok=True)
        output = folder / ('source' + suffix)
        temporary = folder / ('source' + suffix + '.part')
        temporary.write_bytes(data)
        temporary.replace(output)
        fields = {key: result[key] for key in ('remote_id', 'usage') if result.get(key) is not None}
        return self.update(job_id, status='generated', quality='pending', output=output.relative_to(self.root).as_posix(),
                           output_sha256=digest(data), format_check='passed; full decode/import still required', **fields)

    def submit(self, job_id, transport=providers.request):
        with self.lock(job_id):
            job = self.get(job_id)
            if job['status'] != 'prepared':
                return job  # Never turn a repeated submit into another paid request.
            recipe = job['recipe']
            self.check_inputs(recipe)
            if recipe['provider'] != 'external':
                providers.credentials(recipe['provider'])  # Check before consuming a reservation.
            job = self.reserve(job_id)
            if recipe['provider'] == 'external':
                return self.update(job_id, status='awaiting_external',
                                   next_action='Use the named client tool once, attach its task ID immediately, then ingest local output.')
            try:
                result = providers.submit(recipe, self.root, transport,
                                          checkpoint=lambda **fields: self.update(job_id, **fields))
                if 'bytes' in result:
                    return self.finish(job_id, result)
                return self.update(job_id, status='submitted', **result)
            except Exception:
                # All errors after admission are conservative: even 5xx/timeouts may be charged.
                self.update(job_id, status='uncertain', next_action='Inspect provider dashboard. Resume stored task ID or ingest recovered output. Never auto-resubmit.')
                raise

    def resume(self, job_id, transport=providers.request):
        with self.lock(job_id):
            job = self.get(job_id)
            if job['status'] in ('generated', 'failed'):
                return job
            if job['recipe']['provider'] != 'tripo' or not job.get('remote_id'):
                raise ValueError('No pollable task ID. Reconcile with dashboard/tool; do not start another paid job.')
            result = providers.poll('tripo', job['remote_id'], transport)
            if 'bytes' in result:
                return self.finish(job_id, result)
            return self.update(job_id, **result)

    def attach(self, job_id, remote_id):
        with self.lock(job_id):
            job = self.get(job_id)
            if job['status'] in ('prepared', 'generated', 'failed') or job.get('remote_id'):
                raise ValueError('Attach is only for a started job with a missing task ID.')
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}', remote_id):
                raise ValueError('Use an actual provider task ID, not a URL or credential.')
            return self.update(job_id, remote_id=remote_id)

    def ingest(self, job_id, source):
        with self.lock(job_id):
            job = self.get(job_id)
            if job['status'] not in ('awaiting_external', 'uncertain', 'submitting', 'submitted', 'queued', 'running'):
                raise ValueError('Ingest only into a started, unfinished job. Preserve existing generated assets.')
            path = project_file(self.root, source)
            if path.stat().st_size > providers.MAX_BYTES:
                raise ValueError('Artifact exceeds 100 MiB.')
            return self.finish(job_id, {'bytes': path.read_bytes(), 'extension': path.suffix.lower()})

    def review(self, job_id, evidence_path):
        with self.lock(job_id):
            job = self.get(job_id)
            if job['status'] != 'generated':
                raise ValueError('Generate and import the asset before reviewing it.')
            if digest(project_file(self.root, job['output']).read_bytes()) != job['output_sha256']:
                raise ValueError('Source artifact changed. Preserve it; record edited derivatives separately.')
            evidence_file = project_file(self.root, evidence_path)
            evidence = json.loads(evidence_file.read_text(encoding='utf-8-sig'))
            if not isinstance(evidence, dict):
                raise ValueError('Review evidence must be a JSON object.')
            if evidence.get('job_id') != job_id or evidence.get('output_sha256') != job['output_sha256']:
                raise ValueError('Evidence must identify this job and its exact source hash.')
            if not evidence.get('inspector') or not evidence.get('engine_build'):
                raise ValueError('Record the inspector and tested engine/build.')
            captures = evidence.get('captures', [])
            if not isinstance(captures, list) or not captures or not all(isinstance(name, str) for name in captures):
                raise ValueError('Supply engine screenshots or recorded in-game audio/video.')
            capture_hashes = [snapshot(self.root, name, providers.MAX_BYTES) for name in captures]
            checks = evidence.get('checks', {})
            if not isinstance(checks, dict) or set(checks) != set(job['recipe']['acceptance']):
                raise ValueError('Evaluate every recipe acceptance criterion, with the same criterion text.')
            for check in checks.values():
                if not isinstance(check, dict) or check.get('status') not in ('pass', 'fail', 'pending') or not str(check.get('observation', '')).strip():
                    raise ValueError('Each check needs pass/fail/pending and a concrete observation.')
            states = [c['status'] for c in checks.values()]
            quality = 'fail' if 'fail' in states else 'pending' if 'pending' in states else 'pass'
            return self.update(job_id, quality=quality, review={'evidence': snapshot(self.root, evidence_path),
                               'captures': capture_hashes, 'result': evidence})

    def summary(self):
        return [{key: job.get(key) for key in ('id', 'status', 'quality', 'remote_id', 'output')} |
                {'asset_id': job['recipe']['asset_id'], 'phase': job['recipe']['phase'], 'provider': job['recipe']['provider']}
                for row in self.db.execute('SELECT data FROM jobs ORDER BY rowid') for job in [json.loads(row[0])]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path('.'))
    commands = parser.add_subparsers(dest='command', required=True)
    doctor = commands.add_parser('doctor')
    doctor.add_argument('--probe', action='store_true', help='Read-only authentication probes, no generation')
    prepare = commands.add_parser('prepare', help='Validate recipe and save job without network/spending')
    prepare.add_argument('recipe')
    budget = commands.add_parser('budget', help='Record existing user authorization; never invent it')
    budget.add_argument('--phase', required=True)
    budget.add_argument('--max-paid-jobs', type=int, required=True, help='Total submissions for this phase; not currency')
    budget.add_argument('--authorization', required=True)
    commands.add_parser('list')
    for name in ('show', 'submit', 'resume', 'attach', 'ingest', 'review'):
        command = commands.add_parser(name)
        command.add_argument('job_id')
        if name == 'attach':
            command.add_argument('--remote-id', required=True)
        if name == 'ingest':
            command.add_argument('--file', required=True)
        if name == 'review':
            command.add_argument('--evidence', required=True)
    args = parser.parse_args()
    if args.command == 'doctor':
        result = providers.doctor(args.probe)
    else:
        ledger = Ledger(args.project)
        try:
            if args.command == 'budget':
                result = ledger.budget(args.phase, args.max_paid_jobs, args.authorization)
            elif args.command == 'prepare':
                result = ledger.prepare(args.recipe)
            elif args.command == 'list':
                result = ledger.summary()
            elif args.command == 'show':
                result = ledger.get(args.job_id)
            elif args.command == 'attach':
                result = ledger.attach(args.job_id, args.remote_id)
            elif args.command == 'ingest':
                result = ledger.ingest(args.job_id, args.file)
            elif args.command == 'review':
                result = ledger.review(args.job_id, args.evidence)
            else:
                result = getattr(ledger, args.command)(args.job_id)
        finally:
            ledger.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
