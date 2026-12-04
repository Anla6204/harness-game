---
name: harness-game
description: Build games with persistent project context. Use for game ideas, brainstorming, gameplay and narrative design, Unity or Unreal or Godot setup, Blender and 3D asset pipelines, provider-based image and audio generation, implementation, debugging, playtesting, and resuming game work across agents.
---

# Game development workflow

Work in the user's language. First read [lifecycle](references/lifecycle.md) and resume the current phase. Treat 'continue' as continuation of that phase and 'start' as authorization to resolve its prerequisites before production. For unresolved design choices, use the client's native structured question tool when available and permitted. Read the Interactive questions section in references/discovery.md before asking; use chat choices only when the tool is unavailable. Apply this to gameplay and narrative discussions as well. Load only the relevant reference below. The lead owns the phase. When assigned one worker packet, follow only that assignment, its tools, paths and return contract.

1. Locate the project root and read existing project instructions. Inspect `.game/brief.md`, Git status and the current task checkpoint before changing files.
2. For a new project, clarify the idea then initialize using `python .harness-game/game_harness.py init --idea "agreed brief"`. Run from the game project root. Preserve existing `.game` state.
3. Select a stable task identifier. Obtain shared context with `python .harness-game/game_harness.py context --task TASK`. Read referenced design documents only as needed.
4. Route to one reference based on the user's current request.
   - Idea or unclear requirements → [discovery](references/discovery.md)
   - Gameplay, missions or story → [design](references/design.md)
   - Engines, MCP, CLI, Blender, Meshy or Tripo → [tools](references/tools.md)
   - Slice planning, assets and scene budgets → [preproduction](references/preproduction.md)
   - Coordinating a phase, delegating independent work, or switching agents → [task agents](references/task-agents.md)
   - Implementation or debugging → [build](references/build.md)
   - Playtesting or delivery → [verify](references/verify.md)
   - Art direction, asset fidelity or graphics polish → [visual quality](references/visual-quality.md)
   - Source, license, repair or build an asset → [asset sourcing and rights review](references/asset-sourcing.md)
   - Generate/edit images, 3D or audio through API/MCP/CLI/plugin → [media providers](references/media-providers.md)

   For any task that creates or changes visuals, apply the visual-quality workflow alongside the main task.
   For generated media, use the media-provider workflow and durable job ledger. Harness owns design, tasks, engine integration and review; a media provider only produces assets. Prefer available native tools when they meet the brief; use direct adapters when configured. Never infer provider access from the coding model subscription.
5. Record user-approved decisions with `python .harness-game/game_harness.py decision "decision and rationale"`. Mark replaced decisions explicitly by their ID. Keep proposals and unanswered questions in `.game/design.md`.
6. After each meaningful change and before ending a turn, run `python .harness-game/game_harness.py checkpoint --task TASK "completed work; changed files; tests and evidence; pending work; next action"`.
7. On model handoff, retain the project and `.game` directory. Review current files against the latest checkpoint. Resume pending work. Reuse existing asset job IDs.

Keep full logs and large media in files. Put paths and brief outcomes in checkpoints. Preserve approved requirements when condensing context. Agent instructions guide checkpointing, so inspect uncommitted changes after abrupt interruption.

For authorized production, continue through the agreed phase and consolidate human review at its end. At every task/asset boundary follow references/budget.md; stop and hand off when an applicable measured remaining budget is below 5%. Treat unavailable telemetry as unknown. Read lifecycle.md for the full execution and review rules.

## Continuous work

For a production phase with multiple tasks, register the approved remaining work in the task board. Follow [task agents](references/task-agents.md) to claim independent tasks, dispatch with available client tools, and verify returned evidence. The lead applies phase completion rules. Workers return after their assigned task.

When the user authorizes continuous execution, apply the Turn completion contract in references/lifecycle.md before every final response. An intermediate build belongs in a progress update. Continue the remaining finite phase backlog in the same turn. Reuse current authorization and checkpoint after each task. Pause at the agreed phase review or a concrete stop condition.
