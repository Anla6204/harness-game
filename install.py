"""Install project-scoped game skills into supported agent clients."""
import argparse
from pathlib import Path
from datetime import datetime
import shutil

CLIENTS = {'codex': ('.agents/skills', 'AGENTS.md'), 'claude': ('.claude/skills', 'CLAUDE.md'), 'gemini': ('.gemini/skills', 'GEMINI.md'), 'opencode': ('.opencode/skills', 'AGENTS.md')}
CLIENTS['antigravity'] = CLIENTS['codex']

def install(project, client, update=False):
    source = Path(__file__).resolve().parent
    directory, instructions = CLIENTS[client]
    files = {project / directory / 'harness-game' / 'SKILL.md': (source / 'skills/harness-game/SKILL.md').read_bytes()}
    for path in (source / 'skills/harness-game/references').glob('*.md'):
        files[project / directory / 'harness-game/references' / path.name] = path.read_bytes()
    files[project / '.harness-game/game_harness.py'] = (source / 'game_harness.py').read_bytes()
    for name in ('media_harness.py', 'media_providers.py', 'task_harness.py', 'task_worker.py', 'docs/unity-asset-checks.md', 'THIRD_PARTY_NOTICES.md'):
        files[project / '.harness-game' / name] = (source / name).read_bytes()
    for folder in ('examples/media', 'examples/tasks', 'examples/assets', 'unity', 'third_party/ohmygame'):
        for path in (source / folder).rglob('*'):
            if path.is_file():
                files[project / '.harness-game' / path.relative_to(source)] = path.read_bytes()
    # Preflight all conflicts before writing any files.
    for path, content in files.items():
        if path.exists() and path.read_bytes() != content and not update:
            raise ValueError(f'Existing file differs: {path}. Back it up and remove it before upgrading.')
    target = project / instructions
    existing = target.read_text(encoding='utf-8') if target.exists() else ''
    # Codex and Antigravity share the same workspace rule and skill files.
    rule_owner = 'codex' if client == 'antigravity' else client
    marker = f'<!-- harness-game:{rule_owner} -->'
    block = f'{marker}\nFor game creation, gameplay, narrative, assets, engine setup or playtesting, read {directory}/harness-game/SKILL.md and follow the relevant workflow. Resume from project state before asking repeated questions.\n{marker}'
    if marker in existing and block not in existing:
        raise ValueError(f'Existing harness instructions differ in {target}')
    if update:
        backup = project / '.harness-game/backups' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        for path, content in files.items():
            if path.exists() and path.read_bytes() != content:
                destination = backup / path.relative_to(project)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    if block not in existing:
        target.write_text(existing + '\n\n' + block + '\n', encoding='utf-8')
    print(f'Installed {client} skills in {project}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--client', choices=CLIENTS, required=True)
    parser.add_argument('--update', action='store_true', help='Back up and replace bundled harness files')
    args = parser.parse_args()
    try:
        install(args.project.resolve(), args.client, args.update)
    except ValueError as error:
        parser.exit(2, str(error) + '\n')
