"""Portable game-agent context and command runner. Python 3.10+."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import uuid

SKILLS = {
    "discovery": "Brainstorm with the user. Ask at most three consequential questions per turn. Explore audience, platform, core loop, scope and references. Record confirmed decisions separately from proposals. End with a playable vertical slice and acceptance criteria.",
    "narrative": "Develop characters, motivations, quest branches, dialogue and endings from confirmed decisions. Connect each narrative beat to player actions. Flag unverified cultural facts and unresolved choices.",
    "gameplay": "Specify controls, feedback, progression, failure and recovery, difficulty and accessibility. Give observable acceptance checks. Ask about contradictions before implementing.",
    "architecture": "Inspect the project and available tools. Choose engine and asset pipeline with the user. Define scene boundaries, data contracts and a dependency-ordered backlog. Pin actual installed versions.",
    "assets": "Create an asset manifest with source, license, scale, axes, polygon and texture budgets. Inspect existing assets first. Persist remote generation job IDs before polling. Reuse completed jobs after handoff.",
    "implementation": "Read confirmed decisions and task acceptance checks. Inspect current files and Git diff before editing. Implement one playable slice. Checkpoint completed work, pending work and exact validation evidence.",
    "verification": "Execute the task acceptance checks against the actual game. Record commands, exit status and artifact paths. Distinguish build success from gameplay verification. Report unavailable checks explicitly."
}

def connect(root):
    folder = root / ".game"
    if not folder.is_dir():
        raise ValueError("Run init first.")
    db = sqlite3.connect(folder / "state.sqlite3")
    db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, kind TEXT, body TEXT)")
    return db

def append(db, kind, body):
    with db:
        db.execute("INSERT INTO events(kind, body) VALUES (?, ?)", (kind, body))

def packet(root, db, role, task):
    brief = (root / ".game" / "brief.md").read_text(encoding="utf-8")
    decisions = db.execute("SELECT id, body FROM events WHERE kind='decision' ORDER BY id").fetchall()
    checkpoints = db.execute("SELECT body FROM events WHERE kind=? ORDER BY id DESC LIMIT 1", ("checkpoint:" + task,)).fetchall()
    return "\n\n".join([
        "# Game agent assignment", SKILLS[role],
        "For authorized continuous work, finish the finite approved phase backlog before the final "
        "response. Check .game/tasks.md and .game/status.md. Intermediate builds are progress "
        "updates: validate, checkpoint, then start the next ready task in the same turn. "
        "Stop only at phase completion or a concrete blocker, required user decision, user stop "
        "or measured budget stop. Unknown quota is not a stop condition.",
        "Resume the current phase. Continue means continue that phase. Before implementation, read "
        ".game/status.md, .game/design.md and .game/tools.md if present. Resolve missing design "
        "choices and verify required tools first. Follow the installed harness-game lifecycle skill. "
        "Never silently switch engine or delivery platform. During brainstorming propose and ask "
        "the next consequential question. Respect read-only mode and identify unsaved decisions.",
        "For media work, read .game/art-direction.md, .game/audio-direction.md and the installed "
        "references/media-providers.md when applicable. Use .harness-game/media_harness.py list "
        "to resume recorded provider jobs before generating. Reuse existing job IDs and preserve "
        "source files. Provider success is not visual/audio acceptance; inspect engine evidence. "
        "Stay inside the authorized media batch; never invent spending approval.",
        "For a coordinated phase, the lead reads task_harness.py status PHASE and handoff PHASE. "
        "Give assigned workers the scoped task packet instead of this full phase prompt.",
        "# Brief", brief,
        "# Confirmed decisions", json.dumps(decisions, ensure_ascii=False),
        "# Current task", task, "# Latest checkpoint", json.dumps(checkpoints, ensure_ascii=False),
        "Inspect the workspace and Git diff before continuing. Preserve confirmed decisions. "
        "Use checkpoint to record progress and evidence. Never claim unexecuted tests passed."
    ])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", default=".")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("--idea", required=True)
    decision = commands.add_parser("decision")
    decision.add_argument("text")
    checkpoint = commands.add_parser("checkpoint")
    checkpoint.add_argument("--task", required=True)
    checkpoint.add_argument("text")
    for name in ("context", "run"):
        command = commands.add_parser(name)
        command.add_argument("--task", required=True)
        command.add_argument("--role", choices=SKILLS, default="implementation")
        if name == "run":
            command.add_argument("--timeout", type=int, default=1800)
            command.add_argument("agent", nargs=argparse.REMAINDER)
    commands.add_parser("doctor")
    args = parser.parse_args()
    root = Path(args.project).resolve()
    if args.command == "init":
        folder = root / ".game"
        folder.mkdir(parents=True, exist_ok=False)
        (folder / "brief.md").write_text(args.idea + "\n", encoding="utf-8")
        connect(root).close()
        print("Initialized", folder)
        return
    if args.command == "doctor":
        for name in ("git", "codex", "claude", "gemini", "opencode", "blender", "godot", "Unity", "UnrealEditor"):
            print(name, shutil.which(name) or "not found on PATH")
        print("Discovery only. Validate engine builds and MCP tools separately.")
        return
    with connect(root) as db:
        if args.command == "decision":
            append(db, "decision", args.text)
        elif args.command == "checkpoint":
            append(db, "checkpoint:" + args.task, args.text)
        else:
            context = packet(root, db, args.role, args.task)
            if args.command == "context":
                print(context)
                return
            agent = args.agent
            if agent and agent[0] == "--":
                agent = agent[1:]
            if not agent:
                raise ValueError("Supply an agent command after --. Context is passed on stdin.")
            run_id = uuid.uuid4().hex
            append(db, "run_started", json.dumps({"id": run_id, "task": args.task, "command": agent}))
            db.commit()
            try:
                result = subprocess.run(agent, input=context, text=True, cwd=root, timeout=args.timeout)
                status = result.returncode
            except subprocess.TimeoutExpired:
                status = 124
            except OSError as error:
                print(error, file=sys.stderr)
                status = 127
            append(db, "run_finished", json.dumps({"id": run_id, "exit_code": status}))
            print("Runner exit status", status, "— verify game acceptance checks separately.")
            raise SystemExit(status)

if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileExistsError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)

