# Principles

## Product Personality
- Clean, efficient, and design-aware.
- Professional tooling + warm visual tone.
- Data-complete, never misleading by omission.

## Five Core Principles

### 1) Data First, With Breathing Space
- Show complete data; do not silently truncate.
- Mark missing values explicitly (`--`, clear empty messaging).
- Use hierarchy so key metrics are immediately visible.
- Prefer progressive disclosure for detail density.
- Favor scroll over illegible compression.

### 2) Consistency As Professionalism
- Same pattern => same component/token.
- Reuse shared classes (`card`, `btn-*`, `badge-*`, `section-*`).
- Keep semantic color mapping stable across pages.
- Keep typography hierarchy stable across modules.

### 3) Dual Theme As First-Class Constraint
- All colors via CSS variables.
- Full light/dark token sets (`:root` + `html.dark`).
- Dark mode is tuned, not simple inversion.

### 4) Progressive Disclosure
- Use accordion/tab/split-pane patterns.
- Show overview first, drill-down on demand.
- Avoid forcing users to parse everything at once.

### 5) Tooling Feel + Human Warmth
- Internal tools should still feel intentional.
- Accent-led visual identity (orange family), subtle gradients.
- Empty/error states must be informative and calm.
