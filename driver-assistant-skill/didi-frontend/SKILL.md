---
name: didi-frontend
description: Didi-style frontend operating system. Data-dense yet breathable UI, token-driven dual-theme design, progressive disclosure, and benchmark-grade visualization. Use for building, refactoring, auditing, and polishing frontend work.
---

High-signal, low-context frontend execution skill.

This entry stays intentionally short and routes deep standards to `references/` (progressive disclosure).

## When To Use

Use this skill when the user asks to:
- build or refactor frontend pages/components
- improve UI consistency, interaction quality, or responsiveness
- optimize frontend performance
- implement dashboards/charts
- run pre-release quality checks
- invoke `/didi-frontend` or `/df`

## Do / Don't (High-Priority Routing Rules)

### Do
- Gather context first: audience, scenario, quality target (MVP or Flagship).
- Align information architecture first: overview first, detail via progressive disclosure.
- Use tokens for visual values: colors, radius, shadows, borders, chart semantics.
- Complete state coverage before calling done: loading, empty, error, success, disabled, focus.
- Provide verification evidence: build/check results and key validation points.

### Don't
- Do not hard-code accent or semantic colors (chart exceptions must be justified).
- Do not flatten all details into one screen.
- Do not default to heavy UI libraries.
- Do not ship visual-only changes without state handling.
- Do not use bounce/elastic easing or decorative motion without purpose.

## Best Invocation Patterns

### Single-Skill Invocation (Default)
Provide these four fields in the request:
- Goal: what to change
- Constraints: what must be preserved
- Quality level: MVP or Flagship
- Acceptance: 3 verifiable criteria

Template:
```text
/didi-frontend
Goal: <page/component/module>
Constraints: <must-keep design/technical constraints>
Quality: <MVP|Flagship>
Acceptance: <3 verifiable criteria>
```

### Recommended Skill Chains
- New feature: `/didi-frontend -> /animate -> /polish`
- Consistency cleanup: `/normalize -> /didi-frontend -> /polish`
- Performance track: `/didi-frontend -> /optimize -> /audit`
- Pre-release: `/didi-frontend -> /audit -> /polish`

### Output Contract (Higher Stability)
Append this to the request:
- “Provide a 3-5 step change plan before implementation.”
- “After implementation, report: what changed / why / how verified.”

## Context Protocol (Mandatory)

Before implementation, gather context in this order:
1. Check current instruction context for an existing design brief.
2. Read project `.impeccable.md` if present.
3. Scan `package.json`, `tailwind.config.*`, global styles, and routing entry.
4. Ask only for missing context: audience, use case, tone, quality bar.

Never infer product intent solely from code.

## Core Identity

Preserve these traits:
- Data-first, no silent truncation, clear hierarchy.
- Dense information with breathing rhythm.
- Strict consistency through tokens and reusable components.
- Light and dark themes as first-class citizens.
- Progressive disclosure over UI overload.
- Professional tooling feel with warm visual details.

## Execution Workflow

1. Scope: define boundaries and quality target.
2. Structure: choose layout and disclosure pattern.
3. Tokens: map colors/radius/shadows/typography to variables.
4. Build: implement with reusable patterns, avoid one-off UI.
5. Motion: add purposeful feedback/transition, honor reduced motion.
6. Responsive: verify mobile/tablet/desktop.
7. Theme: verify parity in light and dark modes.
8. States: ensure complete non-happy-path handling.
9. Quality gate: run checklist and lints before completion.

## Hard Constraints

- No heavy UI kit by default (prefer lightweight custom components).
- No CSS-in-JS by default for this style system.
- No uncontrolled hard-coded colors in JSX (except justified chart palettes).
- No nested-card visual noise.
- No bounce/elastic easing.
- No modal overuse when inline disclosure works better.
- No incomplete state model.

## Reference Map

All detailed standards are modularized here:
- `references/principles.md`
- `references/tech-stack-and-architecture.md`
- `references/design-tokens.md`
- `references/component-patterns.md`
- `references/motion-and-interaction.md`
- `references/layout-and-responsive.md`
- `references/typography-and-voice.md`
- `references/dataviz.md`
- `references/state-and-error-model.md`
- `references/subskill-orchestration.md`
- `references/quality-gates.md`
- `references/anti-patterns.md`
- `references/format-rationale.md`

## Output Style

When executing with this skill:
- be specific and implementation-first
- explain rationale briefly
- keep style choices token-consistent
- report verified outcomes, not only edits
