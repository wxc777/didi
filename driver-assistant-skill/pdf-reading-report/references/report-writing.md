# Report Writing Guidelines

Default language: **Simplified Chinese**. Adapt when the user specifies English or bilingual output.

## Structure Templates

### Single document

1. Opening paragraph — state what the document is and why it matters
2. Themed sections (method / evidence / limits / takeaway — adapt to doc type)
3. Brief closing — one integrated paragraph, no forced `结论` heading unless requested

### Two-document comparison

1. Opening — why these documents belong together
2. `一、{Doc A title or short name}`
3. `二、{Doc B title or short name}`
4. `三、总结` — synthesis, applicability, limits (merge comparison + takeaway)

### Three or more documents

Group by theme rather than rigid `一、二、三、四` per doc if that improves flow. Keep a explicit comparison section before the closing.

## Prose Rules

- Write in **full paragraphs**, not bullet-stitched abstracts.
- Explain **why** a method or claim matters, not only **what** happened.
- Keep original-language titles, names, and venue strings unless translation is requested.
- Natural first-person judgment is fine when the user's samples use it (`我认为`, `在我看来`).
- Prefer hedging over AI-declarative tone: `最大的区别或许在于` over `区别很清楚`.
- Avoid parallel couplets and pithy aphorism closers at section ends.

## Anti-AI-Voice Checklist

Hard rules learned from revision rounds:

1. **No rhetorical flourishes** — delete dramatic reveals (`真正用力的地方在后面`, `先让数据说话`).
2. **No meta framing** — don't tell the reader how to read the document; state limits directly.
3. **No method-shorthand jargon** — avoid coined labels like `Garg式校准`; refer normally.
4. **Parenthetical examples** over standalone climactic one-liners.
5. **Plain titles** — descriptive, not formulaic metaphors (`从X到Y`).
6. **No fabricated visuals** — if data isn't in the source, don't draw a fake chart. Concept diagrams for definitions are OK.

## Citations

- Default final deliverable: **no in-text citations**, no `\printbibliography`.
- Keep DOI / metadata in analysis JSON or `refs.bib` for drafting.
- Add `\parencite` only when the user explicitly requests a cited version.

## Title Block

Ask the user or infer from context. Do **not** hard-code course name, student ID, or assignment index unless provided.

Minimal template:

```latex
\title{Report Title}
\author{}
\date{}
```

Custom title blocks (course, org, author line) go in the preamble when the user supplies them.

## LaTeX Conventions

- `ctex` + `xelatex`
- `\usepackage{graphicx}` for parser crops; `tikz` / `pgfplots` for custom diagrams
- Stable relative paths from `report/main.tex` to `../analysis/images_*/*.png`
- `\figfontsize` / caption setup as needed for dense figure pages
