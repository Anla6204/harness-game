"""Project-scoped task coordination for a lead agent and its workers (Python 3.10+)."""

import argparse
from contextlib import closing
from graphlib import CycleError, TopologicalSorter
import hashlib
import hmac
import json
from pathlib import Path, PureWindowsPath
import re
import secrets
import sqlite3
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(value, field, limit=4000):
    require(isinstance(value, str) and value.strip() and len(value) <= limit,
            f'{field} needs nonempty text (max {limit} characters).')
    return value.strip()


def identifier(value, field):
    value = string(value, field, 80)
    require(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', value), f'Invalid {field}: {value}')
    return value


def items(value, field, normalizer=string, nonempty=False):
    require(isinstance(value, list) and (value or not nonempty), f'Invalid list: {field}')
    result = [normalizer(v, field) for v in value]
    require(len(set(result)) == len(result), f'Duplicate entries in {field}.')
    return result


def relative(root, value, field):
    name = string(value, field).replace('\\', '/').rstrip('/')
    windows = PureWindowsPath(name)
    parts = name.split('/')
    require(name and not windows.anchor and all(part not in ('', '.', '..') for part in parts)
            and not re.search(r'[<>:"|?*\x00-\x1f]', name)
            and all(not part.endswith(('.', ' ')) and not PureWindowsPath(part).is_reserved() for part in parts),
            f'{field} must use literal project-relative file or directory paths: {name}')
    resolved = (root / name).resolve()
    require(resolved.is_relative_to(root) and resolved != root, f'{field} escapes the project: {name}')
    # Store a single path for aliases through an existing symlink or junction.
    return resolved.relative_to(root).as_posix()


def read_json(root, name):
    file = Path(name)
    if not file.is_absolute():
        file = root / file
    return json.loads(file.read_text(encoding='utf-8-sig'))


def normalize_plan(root, plan):
    require(isinstance(plan, dict), 'Plan must be a JSON object.')
    phase = identifier(plan.get('phase'), 'phase')
    goal = string(plan.get('goal'), 'goal')
    criteria = items(plan.get('exit_criteria'), 'exit_criteria', nonempty=True)
    limit = plan.get('max_parallel', 2)
    require(type(limit) is int and 1 <= limit <= 32, 'max_parallel must be 1..32.')
    raw = plan.get('tasks')
    require(isinstance(raw, list) and raw, 'Phase requires a finite, nonempty task list.')
    specs = {}
    for entry in raw:
        require(isinstance(entry, dict), 'Each task must be an object.')
        unknown_fields = entry.keys() - {'id', 'role', 'goal', 'acceptance', 'depends_on', 'resources', 'tools', 'reads', 'writes'}
        require(not unknown_fields, f'Unknown task fields: {sorted(unknown_fields)}')
        task = identifier(entry.get('id'), 'task id')
        require(task not in specs, f'Duplicate task: {task}')
        spec = {'id': task, 'role': string(entry.get('role'), 'role', 100),
                'goal': string(entry.get('goal'), 'task goal'),
                'acceptance': items(entry.get('acceptance'), 'acceptance', nonempty=True),
                'depends_on': items(entry.get('depends_on', []), 'depends_on', identifier),
                'resources': items(entry.get('resources', []), 'resources', identifier),
                'tools': items(entry.get('tools', []), 'tools')}
        for field in ('reads', 'writes'):
            spec[field] = items(entry.get(field, []), field, lambda name, label: relative(root, name, label))
        for scope in spec['writes']:
            key = scope.casefold()
            require('.git' not in key.split('/') and key != '.game'
                    and not re.match(r'^\.game/tasks\.sqlite3(?:$|[-/])', key),
                    f'Write scope includes repository or coordination metadata: {scope}')
        specs[task] = spec
    dependencies = {k: set(v['depends_on']) for k, v in specs.items()}
    unknown = set.union(*dependencies.values()) - specs.keys()
    require(not unknown, f'Unknown dependencies: {sorted(unknown)}')
    try:
        tuple(TopologicalSorter(dependencies).static_order())
    except CycleError as error:
        raise ValueError(f'Dependency cycle: {error.args[1]}') from None
    return {'phase': phase, 'goal': goal, 'exit_criteria': criteria, 'max_parallel': limit, 'tasks': list(specs.values())}


def open_board(root):
    folder = root / '.game'
    require(folder.is_dir(), 'Initialize the game project before registering a phase.')
    db = sqlite3.connect(folder / 'tasks.sqlite3', timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS phases (
            id TEXT PRIMARY KEY, spec TEXT NOT NULL, pause_note TEXT
        );
        CREATE TABLE IF NOT EXISTS tasks (
            phase TEXT NOT NULL, id TEXT NOT NULL, spec TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending', attempt INTEGER NOT NULL DEFAULT 0,
            worker TEXT, token_hash TEXT, result TEXT, note TEXT, handle TEXT,
            PRIMARY KEY(phase,id)
        );
        CREATE INDEX IF NOT EXISTS task_state ON tasks(state);
    """)
    if 'handle' not in {r['name'] for r in db.execute('PRAGMA table_info(tasks)')}:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if 'handle' not in {r['name'] for r in db.execute('PRAGMA table_info(tasks)')}:
                db.execute('ALTER TABLE tasks ADD COLUMN handle TEXT')
    return db


def register(db, root, payload):
    plan = normalize_plan(root, payload)
    phase = plan['phase']
    encoded = json.dumps(plan, sort_keys=True, ensure_ascii=False)
    row = db.execute('SELECT spec FROM phases WHERE id=?', (phase,)).fetchone()
    if row:
        require(row['spec'] == encoded, 'Phase already exists with a different plan. Preserve its state and register revised scope under a new phase ID.')
    else:
        db.execute('INSERT INTO phases (id,spec) VALUES (?,?)', (phase, encoded))
        db.executemany('INSERT INTO tasks (phase,id,spec) VALUES (?,?,?)',
                       ((phase, task['id'], json.dumps(task, ensure_ascii=False)) for task in plan['tasks']))
    return {'phase': phase, 'registered': len(plan['tasks'])}


def path_key(name):
    # Unity asset files and their .meta sidecars share ownership.
    return name.casefold().removesuffix('.meta').split('/')


def overlaps(left, right):
    return left[:len(right)] == right or right[:len(left)] == left


def conflicts(spec, other):
    if {r.casefold() for r in spec['resources']} & {r.casefold() for r in other['resources']}:
        return True
    left = [(path_key(p), kind) for kind in ('reads', 'writes') for p in spec[kind]]
    right = [(path_key(p), kind) for kind in ('reads', 'writes') for p in other[kind]]
    return any((kind == 'writes' or other_kind == 'writes') and overlaps(p, q)
               for p, kind in left for q, other_kind in right)


class Board:
    def __init__(self, db, root, phase):
        self.db, self.root, self.phase = db, root, phase
        row = db.execute('SELECT spec,pause_note FROM phases WHERE id=?', (phase,)).fetchone()
        require(row is not None, f'Unknown phase: {phase}')
        self.plan = json.loads(row['spec'])
        self.pause_note = row['pause_note']
        records = db.execute('SELECT * FROM tasks WHERE phase=? ORDER BY rowid', (phase,))
        self.tasks = {r['id']: dict(r) | {'spec': json.loads(r['spec'])} for r in records}
        records = db.execute("SELECT phase,id,spec,state FROM tasks WHERE state IN ('running','submitted')")
        self.owned = [dict(r) | {'spec': json.loads(r['spec'])} for r in records]

    def task(self, name):
        require(name in self.tasks, f'Unknown task: {name}')
        return self.tasks[name]

    def blocked(self, row):
        if row['state'] != 'pending':
            return row['state']
        if self.pause_note:
            return 'phase paused: ' + self.pause_note
        waiting = [i for i in row['spec']['depends_on'] if self.tasks[i]['state'] != 'accepted']
        if waiting:
            return 'waiting for acceptance: ' + ', '.join(waiting)
        running = sum(r['state'] == 'running' and r['phase'] == self.phase for r in self.owned)
        if running >= self.plan['max_parallel']:
            return 'phase worker limit reached'
        for other in self.owned:
            if conflicts(row['spec'], other['spec']):
                return f"scope or resource owned by {other['phase']}/{other['id']}"
        return None

    def status(self):
        tasks, ready = [], []
        for key, row in self.tasks.items():
            reason = self.blocked(row)
            task = {field: row[field] for field in ('id', 'state', 'attempt', 'worker', 'handle', 'note')}
            if reason is None:
                ready.append(key)
            elif row['state'] == 'pending':
                task['blocked_by'] = reason
            tasks.append(task)
        return {'phase': self.phase, 'paused': self.pause_note, 'max_parallel': self.plan['max_parallel'],
                'ready': ready, 'tasks': tasks,
                'ready_for_phase_review': all(r['state'] == 'accepted' for r in self.tasks.values())}

    def packet(self, name):
        row = self.task(name)
        upstream = []
        for task in row['spec']['depends_on']:
            dep = self.task(task)
            report = json.loads(dep['result']) if dep['result'] else {}
            upstream.append({'task': task, 'state': dep['state'], 'summary': report.get('summary'),
                             'evidence': report.get('evidence', []), 'media_jobs': report.get('media_jobs', [])})
        return {'phase': self.phase, 'phase_goal': self.plan['goal'], 'task': row['spec'],
                'dependencies': upstream, 'last_review_or_recovery': row['note'],
                'previous_result': json.loads(row['result']) if row['result'] else None,
                'instructions': 'Work only within this task. Read declared inputs and project rules. Return changed paths, existing evidence, checks and media job IDs to the lead. Coordinate shared tools and paid calls with the lead.'}

    def handoff(self):
        status = self.status()
        reports = []
        for row in self.tasks.values():
            if row['result']:
                result = json.loads(row['result'])
                reports.append({'task': row['id'], 'summary': result['summary'], 'evidence': result['evidence'],
                                'media_jobs': result['media_jobs'], 'next_action': result['next_action']})
        return dict(status, goal=self.plan['goal'], exit_criteria=self.plan['exit_criteria'],
                    reports=reports, context_files=[p for p in ('.game/brief.md', '.game/design.md', '.game/tools.md', '.game/status.md') if (self.root / p).exists()])

    def claim(self, name, worker):
        row = self.task(name)
        reason = self.blocked(row)
        require(reason is None, f'Cannot claim {name}: {reason}')
        token = secrets.token_hex(24)
        worker = string(worker, 'worker', 120)
        self.db.execute("""UPDATE tasks SET state='running',worker=?,token_hash=?,attempt=attempt+1
                           WHERE phase=? AND id=?""", (worker, token_digest(token), self.phase, name))
        return {'phase': self.phase, 'task': name, 'attempt': row['attempt'] + 1, 'worker': worker,
                'token': token, 'packet': self.packet(name)}

    def submit(self, name, token, result):
        row = self.task(name)
        require(row['state'] == 'running' and hmac.compare_digest(row['token_hash'], token_digest(token)),
                'Submission needs the token from the current running claim.')
        report = validate_result(self.root, row['spec'], result)
        self.db.execute("UPDATE tasks SET state='submitted',token_hash=NULL,result=? WHERE phase=? AND id=?",
                        (json.dumps(report, ensure_ascii=False), self.phase, name))
        return {'task': name, 'state': 'submitted', 'attempt': row['attempt']}

    def bind(self, name, token, handle):
        row = self.task(name)
        require(row['state'] == 'running' and hmac.compare_digest(row['token_hash'], token_digest(token)),
                'Binding a child requires the token from the current running claim.')
        handle = string(handle, 'native handle', 256)
        require(row['handle'] in (None, handle), 'This attempt is already bound to a different native child.')
        self.db.execute('UPDATE tasks SET handle=? WHERE phase=? AND id=?', (handle, self.phase, name))
        return {'task': name, 'attempt': row['attempt'], 'handle': handle}

    def review(self, name, decision, note):
        row = self.task(name)
        require(row['state'] == 'submitted', 'Only submitted work can be reviewed.')
        if decision == 'accept':
            report = json.loads(row['result'])
            require(all(c['status'] == 'pass' for c in report['checks']), 'Acceptance requires passing checks for every criterion.')
            for path, sha in report['evidence_sha256'].items():
                require(relative(self.root, path, 'evidence') == path and file_digest(self.root / path) == sha,
                        f'Evidence changed since submission: {path}')
            state = 'accepted'
        else:
            state = 'pending'
        self.db.execute('UPDATE tasks SET state=?,note=?,worker=NULL,handle=NULL WHERE phase=? AND id=?',
                        (state, string(note, 'review note'), self.phase, name))
        return {'task': name, 'state': state}

    def release(self, name, attempt, stopped, note):
        row = self.task(name)
        require(stopped and row['state'] == 'running' and row['attempt'] == attempt,
                'Confirm the current worker stopped and supply its current attempt number.')
        self.db.execute("UPDATE tasks SET state='pending',worker=NULL,handle=NULL,token_hash=NULL,note=? WHERE phase=? AND id=?",
                        (string(note, 'recovery note'), self.phase, name))
        return {'task': name, 'state': 'pending', 'released_attempt': attempt}


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def file_digest(path):
    require(path.is_file(), f'Missing evidence file: {path}')
    h = hashlib.sha256()
    with path.open('rb') as file:
        while chunk := file.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def validate_result(root, spec, data):
    require(isinstance(data, dict), 'Result must be a JSON object.')
    summary = string(data.get('summary'), 'summary')
    normalize = lambda value, field: relative(root, value, field)
    changed = items(data.get('changed'), 'changed', normalize)
    for path in changed:
        key = path_key(path)
        require(any(key[:len(path_key(scope))] == path_key(scope) for scope in spec['writes']),
                f'Changed path is outside task write scope: {path}')
    evidence = items(data.get('evidence'), 'evidence', normalize, nonempty=True)
    raw = data.get('checks')
    require(isinstance(raw, list), 'checks must be a list.')
    checks = []
    for check in raw:
        require(isinstance(check, dict) and check.get('status') in ('pass', 'fail', 'pending'),
                'Each check needs a criterion, pass/fail/pending and an observation.')
        checks.append({'criterion': string(check.get('criterion'), 'criterion'),
                       'status': check['status'], 'observation': string(check.get('observation'), 'observation')})
    require(sorted(c['criterion'] for c in checks) == sorted(spec['acceptance']),
            'Report each acceptance criterion exactly once.')
    return {'summary': summary, 'changed': changed, 'evidence': evidence,
            'evidence_sha256': {p: file_digest(root / p) for p in evidence}, 'checks': checks,
            'media_jobs': items(data.get('media_jobs', []), 'media_jobs'),
            'next_action': string(data.get('next_action'), 'next_action') if data.get('next_action') else ''}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path('.'))
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('plan').add_argument('file')
    commands.add_parser('phases')
    for name in ('status', 'handoff', 'pause', 'resume', 'packet', 'claim', 'bind', 'submit', 'review', 'release'):
        p = commands.add_parser(name)
        p.add_argument('phase')
        if name in ('packet', 'claim', 'bind', 'submit', 'review', 'release'):
            p.add_argument('task')
        if name in ('pause', 'review', 'release'):
            p.add_argument('--note', required=True)
        if name == 'claim':
            p.add_argument('--worker', required=True)
        if name in ('bind', 'submit'):
            p.add_argument('--token', required=True)
        if name == 'bind':
            p.add_argument('--handle', required=True)
        if name == 'submit':
            p.add_argument('--result', required=True)
        if name == 'review':
            p.add_argument('--decision', choices=['accept', 'rework'], required=True)
        if name == 'release':
            p.add_argument('--stopped', action='store_true', required=True)
            p.add_argument('--attempt', type=int, required=True)
    args = parser.parse_args()
    root = args.project.resolve()
    name = args.command
    with closing(open_board(root)) as db, db:
        # The check, claim and conflicting-scope lookup must share one writer transaction.
        db.execute('BEGIN' if name in ('phases', 'packet', 'status', 'handoff') else 'BEGIN IMMEDIATE')
        if name == 'plan':
            output = register(db, root, read_json(root, args.file))
        elif name == 'phases':
            rows = db.execute('SELECT id,spec,pause_note FROM phases ORDER BY rowid')
            output = {'phases': [{'phase': row['id'], 'goal': json.loads(row['spec'])['goal'],
                                  'paused': row['pause_note']} for row in rows]}
        else:
            board = Board(db, root, args.phase)
            if name in ('status', 'handoff'):
                output = getattr(board, name)()
            elif name == 'packet':
                output = board.packet(args.task)
            elif name == 'claim':
                output = board.claim(args.task, args.worker)
            elif name == 'bind':
                output = board.bind(args.task, args.token, args.handle)
            elif name == 'submit':
                output = board.submit(args.task, args.token, read_json(root, args.result))
            elif name == 'review':
                output = board.review(args.task, args.decision, args.note)
            elif name == 'release':
                output = board.release(args.task, args.attempt, args.stopped, args.note)
            else:
                note = string(args.note, 'pause note') if name == 'pause' else None
                db.execute('UPDATE phases SET pause_note=? WHERE id=?', (note, args.phase))
                output = {'phase': args.phase, 'paused': note}
    # Redirected CLI output must remain decodable on Windows legacy code pages.
    print(json.dumps(output, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
