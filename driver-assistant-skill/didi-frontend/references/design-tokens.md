# Design Tokens

## Core Token Model

### Background Layers
- `--bg`
- `--bg-secondary`
- `--bg-tertiary`
- `--surface`
- `--surface-hover`

### Borders
- `--border`
- `--border-light`

### Accent System
- `--accent`
- `--accent-hover`
- `--accent-secondary`
- `--accent-tertiary`
- `--accent-bg`
- `--accent-ring`

### Text System
- `--text`
- `--text-secondary`
- `--text-tertiary`

### Semantic Colors
- `--success`, `--success-bg`
- `--warning`, `--warning-bg`
- `--error`, `--error-bg`
- `--info`, `--info-bg`

### Data/Chart Colors
- `--chart-grid`, `--chart-tick`
- `--chart-indigo`, `--chart-purple`
- `--score-excellent`, `--score-good`, `--score-fair`, `--score-poor`, `--score-terrible`

### Shape/Depth
- `--radius` (card-level)
- `--radius-sm` (control-level)
- `--shadow-sm`, `--shadow`, `--shadow-lg`, `--shadow-xl`
- `--glow`

## Tailwind Mapping
Map tokens in `tailwind.config.*` via `var(--token)` so utility classes and theme remain aligned.

Required extensions:
- colors: accent/surface/border/text/semantic
- borderRadius: card/sm
- boxShadow: card tiers/glow
- fontFamily.sans for Chinese-friendly system stack

## Token Rules
- Prefer tokenized values over hard-coded colors.
- Keep light/dark parity when adding tokens.
- Add semantic tokens before adding one-off UI colors.
