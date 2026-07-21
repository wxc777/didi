# Quality Gates

Run this before final completion.

## 1) Visual Consistency
- Colors are tokenized (except justified chart exceptions).
- Radius/shadow tiers use system tokens.
- Spacing follows scale; no random spacing values.

## 2) Theme Parity
- Light/dark both readable.
- Accent and semantic states visible in both themes.
- No low-contrast regressions after theme switch.

## 3) Responsive Integrity
- No horizontal overflow on core views.
- Touch targets are usable on coarse pointers.
- Tables and dialogs degrade gracefully on smaller viewports.

## 4) Interaction Completeness
- Hover/active/disabled/focus states present where applicable.
- Async interactions have loading feedback.
- Empty and error states are explicit.

## 5) Motion Quality
- Purposeful transitions only.
- No bounce/elastic easing.
- Reduced-motion behavior respected.

## 6) Code Quality
- No debug logs/commented dead code.
- Type safety preserved.
- Reusable patterns preferred over one-off styling.

## 7) Verification
- Run lints/tests/build where available.
- Report verified outcomes, not only code changes.
