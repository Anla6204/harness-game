# Media integration design references

The media-provider separation, media recipe, durable remote-task tracking and
asset-provenance workflow were informed by
[WhiteTowerAI/ohmygame](https://github.com/WhiteTowerAI/ohmygame), examined at
commit `af8e9830e58de5388bc457a0ce6abb42ff27a6db` on 2026-12-03.

Relevant upstream files:
- `src/daemon/media-generation.ts`
- `src/daemon/tripo-provider.ts`
- `src/daemon/elevenlabs-audio-provider.ts`
- `src/daemon/model3d.ts`
- `src/daemon/provider-images.ts`

Upstream distributes its code under Apache License 2.0; a copy is included at
`third_party/ohmygame/LICENSE`. Attribution: WhiteTowerAI and OhMyGame contributors.
No upstream NOTICE file was present in the examined repository tree.

Harness Game's Python adapters, SQLite ledger, tests, recipes and workflow are a
new implementation for standalone project-scoped use. They do not bundle or
launch OhMyGame's application, daemon, canvas, coding-agent runtime or game SDK.
The scope is deliberately smaller: direct image generation/editing, single-image
or text-to-3D, audio generation, and externally executed tool result ingestion.

Provider protocols were also checked against official documentation:
- https://developers.openai.com/api/reference/python/resources/images/methods/generate
- https://developers.openai.com/api/reference/python/resources/images/methods/edit
- https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard
- https://developers.tripo3d.ai/en/docs/quick-start
- https://developers.tripo3d.ai/en/docs/task-query
- https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert
- https://elevenlabs.io/docs/api-reference/music/compose

API/model access and terms remain provider-specific. No provider secrets, paid
calls, generated media or vendor application dependencies are shipped here.
