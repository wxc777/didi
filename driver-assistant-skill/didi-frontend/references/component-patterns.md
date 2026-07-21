# Component Patterns

## Buttons
- `.btn`: base inline-flex control, compact spacing, active scale feedback.
- `.btn-accent`: primary CTA (accent background, white text, elevated hover).
- `.btn-ghost`: secondary action (surface + border).
- `.btn-danger`: destructive action.

Rules:
- One primary action per section/page cluster.
- All buttons must define disabled state.
- Keep min touch height on mobile/coarse pointers.

## Cards
- `.card`: base container with surface, border, rounded corners, light shadow.
- `.card-hover`: clickable card with lift feedback.
- `.stat-card-*`: semantic metric variants.

Rules:
- Avoid nested cards unless information architecture truly requires it.
- Use `section-header` + `section-title` for card heads.

## Inputs
- `.input`: tokenized border/background/placeholder.
- Focus style must include accent ring and clear border change.

## Badges
- `.badge` + semantic variants (`add/update/delete/none/running/completed/failed`).
- Always pair color with text label; no color-only meaning.

## Overlays/Portals
- Use portal rendering for dialogs/dropdowns.
- Close behavior: outside click, scroll/resize (for anchored menus), and escape where applicable.

## Reusable UI Composition
- List/detail split view for dense workflows.
- Section-based card composition for long pages.
- Consistent empty/loading/error UI primitives.
