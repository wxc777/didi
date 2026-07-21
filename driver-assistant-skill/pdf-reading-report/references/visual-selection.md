# Visual Selection

Always review parser output before importing figures into `report/main.tex`.

## Selection Criteria

Prefer visuals that are:

1. **Directly tied** to the report's analytical claim
2. **Legible** at report scale (typically `\textwidth` or smaller)
3. **Non-redundant** with custom TikZ/diagrams already in the report

Reject visuals that are:

- decorative examples with no analytical payload
- unreadable after crop (wrong region, heavy compression)
- duplicating a point already made in prose or another figure

## Per-Document Review Process

1. List all items in `extracted_items` with `kind`, `number`, `caption`, `path`.
2. Open each `path` image at 100% zoom.
3. Record decisions in `{slug}_analysis.json` → `key_figures[]` with `use_in_report` and `reason`.
4. Only `\includegraphics` items marked `use_in_report: true`.

## Layout in LaTeX

- Do not apply one width ratio to all figures mechanically.
- Dense multi-panel plots: often need full `\textwidth` or `figure*` spanning.
- Simple two-panel contrasts: may work at `0.75\textwidth`.
- Always write a caption explaining **why** the figure appears in **this** report, not just repeat the source caption.

## Custom Diagrams vs Parser Crops

| Use parser crop when | Use TikZ/pgfplots when |
|---|---|
| Source figure is the evidence | Explaining a definition or pipeline |
| Numeric/plot content must stay faithful | Synthesizing comparison across docs |
| Crop quality is good | No reliable crop exists |

## Anti-Patterns

- Including every extracted figure for completeness
- Using screenshots when a vector crop exists
- Fabricating illustrative data because the paper's plot is hard to crop
- Same `\includegraphics[width=0.8\textwidth]` for every figure regardless of density
