# Project lifecycle

At every turn read the current phase, latest user intent and pending decisions. Use the earliest incomplete dependency of the requested task.

| Phase | Required outcome | Next action |
| --- | --- | --- |
| Discovery | Player, platform, core loop, camera/controls, style, scope, uncertainties | Propose alternatives and ask the next consequential question |
| Design | Playable slice, gameplay rules, narrative, acceptance criteria and explicit engine choice | Present a concise design summary and resolve material gaps |
| Setup | Required tools configured and verified for the next task | Run probes or guide installation and connection |
| Preproduction | Task dependencies, asset budget, scene plan and build target | Choose one small end-to-end slice |
| Production | Implemented slice and recorded actual checks | Playtest and iterate |
| Delivery | Build artifact, known issues, reproducible launch steps | Handoff and feedback |

"Continue" means continue the current phase. "Start" authorizes the next applicable action, beginning with missing design decisions and setup verification. Reuse existing authorization. Never silently replace Unity/Unreal with a browser engine, or substitute a greybox for approved realistic art as a completed deliverable. A greybox may be proposed as an explicit intermediate milestone.

Maintain .game/status.md with phase, active task, approved engine/platform/style, pending decisions, blockers, verified capabilities, latest evidence and next action. Every tool entry must name its verification command or tool call, outcome and timestamp. A missing optional asset service only blocks tasks requiring that service.

In Plan/read-only mode follow the client's write restrictions. Keep a compact pending-state summary in the conversation and explicitly identify unsaved decisions. Continue brainstorming normally. On the first authorized writable turn, reconcile that summary with existing state before implementing. Never claim unsaved decisions were persisted.

Before production, read design, status and tools. Missing required capability returns the task to setup. Missing major design choice returns it to discovery/design. Execute independent work that is actually feasible. Do not repeatedly ask approval already supplied by the user.

These are agent workflow instructions. They rely on the host agent following them and do not provide an OS-level execution gate.

## Continuous execution and review milestones

For a production backlog managed by the task board, [task agents](task-agents.md) defines assignment, conflict checks and lead review. On resumption read the board and the phase handoff before launching workers. The board is authoritative for task state, and Markdown holds design decisions and historical notes. A worker returns after one assignment and the lead continues the phase.

At the start of an authorized phase, record its scope, task IDs, acceptance criteria and end-of-phase review milestone in .game/status.md. Reuse the approved design and existing authorization. Execute ready tasks in dependency order, validate, checkpoint, and continue to the next task. Intermediate assets and builds are internal checkpoints. Keep the user informed with brief progress updates.

Collect subjective feel/art feedback for the phase review while continuing independent approved tasks. Pause earlier for an unresolved decision that materially changes scope, blocked required access, user cancellation, an actual quota interruption or the token stop condition below. A pending manual playtest alone does not block unrelated implementation. Do not claim the unperformed playtest passed. At phase completion, deliver one consolidated build, checks, known gaps and focused review questions.

## Token budget checkpoints

After every completed task or asset, after validation/checkpointing, and before starting the next operation, read [budget](budget.md). Apply the user's stop threshold of strictly below 5% only to an actual reported remaining-token/quota percentage. Persist progress before pausing. The phase-review rule yields to this early-stop condition.

## Turn completion contract

Before any final response, compare the whole authorized phase backlog against its exit criteria. Completing one task, producing an intermediate executable, passing tests or writing a checkpoint does not complete the phase. Report these as a progress update and immediately start the next ready task in the same turn.

When asked to work continuously, read .game/tasks.md and .game/status.md. Record the phase goal and concrete exit criteria. Use an already agreed milestone. If missing, derive a finite milestone from the approved design and list its task IDs in a progress update; continue without routine confirmation. A useful gameplay milestone is a complete agreed player loop with required integrations and checks. Avoid redefining a phase as the single task just completed.

Execution loop:
1. Select the next incomplete task whose dependencies and required capabilities are satisfied.
2. Implement, run relevant checks, fix recoverable failures and checkpoint.
3. Inspect actual budget telemetry as specified in budget.md.
4. Re-evaluate the remaining phase backlog. Continue with the next ready task.
5. If blocked, record the reason and try other independent authorized tasks. If all remaining work is blocked, provide the exact blocker and handoff.

End the turn only for completed phase exit criteria, a user request to stop, an unavoidable required user decision/permission, all remaining tasks concretely blocked, an actual usage interruption or the measured budget stop condition. Unknown quota does not justify ending a turn. Pending subjective playtesting is collected for phase review and only blocks work that genuinely depends on its answer.

At a legitimate stop, report the phase outcome and remaining gaps. If it is an early stop, identify the unfinished task IDs and why each remaining path cannot proceed. Do not ask the user to repeat "continue" for work already authorized.

The host can terminate a turn independently. A skill cannot reopen a finished turn or guarantee unattended execution across host limits. Cross-turn automation requires an external runner and is not implemented here.

