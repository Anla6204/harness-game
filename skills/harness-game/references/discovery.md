# Discovery

Read the current brief and decisions first. Ask up to three consequential questions per turn. Cover audience, target platform, emotional goal, core loop, controls, visual style, scope and available resources. Offer concrete options with implications when the user is unsure.

Develop one small playable experience with the user. Explain what the player sees, does, receives and does next. Surface contradictions and separate assumptions from confirmed choices. Avoid repeating questions already answered in project state.

Save `.game/design.md` with vision, core loop, approved scope, proposals, open questions and acceptance criteria. Record confirmed choices through the decision command. Continue independent design work while answers are pending. Before implementing a major unresolved choice, obtain the missing decision.

## Interactive questions

For each unresolved design decision, inspect the tools available in the current session. Prefer the native structured user-input tool (such as request_user_input, request_user_input_async, or the client's equivalent) when available and permitted in the active mode. Follow its actual schema. Present one focused question with two or three concrete choices and a short tradeoff for each. Put the recommended choice first and allow a custom response when the tool supports it.

Wait for the user's submitted answer before treating a choice as approved. A preselected option is not approval. Continue only independent work while an asynchronous question is pending. After the answer, summarize the decision briefly, persist it, and ask the next consequential question. Do not re-ask decisions the user already explicitly approved.

If the input tool is unavailable or restricted to a different mode, explain that once and ask the same concise numbered choices in chat. Do not invent tool calls, simulate a popup in Markdown, or claim the skill can enable UI capabilities. Do not switch modes without the user's direction. Use ordinary chat for explanations and confirmed-decision summaries.
