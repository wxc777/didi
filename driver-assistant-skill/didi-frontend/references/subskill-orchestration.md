# Subskill Orchestration

## Skill Routing Matrix
- `/normalize`: token/pattern consistency
- `/animate`: motion and micro-interaction quality
- `/optimize`: performance bottlenecks
- `/adapt`: responsiveness and device adaptation
- `/audit`: technical quality scoring and findings
- `/polish`: final shipping pass
- `/typeset`: typography-focused improvements
- `/harden`: edge cases and resilience
- `/distill`: simplify noisy UI
- `/extract`: reusable components/tokens extraction
- `/clarify`: UX writing clarity
- `/arrange`: spatial rhythm and composition
- `/colorize`: strategic color improvements
- `/critique`: UX-centered review

## Recommended Pipelines
- New feature: base skill -> `/animate` -> `/polish`
- Refactor: `/normalize` -> `/distill` -> `/polish`
- Perf issue: `/optimize` -> `/audit`
- Release gate: `/audit` -> `/polish`
- Visual uplift: `/critique` -> (`/bolder` or `/colorize`) -> `/animate` -> `/polish`
