# Format Rationale (Industry Pattern)

This skill follows mainstream agent-skill authoring patterns:

1. **Short routing entry (`SKILL.md`)**
   - Keep top-level context small for better routing and lower token overhead.
   - Include only trigger conditions, workflow, constraints, and reference index.

2. **Progressive disclosure via `references/`**
   - Put detailed standards in modular documents loaded only when needed.
   - Prevent every invocation from paying full context cost.

3. **Single-responsibility sections**
   - Principles, tokens, components, motion, responsive, dataviz, quality gates, anti-patterns are separated.
   - Easier maintenance and targeted updates.

4. **Action-oriented workflow**
   - Explicit steps from context gathering to verification.
   - Clear boundaries and deliverable checks.

5. **Composable skill orchestration**
   - Built-in mapping to `/normalize`, `/animate`, `/optimize`, `/audit`, `/polish`, etc.
   - Supports deterministic skill chains for common tasks.
