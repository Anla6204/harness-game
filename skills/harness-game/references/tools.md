# Tool setup and assets

Run `python .harness-game/game_harness.py doctor`. Inspect engine project markers and installed versions. Record capabilities in `.game/tools.md` as detected, verified or unavailable, with exact verification evidence.

For Unity inspect ProjectSettings and Packages; verify Editor version and a small build/test. For Unreal inspect the uproject and plugins; verify Editor and build tools. For Godot verify project.godot and export templates. For Blender verify CLI and a small export. Consult current official documentation before writing version-sensitive commands.

Discover tools exposed by the current client's MCP/plugin interface. Prefer installed integrations. Explain required installation and cost when a new service is needed. Follow user authorization for installs and paid generation. Never claim a connection based only on a configuration file.

For Meshy or Tripo, record service, request parameters, job ID, status, output path and source/license in `.game/assets.md`. Persist job ID immediately after submission. Query an existing job before resubmitting after interruption. Validate scale, axes, topology, materials and texture budgets before importing. Use available assets or placeholders when appropriate and record replacement work.

Keep credentials in the client's secret configuration or environment, outside project notes. Provide a concrete fallback when a tool is unavailable. This skill supplies the workflow; actual engine/service execution requires configured tools on the user's system.

For provider-based images, 3D and audio, follow [media providers](media-providers.md). The bundled media CLI supports direct OpenAI image, Tripo v3 and ElevenLabs APIs plus a ledger for external MCP/CLI/plugin tools. Run its `doctor` before configuring anything new. Use `doctor --probe` only for non-generating connection checks. Record exact model and capability evidence; a successful auth probe does not verify generation or asset quality.

## Setup assistance is an active task

Before implementing a task, list only its required capabilities and inspect actual availability. Search configured executable paths as well as PATH. Distinguish installed, executable, connected and task-verified. An executable version check alone does not verify export, build or editor control.

If a required tool is missing, give the user a concrete setup recipe in their shell and OS. Include official download/documentation URL verified at time of use, required version/modules, installation path, exact connection steps for their client, a minimal probe, expected success and troubleshooting for observed errors. Execute authorized setup where the environment permits. If the user's machine is inaccessible, provide the steps and wait for the relevant output. Avoid asking the user to diagnose vague "tool missing" messages.

For Windows label CMD and PowerShell commands correctly and quote absolute paths. Unity needs Editor rather than only Hub; check the project's pinned Editor version and modules for the actual target. Blender CLI needs blender.exe and a background script/export probe. MCP additionally needs a compatible add-on/server, client registration, running editor where required and an actual discovery/read call.

For Tripo/Meshy verify CLI/API/MCP authentication and account capabilities using non-generating calls first. Explain credits before chargeable generation and follow the user's spending authorization. Never invent success when a service cannot be reached.

Missing engine access must not trigger an unapproved switch to a web prototype. Offer the tool setup or a clearly scoped alternative and obtain the user's choice only if the alternative changes the agreed plan. Save successful exact commands and paths for later sessions.

