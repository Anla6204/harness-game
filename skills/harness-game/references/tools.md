# Tool setup and assets

Run `python .harness-game/game_harness.py doctor`. Inspect engine project markers and installed versions. Record capabilities in `.game/tools.md` as detected, verified or unavailable, with exact verification evidence.

For Unity inspect ProjectSettings and Packages; verify Editor version and a small build/test. For Unreal inspect the uproject and plugins; verify Editor and build tools. For Godot verify project.godot and export templates. For Blender verify CLI and a small export. Consult current official documentation before writing version-sensitive commands.

Discover tools exposed by the current client's MCP/plugin interface. Prefer installed integrations. Explain required installation and cost when a new service is needed. Follow user authorization for installs and paid generation. Never claim a connection based only on a configuration file.

For Meshy or Tripo, record service, request parameters, job ID, status, output path and source/license in `.game/assets.md`. Persist job ID immediately after submission. Query an existing job before resubmitting after interruption. Validate scale, axes, topology, materials and texture budgets before importing. Use available assets or placeholders when appropriate and record replacement work.

Keep credentials in the client's secret configuration or environment, outside project notes. Provide a concrete fallback when a tool is unavailable. This skill supplies the workflow; actual engine/service execution requires configured tools on the user's system.
