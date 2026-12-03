# Visual quality

## Define the target

Record the style, reference images and what to extract from each, player camera, lighting, palette, shape language, target device and performance budget in .game/art-direction.md. Define how detail varies by screen size and gameplay importance. For realism prioritize believable proportions, materials and wear. For stylized art prioritize silhouettes and a consistent palette. For pixel art pin pixel density, palette, scaling and animation cadence. Agree with the user when a major stylistic decision is missing.

## Prove the pipeline with one representative scene

For generated assets, follow [media providers](media-providers.md). Build a shared reference pack, generate a small set of concepts within the approved batch, inspect candidates and select one before creating 3D. Pass actual reference files to an image-edit/image-to-3D operation; text that merely mentions a file is not conditioning. Keep source art, cleanup derivatives and engine-ready variants separate. A higher polygon count or larger texture does not prove better fidelity.

Choose a scene with the main subject, supporting props, lighting and gameplay camera. Select source per asset: existing licensed assets, purpose-made models, generated assets with cleanup, or procedural geometry suited to repeated structures. Check rights and follow existing spending authorization. Prefer editable sources and record scale, axes, pivots, materials, textures, animation, collider and import settings where relevant. Mark prototype placeholders explicitly.

Inspect the first result visually at gameplay distance and close up. In 3D compare source render and engine capture to locate geometry, material or lighting problems. In 2D check final in-engine pixel scale, edges, layering, readability and animation. Correct the highest-impact defects and capture again. Reuse the verified settings for assets of the same class. While visual evidence is pending, continue independent work within the phase.

## Judge evidence before marking visual acceptance

For each featured asset or scene, record capture paths, viewpoint, build, results and remaining defects in .game/evidence.md. Evaluate silhouette and proportions, materials and lighting or sprite rendering, style consistency, detail at player distance, and readability during play. Compare actual performance measurements against the target budget when measurement is possible. For each relevant criterion record pass, fail or pending and a concrete observation. A successful export or build verifies technical progress only. If the client cannot inspect images, save available captures and keep visual checks pending. Never infer visual quality from metadata.

Use this loop after each meaningful visual change. Batch subjective player feedback at the agreed phase review. Deliver representative engine images, a playable artifact when available and the remaining visual issues. On handoff, start from the art direction, latest captures and defect list.

