"""Run one previously authorized, stdin-capable agent CLI on a claimed task."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def ledger(project, *arguments):
    script = Path(__file__).resolve().with_name("task_harness.py")
    run = subprocess.run([sys.executable, "-X", "utf8", str(script), "--project",
                          str(project), *arguments], cwd=project, capture_output=True,
                         encoding="utf-8", errors="replace")
    if run.returncode:
        raise ValueError(run.stderr.strip() or run.stdout.strip() or "Task board command failed.")
    return json.loads(run.stdout)


def launch(project, phase, task, worker, command, timeout):
    if not command or timeout < 1:
        raise ValueError("Supply a worker command after -- and a positive timeout.")
    command = command.copy()
    executable = shutil.which(command[0])
    if not executable:
        raise ValueError("Worker executable not found: " + command[0])
    command[0] = str(Path(executable).resolve())
    if not (project / ".game").is_dir():
        raise ValueError("Initialize the game before dispatching a task.")

    runs = project / ".game" / "worker-runs"
    runs.mkdir(exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(dir=runs, prefix="run-"))
    try:
        claim = ledger(project, "claim", phase, task, "--worker", worker)
    except Exception:
        run_dir.rmdir()
        raise

    relative = run_dir.relative_to(project)
    result_file = relative / "result.json"
    ticket = run_dir / "claim.json"
    # Keep recovery credentials with the lead, outside the worker prompt and logs.
    with os.fdopen(os.open(ticket, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                   "w", encoding="utf-8") as handle:
        json.dump({key: claim[key] for key in ("phase", "task", "worker", "attempt", "token")}, handle)

    assignment = {
        "assignment": claim["packet"],
        "result_file": result_file.as_posix(),
        "instructions": [
            "Complete this single task within its declared scopes. The lead owns the rest of the phase.",
            "Write your JSON result to result_file relative to the game root. The lead's runner submits it.",
            "Use keys summary, changed, evidence, checks, media_jobs, next_action. Paths are relative to the game root.",
            "Each check contains criterion (the exact assigned text), status (pass, fail, or pending), and observation.",
            "Put existing evidence file paths in evidence. Exclude result_file itself from changed and evidence.",
            "Use tools only within the granted scope and budget. Identify unfinished checks honestly.",
        ],
    }
    try:
        with (run_dir / "worker.log").open("wb") as log:
            result = subprocess.run(command, input=json.dumps(assignment, ensure_ascii=False).encode("utf-8"),
                                    cwd=project, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        if result.returncode:
            raise ValueError(f"Worker exited with status {result.returncode}.")
        if not (project / result_file).is_file():
            raise ValueError("Worker exited without writing the requested result file.")
        submission = ledger(project, "submit", phase, task, "--token", claim["token"],
                            "--result", result_file.as_posix())
    except (OSError, ValueError, subprocess.TimeoutExpired, KeyboardInterrupt) as error:
        raise ValueError(
            f"{error} Inspect {relative.as_posix()}/worker.log and the task status. "
            f"The attempt is {claim['attempt']}. Reconcile files, active processes and provider jobs "
            "before using release. A recoverable result can be submitted with the local claim ticket."
        ) from None
    ticket.unlink()
    return {"phase": phase, "task": task, "attempt": claim["attempt"],
            "run_directory": relative.as_posix(), "submission": submission}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("."))
    parser.add_argument("--worker", required=True)
    parser.add_argument("--timeout", type=int, default=1800, help="Maximum seconds for this worker")
    parser.add_argument("phase")
    parser.add_argument("task")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    try:
        report = launch(args.project.resolve(), args.phase, args.task, args.worker, command, args.timeout)
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + "\n")
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
