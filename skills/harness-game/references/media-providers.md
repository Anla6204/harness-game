# Media providers: image, 3D and audio

## Ownership and routing

Keep harness-game in charge of the finite phase backlog, art/audio direction, engine integration, tests and phase review. Providers only generate/edit media. No OhMyGame app, daemon, canvas, coding agent or game runtime is required. See `.harness-game/THIRD_PARTY_NOTICES.md` for upstream design references.

Choose an actually available native client tool, MCP, CLI or plugin first if it supports the required operation and approved costs. Otherwise use the bundled direct API adapter. Never silently change style, provider, model, engine or paid budget to get past a blocker. An unavailable provider blocks dependent assets, not all independent phase tasks. Do not replace a realistic hero asset with primitives and call it finished.

Direct adapters:
- OpenAI: `image.generate`, `image.edit` (GPT Image base64 PNG output).
- Tripo v3: `model3d.text`, `model3d.image` (single reference, GLB output, resumable task).
- ElevenLabs: `audio.sfx`, `audio.speech`, `audio.music` (MP3 output).
- `external`: record the actual native/MCP/CLI/plugin name and model; invoke it through the client, then ingest its local output. This route does not execute a hidden shell command or create an MCP connection. It can cover Meshy, Gemini image tools, ComfyUI and other installed integrations, after checking actual capabilities.

Direct multiview is not supported; an external `model3d.image` recipe can carry up to 16 reference files, subject to the actual tool's limits and view ordering. Rigging, remesh, 3D retexture and dedicated background removal are not operations in this ledger version. Perform local cleanup through verified tools and record derivatives in `.game/assets.md`; paid advanced operations require extending and testing the recipe/adapter contract first. Do not mislabel them as supported generation jobs. Direct model IDs are explicit recipe fields; check current provider docs/account access before selecting them.

## Preflight and batch authorization

Run from the game root:
```
python .harness-game/media_harness.py doctor
python .harness-game/media_harness.py doctor --probe
```
The first command reports environment-key presence only. The second makes read-only authentication requests; generation, model access and quality remain unverified. Native/MCP tools need their own discovery/auth probe. Log verified capability evidence in `.game/tools.md`. Do not store API keys in project files, prompts, chat or Git. Environment names are `OPENAI_API_KEY`, `TRIPO_API_KEY`, `ELEVENLABS_API_KEY`. They must be available to the process executing the CLI; setting a variable in another terminal does not change an already-running desktop app's environment.

Before production resolve missing art direction, audio direction, tool access and paid budget. Follow existing authorization; ask only for missing decisions. Default direct generation allowance is zero. Once the user approves a batch, record its total submission allowance with `budget --phase PHASE --max-paid-jobs N --authorization "actual user approval and scope"`. Do not invent approval or increase N automatically. N is a total for the phase, not N more. Every started job consumes one reservation, including failed/uncertain jobs; changing phase names to bypass it is prohibited. The ledger limits job count, NOT money, credits, native tool calls or account quota. Use provider-side spend limits for a hard currency cap. External workflows must follow the same reservation protocol but the CLI cannot enforce calls made outside it.

Apply `budget.md` at every asset/task boundary and before chargeable calls. Model token quota, provider credits and this submission allowance are separate. Unknown token telemetry is not zero and not a stop reason. A media-budget blocker permits independent authorized coding work unless a global stop condition applies.

Before preparing or resuming a production asset, follow [asset sourcing and rights review](asset-sourcing.md). Prefer a suitable cleared existing asset. Clear rights for each provider input and intended output use before submitting a generation or edit. Record the evidence in the asset's provenance record.

## Design the asset before requesting it

1. Reuse existing suitable assets/jobs first. Create `.game/art-direction.md` and, for audio, `.game/audio-direction.md` from confirmed style, references, gameplay use and target hardware. Do not change previously agreed design.
2. For images specify silhouette, palette, composition, camera, lighting, output dimensions, transparency and exclusions. Use image.edit with real reference paths for consistency; keep distinctive character/prop features fixed across variations. Avoid baked highlights/shadows on texture maps unless deliberate. Verify tile seams, alpha edges and text at actual gameplay size.
3. For 3D first select an inspected concept/reference with clear silhouette and proportions. Define units, axes, pivot, intended dimensions, topology/texture budget, material channels, collision and rig needs. A single image cannot define the unseen back reliably: inspect a turntable and resolve ambiguity. Use Blender for cleanup, UV/material correction, LODs/colliders and export; validate Unity/Unreal/Godot imports using the selected engine workflow.
4. For audio define event, timing, duration, loop, variation, voice/language and mix role. Use speech only with an authorized voice; specify actual spoken text. Separate music, ambience, Foley, UI and dialogue. Avoid competing background music in SFX prompts. Plan variation and engine volume/attenuation, not just one repeated sample.
5. Write a recipe using `.harness-game/examples/media/`. Include `asset_id` (use a new revision for intentional regeneration), `phase`, provider/model/operation, prompt, local reference paths, params, direction-file path, observable acceptance criteria and license/source note. An external recipe also needs `external_tool`. For Tripo image generation the input image conditions the model; the recipe prompt is design context, not a text parameter sent with image-to-model.

## Execute and resume

```
python .harness-game/media_harness.py prepare .game/recipes/asset.json
python .harness-game/media_harness.py submit JOB_ID
python .harness-game/media_harness.py resume JOB_ID
python .harness-game/media_harness.py list
python .harness-game/media_harness.py show JOB_ID
```
`prepare` is offline, validates paths/options, hashes direction/reference files and returns a stable job ID. Identical recipes reuse their recorded job. `submit` reserves the phase allowance before networking; repeated submission never sends another paid request. References changed since preparation require a new prepared recipe. Prefer bounded batches; do not have multiple agents generate the same asset.

Tripo submit saves task ID immediately and returns without a long polling loop. `resume` queries it once and downloads on success. Between polls continue independent work; respect provider polling intervals. A network failure may mean a charge occurred: never blindly retry a paid POST. A process crash may leave `submitting` and a lock file. Verify the original process stopped before removing only that job's `.lock`; inspect the provider dashboard, then `attach JOB_ID --remote-id ACTUAL_ID` for a missing Tripo ID. Do not erase jobs or reset budgets to retry. Sync OpenAI/ElevenLabs APIs cannot be resumed by this adapter: reconcile dashboard/history and use `ingest` if output can be recovered, otherwise request a deliberate new attempt within authorized scope.

For `external`, submit reserves one operation and returns `awaiting_external`. Call the named tool once with the recorded recipe, immediately attach any task ID, then continue that remote task through its actual tool. Save output inside the project and run `ingest JOB_ID --file path/to/output.glb` (or supported image/audio file). Never mark native tools connected because the external job exists. Multi-call external workflows need separate recipes/reservations for each paid generation.

## Inspect, improve and integrate

Generated output remains `quality: pending`. Signature checks reject obvious wrong/empty payloads but do not decode media or prove quality. Inspect images at intended scale; inspect 3D turntable, wireframe/materials and engine scene; listen to audio and the game mix. Correct the highest-impact defect first. Use local edits for repairable issues, paid regeneration only for a stated defect and within the batch. Preserve source files; put edited derivatives and engine destinations in `.game/assets.md` with paths, settings and source job ID.

Export/import into the selected engine and capture the actual gameplay camera/mix. For textures confirm color space and packed channel conventions; for meshes verify scale, axis, pivot, normals, UVs, LOD and collisions; for audio confirm decode, compression, mono/stereo, looping, clipping and event timing. Compare performance to the agreed target. Save review JSON using `examples/media/review.example.json`, replacing job ID/hash, checks, inspector, engine build and capture paths. Then:
```
python .harness-game/media_harness.py review JOB_ID --evidence .game/reviews/asset.json
```
The ledger stores the evidence snapshot and hashes. It records observed review results; it is not an autonomous visual/audio judge. Any unavailable check stays pending. Mark accepted only when every criterion passes on genuine evidence. Batch subjective user review at the phase milestone; an intermediate generated asset or build is a progress update, not a reason to end continuous work. On handoff preserve `.game/media/`, recipes, direction, sources, derivatives and evidence with the project; keys stay separate. Read `list` and pending defects before generating again.
