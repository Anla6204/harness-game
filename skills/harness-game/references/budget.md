# Token and quota budget

Check at task/asset boundaries and before long or chargeable operations. Inspect only actual runtime/client telemetry available to this agent. Distinguish model context capacity, account usage quota and per-run spending budget. Record source, measurement time, metric, remaining percentage and reset time if supplied in .game/status.md. Prefer structured counters or a documented usage API. Never expose authentication tokens.

When used and limit are reported for the same metric and window, calculate remaining percentage as 100 * (limit - used) / limit, clamped to 0..100. A token limit alone cannot establish remaining quota. Model self-estimation, conversation length, CLI success or a guessed context size cannot provide a measured percentage.

If any applicable measured token/quota metric is strictly below 5%, stop scheduling further work immediately. Save completed and partial work, current task, pending asset job IDs, exact next step, build/test evidence, approved decisions and the measured budget in the checkpoint. Finish only the minimal handoff writes needed to preserve state. Tell the user why execution paused, offer the available intermediate build for review, and wait for user direction. Do not automatically start another provider. Exactly 5% does not trigger this rule.

If the client has no remaining-budget telemetry, set budget status to unknown with the reason. Explain this limitation once. Continue authorized work with checkpointing at every task/asset; never claim the 5% trigger is being enforced. If a usage-limit error is observed, preserve recoverable state and pause for user direction. Under a read-only client, provide the handoff summary in chat and label it unsaved.

A running model request may exhaust quota between checkpoints. These instructions are a best-effort agent procedure; hard automatic cutoff requires a runner/client adapter with observable usage and scheduling control.
