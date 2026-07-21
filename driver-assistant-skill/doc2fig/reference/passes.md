# Five Refinement Passes

Run after the deck renders, in this exact order. Each pass is one full sweep over all figures. Do not skip passes even if the deck "looks fine" — first builds reliably suffer size wobble and boxy rigidity.

## Pass 1 · normalize (consistency)

Audit every text element against the locked type scale; snap outliers. All KPI tiles equal height; all panel titles same size; all hero stats same size; one `.lbl` style everywhere. Check SVG effective text sizes after scaling (viewBox ≈ rendered px). Verify color roles: navy=primary, teal=secondary, gold=tertiary, plum=quaternary, red=negative, ok=positive outcome text only, accent=spotlight only.

## Pass 2 · optimize (fit & density)

Each slide fits one screen with zero clipping. No dead whitespace >80px; no column ending far shorter than its neighbor. No text overflow, wrap-truncation, or label collisions in SVG (mentally compute `x + chars×fontsize` against the viewBox). Funnel/bar extremes still readable.

## Pass 3 · delight (anti-rigidity)

Every figure contains at least one *graphic moment*: a chart, flow, hull, ribbon, or curve — not just bordered boxes. Where >4 sibling boxes look identical, restructure: promote one to hero, vary widths, or replace with a chart. Ghost word, dot grid and corner ticks present. Add one clever annotation per data figure (verdict italic, alert glyph, skip-arrow, delta brace).

## Pass 4 · polish (micro-detail)

Spacing rhythm on a 4px base; aligned edges across panels; consistent dash semantics (dashed=planned/reference, solid=actual); arrows consistent; `tabular-nums` on all number columns; CJK/Latin spacing rule respected; corner ticks not overlapped.

## Pass 5 · audit (screenshot gate)

Screenshot **every figure in light theme AND dark theme**. Light is the deliverable; dark must be fully legible.

### Screenshot procedure

```bash
cd <figures dir> && python3 -m http.server 8742 &
```

Open `http://localhost:8742/<file>.html`. Inject zoom: `document.body.style.zoom=(window.innerWidth/1530).toFixed(3)`, then screenshot. Switch tabs with `go(N)`; toggle theme with `toggleTheme()`. After edits, bust cache with `?v=N`.

### Quality gate per figure

```
- [ ] Whole slide visible in one screen (verdict strip and footer included)
- [ ] Light theme: pure token background; dark theme: all text legible, fills flipped
- [ ] 5-second test: claim readable without small text
- [ ] Hero is the visual focus; no equal-weight tiling
- [ ] No overflow, no truncated wraps, no occluded numbers, no SVG label collisions
- [ ] At least one weak/red data point visible somewhere in the deck
- [ ] No CJK-Latin spaces, no em dashes, no numerals in ghost words
```

Score each figure 0–10 on: 5-second readability, hierarchy, credibility. Any figure <8 gets fixed and re-screenshotted. Report scores in the final summary.

When done, tell the user: screenshot in light theme with browser window ≥1500px wide; each tab is one ~16:9 landscape figure.
