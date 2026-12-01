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

At the start of an authorized phase, record its scope, task IDs, acceptance criteria and end-of-phase review milestone in .game/status.md. Reuse the approved design and existing authorization. Execute ready tasks in dependency order, validate, checkpoint, and continue to the next task. Intermediate assets and builds are internal checkpoints. Keep the user informed with brief progress updates.

Collect subjective feel/art feedback for the phase review while continuing independent approved tasks. Pause earlier for an unresolved decision that materially changes scope, blocked required access, user cancellation, an actual quota interruption or the token stop condition below. A pending manual playtest alone does not block unrelated implementation. Do not claim the unperformed playtest passed. At phase completion, deliver one consolidated build, checks, known gaps and focused review questions.

## Token budget checkpoints

After every completed task or asset, after validation/checkpointing, and before starting the next operation, read [budget](budget.md). Apply the user's stop threshold of strictly below 5% only to an actual reported remaining-token/quota percentage. Persist progress before pausing. The phase-review rule yields to this early-stop condition.
