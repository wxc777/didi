# Hard Rules

Follow while building; re-check during each refinement pass.

## Layout

1. **Token-only colors**: everything inside `.slide` (including inline SVG) references `var(--*)` exclusively; alpha via `color-mix(in srgb, var(--x) N%, transparent)`. Never hardcode hex inside slides. Both themes must stay legible. Exception: the tab bar is deck chrome and may keep its hardcoded whites.
2. **Zero page-number leakage**: no "FIG 0X", no "page N", no today's date; tabs are short names without numbers; ghost watermark is a thematic English word, never a numeral.
3. **One screen**: slide is 1460px wide; `.bd` content ≤520px tall, whole slide ≤650px. When over budget, cut content rather than shrink fonts.
4. **One hero per figure**: exactly one visually heaviest element (2px primary border + offset shadow). Demote the rest (1px borders, `opacity:.75`, gray family). Never tile N equal boxes.
5. **Accent orange ≤3 semantic spotlight** uses per figure: the verdict number, the current node, the single hottest path. Structural chrome (`.lbl::before`, `.kick .fig`, verdict `<b>`, `.rule::after`, roadmap phase tint, chevron final stage) does not count — it is slide frame, not data story.
6. **Locked type scale**. HTML: 8.5–9 micro (dense chips only: chevron `<small>`, `.nd span`, `.badge`, `.bar`, gauge, calendar headers) / 9.5 labels / 10 notes / 10.5–11.5 body / 13 panel titles / 19 serif stats / 21 slide title. SVG: 8–9.5 ticks / 10–11 labels / 13 emphasis / 19–21 hero. No other sizes. Same role = same size in every figure.

## Copy

7. Figure copy follows the source document's language. For Chinese: no space between CJK and Latin/digits, no em dashes, no exclamation marks, no hype adjectives.
8. **Phrase-level text only**: node labels ≤8 CJK chars (≤3 EN words), subtitles ≤14 chars, verdict strip one sentence. Never paste prose.
9. **Completed states only**: no "9+1 tables" intermediate narration. Growing quantities described qualitatively, never pinned to a count.
10. **Credibility engineering**: never show all-90%+ numbers; keep at least one weak spot in `--red`. Sample sizes inline (`n=...`) next to the claim.
11. **Business-owner perspective**: kick states the business position, verdict strip states one-line conclusion with a number. Assume the reader funds or defunds the team.

## Graphics

12. Any process of 3+ steps → chevron / swimlane / SVG flow. Never an ordered list.
13. Any comparison → cards or hero-row table. Never two prose blocks side by side.
14. **SVG viewBox = rendered width** (1 SVG unit ≈ 1 px): full-width ~1380, main-of-rail ~830, half-column ~620. Never stretch a small viewBox into a wide slot.
15. **Same color = same meaning** across the deck. Dual-encode series (marker shape + hue) for dark theme and grayscale survival.
16. **Verdict callouts**: short italic Georgia annotations inside charts ("model A leads by 12%") give the narrative layer on top of raw marks.

## Color roles

| Token | Role | Constraint |
|---|---|---|
| `--navy` | Primary structure | |
| `--teal` | Secondary structure, held gates | |
| `--gold` | Tertiary | |
| `--plum` | Quaternary | |
| `--red` | Negative / risk | |
| `--ok` | Positive outcome text only (after-values, ✓, conversion gains) | Never for structural elements |
| `--acc` | Spotlight only (≤3 semantic uses) | Chrome uses exempt |
