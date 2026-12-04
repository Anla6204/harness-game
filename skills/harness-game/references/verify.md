# Verification

Read acceptance criteria before evaluating. Build and launch the actual target when available. Test controls, progression, failure/retry, save/load and platform-specific input relevant to the task. Record commands, tool responses, screenshots or replay paths in `.game/evidence.md`.

Distinguish compilation, launch, gameplay and human feedback. Mark unexecuted checks as pending with the missing dependency. Do not infer a pass from generated code or an agent's exit code. Feed reproducible failures into the task list and retest after fixes. Invite user feedback on feel, pacing and aesthetics using a runnable build or actual recorded evidence.

Evaluate separate acceptance categories for functional rules, engine compile/build, actual runtime interactions, visual/style target and performance on the target platform. Report pass/fail/pending with evidence for each relevant category. Unit tests alone cannot mark a playable slice verified. After user feedback, reopen the relevant task, update reproduction steps and rerun affected checks. Delivery includes artifact path, engine version, launch recipe, known gaps and next task.

Collect intermediate validation evidence and proceed with other ready tasks within the phase. Consolidate manual playtesting and subjective review at the agreed phase milestone. Apply budget.md early-stop policy at every completed task/asset.

Apply [visual quality](visual-quality.md) to visually changed assets and scenes. Track engine captures and visual acceptance separately from successful import or build.

For generated media, record a ledger review using the exact source hash and evidence from the actual engine/build. For sound listen to the exported file and in-game mix, including loop seams, clipping, loudness, dialogue intelligibility and gameplay timing. If inspection/listening is unavailable, keep relevant criteria pending and continue independent phase tasks. Provider metadata or file signatures alone cannot pass a quality review.

For Unity model/prefab imports, use the optional Editor checker and JSON policy supplied in `.harness-game/unity/`. Follow `.harness-game/docs/unity-asset-checks.md` to collect measurements for that exact import. Attach the report as task evidence. Runtime frame time, visual fidelity and play feel still require their own captures or measurements.

For each changed asset, verify that its provenance record covers the exact files and intended release or handoff. Check the remaining rights conditions and attribution separately from technical and visual checks. Follow [asset sourcing and rights review](asset-sourcing.md) for remediation before replacing the asset.
