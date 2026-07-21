# Data Visualization

## Library and Structure
- Recharts + `ResponsiveContainer` required.
- Tokenized grid/axis colors where possible.

## Semantic Mapping
- Action mapping: ADD=success, UPDATE=accent, DELETE=error, NONE=tertiary.
- Score mapping: excellent -> terrible using score token gradient.

## Tooltip/Legend Style
- Tokenized surface, border, and text.
- Compact numeric formatting and clear units.

## Interaction
- Support drill-down from charts to case detail.
- Keep chart controls discoverable (tabs, toggles, filters).

## Exceptions
- Hard-coded palette allowed only for justified analytical contrast.
- If hard-coded colors are used, verify dark-mode readability explicitly.
