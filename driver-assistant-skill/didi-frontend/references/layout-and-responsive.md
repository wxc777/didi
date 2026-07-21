# Layout and Responsive

## Canonical Shell
- Sticky gradient header.
- Conditional system health banner.
- Centered main container (`max-w-1440` family).
- Footer with low visual weight.

## Common Layout Modes
- Split pane (left list / right detail) for workflows.
- Dense dashboard grid for KPI cards.
- Scrollable table regions with horizontal overflow support.

## Breakpoint Intent
- `sm`: typography/nav compaction behavior.
- `md`: grid expansion (e.g., stats 2 -> 4 columns).
- `lg`: split-pane and sticky side panels.

## Mobile Handling
- Maintain touch target floor.
- Prefer horizontal scroll to data truncation in tables.
- Use viewport-safe modal sizing.
- Reduce corner radius modestly on small screens.
