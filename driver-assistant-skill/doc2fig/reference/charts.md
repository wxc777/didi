# SVG Chart Recipes

All charts are hand-written inline SVG. No libraries. All colors via `var(--*)` tokens; alpha via `color-mix(in srgb, var(--x) N%, transparent)` so both themes work.

## Shared conventions

- **viewBox = design width**: each recipe's viewBox width is the width it was designed for. Use a recipe as-is only in a slot of similar width (±15%); for a wider/narrower slot, rebuild the coordinates at the slot's width (slot widths: half ≈620, main-of-rail ≈830, full ≈1380). NEVER stretch a small viewBox into a wide slot; the SVG text inflates and breaks the locked type scale. After placement, 1 SVG unit ≈ 1 rendered px must hold.
- **SVG text sizes**: ticks/micro 8–9.5, point labels 10–11, emphasized values 13, hero numerals 19–21. Nothing else.
- **Axes**: hide top and right edges (matplotlib "despined" look). Bottom/left axis `var(--ink)` 1.4–1.5px. Gridlines `var(--linelt)` 1px, sparse.
- **Reference lines**: zero/baseline = `var(--ink)` dashed, `stroke-opacity:.5`; thresholds = `var(--red)` dashed with a small anchored label ("ROI=1 breakeven").
- **Labels**: data values directly at the marks (`font-weight:700`, series color); axis labels `var(--ink3)` 9.5–10px. Inline `■` swatch legends beat legend boxes. In stacked bars label only segments >6%, in `var(--bg)` bold.
- **Sample sizes always inline**: `(n=1100)` next to the series or row it backs.
- **Verdict callout**: one italic Georgia annotation per chart at ~60% height ("A leads by 12.3%", "fit acceptable") — the narrative layer.
- **Alert glyph**: tiny-sample cells/bars get a bold `n=3!` so reviewers can't be ambushed.
- **Dual encoding**: when two series could be confused (grayscale, dark theme), differ by marker shape (○ vs □) or dash, not hue alone.
- **Number typography**: `class="tnum"` on the svg container's parent; hero numbers serif.

## slope · 2–3 timepoint metric jump

```html
<svg viewBox="0 0 560 210" style="width:100%;display:block">
  <g stroke="var(--linelt)" stroke-width="1"><line x1="80" y1="12" x2="80" y2="178"/><line x1="300" y1="12" x2="300" y2="178"/><line x1="500" y1="12" x2="500" y2="178"/></g>
  <g font-size="10" fill="var(--ink3)" text-anchor="middle"><text x="80" y="196">start</text><text x="300" y="196">mid</text><text x="500" y="196">now</text></g>
  <polyline points="80,84 300,43 500,38" fill="none" stroke="var(--navy)" stroke-width="2.6"/>
  <circle cx="80" cy="84" r="4" fill="var(--navy)"/><circle cx="300" cy="43" r="4" fill="var(--navy)"/>
  <circle cx="500" cy="38" r="4.5" fill="var(--bg)" stroke="var(--navy)" stroke-width="2.6"/><!-- current point hollow+larger -->
  <text x="64" y="80" font-size="11" font-weight="700" fill="var(--navy)" text-anchor="end">5.81</text>
  <text x="514" y="36" font-size="13" font-weight="800" fill="var(--navy)">8.35</text>
  <text x="180" y="50" font-size="9.5" fill="var(--navy)" transform="rotate(-10 180 50)">series +38.9%</text>
  <!-- second series: teal dashed stroke-dasharray="7 4"; annotate metric-definition switches with a gray note -->
</svg>
```

## multi-line · trend divergence with gap fill

For main+rail slot rebuild at viewBox ~830; for full-width slot at ~1380. Example below at 640 (half-column):

```html
<svg viewBox="0 0 640 268" style="width:100%;display:block">
  <g stroke="var(--linelt)" stroke-width="1"><line x1="56" y1="24" x2="616" y2="24"/><line x1="56" y1="132" x2="616" y2="132"/></g>
  <line x1="56" y1="240" x2="616" y2="240" stroke="var(--ink)" stroke-width="1.5"/>
  <g font-size="9.5" fill="var(--ink3)" text-anchor="end"><text x="48" y="28">100%</text><text x="48" y="136">50</text><text x="48" y="244">0</text></g>
  <!-- gap region first, then both lines -->
  <polygon points="56,29 196,34 336,47 616,55 616,210 336,191 196,189 56,102" fill="color-mix(in srgb,var(--red) 7%,transparent)"/>
  <polyline points="56,102 196,189 336,191 616,210" fill="none" stroke="var(--red)" stroke-width="2" stroke-dasharray="6 4"/>
  <polyline points="56,29 196,34 336,47 616,55" fill="none" stroke="var(--navy)" stroke-width="2.6"/>
  <!-- circle+value label per point; collapse point gets vertical dashed line + one-line attribution -->
  <line x1="196" y1="38" x2="196" y2="184" stroke="var(--red)" stroke-width="1" stroke-dasharray="3 3"/>
  <text x="208" y="120" font-size="10" fill="var(--red)">inflection cause</text>
  <text x="380" y="130" font-size="10" fill="var(--ink3)" font-style="italic">gap ≈ 70pt</text>
</svg>
```

Variants: **threshold/pacing** = add a `var(--red)` dashed target line with an anchored label, color the series segment that breaches it; **forecast fan** = beyond the last actual point, draw a `color-mix(in srgb,var(--navy) 10%,transparent)` polygon between the P10 and P90 paths with a dashed median line; **small-multiple** = N sparkline-sized SVGs in a grid for N entities (cities, cohorts). Recipe below.

## small-multiple · N-entity trend grid

Use when >3 series (e.g. 8 cities). One mini SVG per entity inside a CSS grid; share the y-axis scale across all panels for fair comparison. Hero entity (worst/best) gets accent stroke and tinted fill; the rest get navy. Each panel: entity name top-left, current value top-right, sparkline area, optional threshold line.

Coordinate math: viewBox is 200×60 per mini chart. Shared domain `[yMin,yMax]` across all entities. `y(v) = 55 − (v−yMin)/(yMax−yMin) × 45` (top=10, bottom=55, plot height=45). Threshold line at `y(target)`. Data points at `x = i/(N−1) × 200` where i=0..N−1.

```html
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px">
  <div class="panel" style="padding:6px 8px">
    <div style="display:flex;justify-content:space-between;align-items:baseline">
      <span style="font-size:10.5px;font-weight:700">City A</span>
      <span class="serif tnum" style="font-size:13px;color:var(--navy)">−4.2%</span></div>
    <svg viewBox="0 0 200 60" style="width:100%;display:block;margin-top:2px">
      <line x1="0" y1="30" x2="200" y2="30" stroke="var(--red)" stroke-width=".8" stroke-dasharray="3 3"/>
      <path d="M0,55 L0,44 L50,40 L100,28 L150,24 L200,32 L200,55 Z"
        fill="color-mix(in srgb,var(--navy) 10%,transparent)" stroke="var(--navy)" stroke-width="1.4"/>
    </svg>
    <div style="display:flex;justify-content:space-between;font-size:8.5px;color:var(--ink3)"><span>W1</span><span>W12</span></div>
  </div>
  <!-- hero cell: border-color:var(--acc), stroke/fill acc, name gets ★ -->
  <!-- repeat for N entities -->
</div>
```

## stacked-100 · composition bar (pure div)

```html
<div style="display:flex;height:24px;color:var(--bg);font-size:9.5px;font-weight:700;text-align:center;line-height:24px">
  <div style="width:55.2%;background:var(--navy);border-right:1px solid var(--bg)">cause A 55.2%</div>
  <div style="width:12.6%;background:var(--teal);border-right:1px solid var(--bg)">B 12.6</div>
  <div style="width:11.5%;background:var(--plum);border-right:1px solid var(--bg)">C 11.5</div>
  <div style="width:10.3%;background:var(--gold);border-right:1px solid var(--bg)">D 10.3</div>
  <div style="width:10.4%;background:var(--linelt);color:var(--ink2)">other</div>
</div>
```

1px `var(--bg)` borders between segments (the "white gap" habit). Label only segments >6%.

## hbar · small-multiple magnitude bars (pure div)

```html
<div class="tnum" style="font-size:10.5px">
  <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
    <span style="width:54px;text-align:right;color:var(--ink2)">object A</span>
    <div style="height:13px;width:117px;background:var(--plum)"></div><b>+1.08</b></div>
  <!-- width proportional to value -->
</div>
```

## sparkline · mini area curve

```html
<svg viewBox="0 0 200 44" style="width:100%;display:block">
  <path d="M0,40 L0,36 L40,34 L55,14 L185,12 L198,32 L200,40 Z"
    fill="color-mix(in srgb,var(--navy) 13%,transparent)" stroke="var(--navy)" stroke-width="1.4"/>
</svg>
<!-- shape semantics: twin peaks = rush hours, flat top = all-day, right slope = night. Draw the real distribution. -->
```

## kde-overlay · two distributions compared

```html
<svg viewBox="0 0 480 180" style="width:100%;display:block">
  <line x1="30" y1="150" x2="460" y2="150" stroke="var(--ink)" stroke-width="1.4"/>
  <path d="M30,150 C110,148 150,40 210,44 C270,48 320,140 460,148 L460,150 Z" fill="color-mix(in srgb,var(--navy) 12%,transparent)" stroke="var(--navy)" stroke-width="2"/>
  <path d="M30,150 C150,146 230,90 300,60 C360,38 420,120 460,144 L460,150 Z" fill="color-mix(in srgb,var(--gold) 12%,transparent)" stroke="var(--gold)" stroke-width="2" stroke-dasharray="7 4"/>
  <line x1="210" y1="44" x2="210" y2="150" stroke="var(--navy)" stroke-width="1" stroke-dasharray="3 3"/>
  <text x="216" y="58" font-size="9.5" fill="var(--navy)">med=4.2</text>
  <line x1="300" y1="60" x2="300" y2="150" stroke="var(--gold)" stroke-width="1" stroke-dasharray="3 3"/>
  <text x="306" y="74" font-size="9.5" fill="var(--gold)">med=6.8</text>
  <text x="380" y="30" font-size="9.5" fill="var(--ink2)">■ <tspan fill="var(--navy)">group A</tspan>  ■ <tspan fill="var(--gold)">group B (dashed)</tspan></text>
</svg>
```

## funnel · stacked trapezoids (complete 5-stage)

See archetypes C3 for composition rules. Build the SVG at viewBox ~830 for `main+rail` composition. Coordinate math: each layer has `top_y`, `top_left/right`, `bot_left/right`. Widths monotonically decrease; width floor ≈ 30% of top layer for the narrowest. Gap between layers = 6px for drop labels. Depth ramp: `var(--ink) → var(--navy) → var(--teal) → var(--gold) → var(--acc)`.

```html
<svg viewBox="0 0 830 360" style="width:100%;display:block">
  <!-- L1: full-width entry -->
  <polygon points="60,20 770,20 720,72 110,72" fill="var(--ink)"/>
  <text x="415" y="52" font-size="13" font-weight="700" fill="var(--bg)" text-anchor="middle">exposure 12.0M</text>
  <text x="815" y="90" font-size="10" fill="var(--ink2)" text-anchor="end">↓ 62%</text>
  <!-- L2 -->
  <polygon points="110,78 720,78 660,130 170,130" fill="var(--navy)"/>
  <text x="415" y="110" font-size="11" font-weight="700" fill="var(--bg)" text-anchor="middle">click 4.4M</text>
  <text x="815" y="148" font-size="10" fill="var(--ink2)" text-anchor="end">↓ 41%</text>
  <!-- L3 -->
  <polygon points="170,136 660,136 610,188 220,188" fill="var(--teal)"/>
  <text x="415" y="168" font-size="11" font-weight="700" fill="var(--bg)" text-anchor="middle">apply 2.6M</text>
  <text x="815" y="206" font-size="10" fill="var(--red)" font-weight="700" text-anchor="end">↓ 73% worst</text>
  <!-- L4 -->
  <polygon points="220,194 610,194 570,246 260,246" fill="var(--gold)"/>
  <text x="415" y="226" font-size="11" font-weight="700" fill="var(--bg)" text-anchor="middle">activate 700K</text>
  <text x="815" y="264" font-size="10" fill="var(--ink2)" text-anchor="end">↓ 26%</text>
  <!-- L5: terminal, accent -->
  <polygon points="260,252 570,252 540,304 290,304" fill="var(--acc)"/>
  <text x="415" y="284" font-size="13" font-weight="800" fill="var(--onacc)" text-anchor="middle">retain 520K</text>
  <!-- bottom axis labels -->
  <g font-size="9.5" fill="var(--ink3)" text-anchor="middle">
    <text x="415" y="328">overall conversion 4.3%</text></g>
  <text x="620" y="200" font-size="10" fill="var(--ink2)" font-style="italic" font-family="Georgia">apply→activate</text>
  <text x="620" y="214" font-size="10" fill="var(--ink2)" font-style="italic" font-family="Georgia">is the biggest leak</text>
</svg>
```

Side rail: one `.panel` per major drop, with cause + countermeasure. Place to the right of the SVG in composition (b).

## waterfall · additive decomposition

Coordinate math (axis at y=200, scale s px per unit): running total before factor i is `T`; a **gain** bar spans `y = 200−(T+gain)·s` to `200−T·s`; a **loss** bar spans `y = 200−T·s` to `200−(T−loss)·s`; the dashed connector leaves each bar at the **new** running-total height. Example below at 620 (half-column). For comp(c) right slot (~830), multiply all x-coordinates by 830/620 ≈ 1.34 and widen bars proportionally; y math stays the same.

Example: s=1.2, base 100, +27 → 127, −15 → 112.

```html
<svg viewBox="0 0 620 240" style="width:100%;display:block">
  <line x1="30" y1="200" x2="600" y2="200" stroke="var(--ink)" stroke-width="1.5"/>
  <rect x="60" y="80" width="70" height="120" fill="var(--ink)"/>
  <text x="95" y="70" font-size="11" font-weight="700" fill="var(--ink)" text-anchor="middle">base 100</text>
  <line x1="130" y1="80" x2="190" y2="80" stroke="var(--ink3)" stroke-dasharray="3 3"/>
  <rect x="190" y="48" width="70" height="32" fill="var(--teal)"/>   <!-- 100→127: top 200−127·1.2≈48 -->
  <text x="225" y="40" font-size="11" font-weight="700" fill="var(--teal)" text-anchor="middle">+27</text>
  <line x1="260" y1="48" x2="320" y2="48" stroke="var(--ink3)" stroke-dasharray="3 3"/>
  <rect x="320" y="48" width="70" height="18" fill="var(--red)"/>   <!-- 127→112: spans 48..66 -->
  <text x="355" y="40" font-size="11" font-weight="700" fill="var(--red)" text-anchor="middle">−15</text>
  <line x1="390" y1="66" x2="460" y2="66" stroke="var(--ink3)" stroke-dasharray="3 3"/>
  <rect x="460" y="66" width="70" height="134" fill="var(--acc)"/>  <!-- result 112: 112·1.2≈134 -->
  <text x="495" y="56" font-size="13" font-weight="800" fill="var(--acc)" text-anchor="middle">result 112</text>
  <g font-size="9.5" fill="var(--ink3)" text-anchor="middle"><text x="95" y="216">base</text><text x="225" y="216">factor A</text><text x="355" y="216">factor B</text><text x="495" y="216">result</text></g>
</svg>
```

## donut · one key share

```html
<svg viewBox="0 0 120 120" style="width:110px">
  <circle cx="60" cy="60" r="46" fill="none" stroke="var(--linelt)" stroke-width="14"/>
  <circle cx="60" cy="60" r="46" fill="none" stroke="var(--navy)" stroke-width="14"
    stroke-dasharray="211 289" transform="rotate(-90 60 60)"/>
  <!-- dash = circumference × share = 2π×46 ≈ 289 × 0.73 ≈ 211; gap ≥ 289−dash (any value ≥ remainder works) -->
  <text x="60" y="58" font-size="19" font-weight="800" text-anchor="middle" font-family="Georgia" fill="var(--ink)">73%</text>
  <text x="60" y="74" font-size="8.5" fill="var(--ink3)" text-anchor="middle">metric</text>
</svg>
```

## heat-cells · intensity grids (pure div, theme-safe)

Use the scaffold's `.hc` class: `background:color-mix(in srgb,var(--navy) var(--p,0%),var(--bg2))`. Set `--p` per cell as a **percentage literal** (`--p:85%`), computed from data. Cell text flips to `color:var(--bg)` when `--p`>50%. Negative/risk cells use an explicit red mix: `background:color-mix(in srgb,var(--red) 25%,var(--bg2));color:var(--red)`.

```html
<div style="display:grid;grid-template-columns:90px repeat(5,1fr);gap:2px;font-size:9.5px" class="tnum">
  <div style="padding:5px 8px;font-weight:700;color:var(--ink2)">object A</div>
  <div class="hc" style="--p:85%;text-align:center;padding:5px 0;font-weight:700;color:var(--bg)">9.1</div>
  <div class="hc" style="--p:35%;text-align:center;padding:5px 0">5.2</div>
  <div class="hc" style="--p:0%;text-align:center;padding:5px 0;background:color-mix(in srgb,var(--red) 25%,var(--bg2));color:var(--red);font-weight:700">2.1</div>
</div>
```

The 24h fingerprint, calendar (archetypes A4/D3) and the cohort retention triangle (rows=cohorts, cols=period N, `--p`=retention%, upper triangle blank) all reuse these cells.

## forest-ci · effect size rows with CI whiskers

Axis math: `domain=[min,max]` covering all CIs +10% padding; `scale=plotWidth/(max−min)`; `x(v)=plotLeft+(v−min)·scale`; ref at `x(0)`. Example below: domain [−0.20,0.70], plotLeft=160, W=300, scale=333; ref `x(0)=227`; row 1 est→377, lo→333, hi→420.

```html
<svg viewBox="0 0 620 250" style="width:100%;display:block" class="tnum">
  <line x1="227" y1="14" x2="227" y2="216" stroke="var(--ink)" stroke-width="1" stroke-dasharray="5 4" stroke-opacity=".5"/>
  <text x="227" y="232" font-size="9.5" fill="var(--ink3)" text-anchor="middle">0 (no effect)</text>
  <!-- row 1: significant, y step 34 -->
  <g transform="translate(0,34)">
    <text x="148" y="4" font-size="10.5" font-weight="700" fill="var(--ink)" text-anchor="end">peak-hour coupon</text>
    <line x1="333" y1="0" x2="420" y2="0" stroke="var(--navy)" stroke-width="2"/>
    <line x1="333" y1="-4" x2="333" y2="4" stroke="var(--navy)" stroke-width="2"/>
    <line x1="420" y1="-4" x2="420" y2="4" stroke="var(--navy)" stroke-width="2"/>
    <circle cx="377" cy="0" r="4.5" fill="var(--navy)"/>
    <text x="430" y="4" font-size="10" font-weight="700" fill="var(--navy)">+0.45*** (0.32–0.58)</text>
  </g>
  <!-- row 2: non-significant; CI crosses zero → ink3 -->
  <g transform="translate(0,68)">
    <text x="148" y="4" font-size="10.5" fill="var(--ink2)" text-anchor="end">weekend push</text>
    <line x1="190" y1="0" x2="277" y2="0" stroke="var(--ink3)" stroke-width="1.6"/>
    <line x1="190" y1="-4" x2="190" y2="4" stroke="var(--ink3)" stroke-width="1.6"/>
    <line x1="277" y1="-4" x2="277" y2="4" stroke="var(--ink3)" stroke-width="1.6"/>
    <circle cx="233" cy="0" r="4" fill="var(--ink3)"/>
    <text x="287" y="4" font-size="10" fill="var(--ink3)">+0.02 n.s. (−0.11–0.15)</text>
  </g>
  <!-- family separator: dotted line + hint "← layer A | layer B →" -->
</svg>
```

Sort rows by estimate. Negative effects use `var(--red)` marks left of the reference.

## dumbbell-delta · paired dots + signed gap

```html
<div style="display:grid;grid-template-columns:1.4fr 1fr;gap:0" class="tnum">
<svg viewBox="0 0 360 200" style="width:100%;display:block">
  <!-- per row y step 36: connector + two dual-encoded markers -->
  <g transform="translate(0,30)">
    <text x="88" y="4" font-size="10.5" fill="var(--ink2)" text-anchor="end">dimension A</text>
    <line x1="150" y1="0" x2="270" y2="0" stroke="var(--line)" stroke-width="1.6"/>
    <circle cx="150" cy="0" r="5" fill="var(--navy)"/>
    <rect x="265" y="-5" width="10" height="10" fill="var(--gold)"/>
    <text x="150" y="-10" font-size="10" fill="var(--navy)" text-anchor="middle">18.2</text>
    <text x="270" y="-10" font-size="10" fill="var(--gold)" text-anchor="middle">26.4</text>
  </g>
  <text x="200" y="190" font-size="9.5" fill="var(--ink2)">● <tspan fill="var(--navy)">group A</tspan>  ■ <tspan fill="var(--gold)">group B</tspan></text>
</svg>
<svg viewBox="0 0 240 200" style="width:100%;display:block">
  <line x1="60" y1="12" x2="60" y2="180" stroke="var(--ink)" stroke-width="1" stroke-dasharray="4 3" stroke-opacity=".5"/>
  <!-- same row order; signed bars anchored at zeroX=60, color = winning side.
       positive: rect x=60 width=Δ·scale; NEGATIVE: rect x=60−|Δ|·scale width=|Δ|·scale,
       label left of the bar with text-anchor="end" -->
  <g transform="translate(0,30)">
    <rect x="60" y="-7" width="82" height="14" fill="var(--gold)"/>
    <text x="148" y="4" font-size="10" font-weight="700" fill="var(--gold)">+8.2</text>
  </g>
  <g transform="translate(0,66)">
    <rect x="29" y="-7" width="31" height="14" fill="var(--navy)"/>
    <text x="24" y="4" font-size="10" font-weight="700" fill="var(--navy)" text-anchor="end">−3.1</text>
  </g>
  <text x="60" y="196" font-size="9.5" fill="var(--ink3)" text-anchor="middle">B − A</text>
</svg>
</div>
```

## lorenz-gini · concentration curve

The shaded region is the **gap between the equality diagonal and the curve** (that area IS the Gini): close the path along the diagonal back to the origin, not along the x-axis.

```html
<svg viewBox="0 0 300 300" style="width:300px;display:block">
  <line x1="40" y1="260" x2="270" y2="260" stroke="var(--ink)" stroke-width="1.4"/>
  <line x1="40" y1="260" x2="40" y2="30" stroke="var(--ink)" stroke-width="1.4"/>
  <line x1="40" y1="260" x2="270" y2="30" stroke="var(--ink3)" stroke-width="1.2" stroke-dasharray="5 4"/>
  <!-- gap fill: curve out, diagonal back -->
  <path d="M40,260 C120,258 200,240 240,180 C258,148 266,90 270,30 L40,260 Z"
    fill="color-mix(in srgb,var(--navy) 10%,transparent)" stroke="none"/>
  <path d="M40,260 C120,258 200,240 240,180 C258,148 266,90 270,30" fill="none" stroke="var(--navy)" stroke-width="2.4"/>
  <line x1="247" y1="160" x2="216" y2="120" stroke="var(--red)" stroke-width="1.2" stroke-dasharray="4 3"/>
  <text x="212" y="112" font-size="9.5" font-weight="700" fill="var(--red)" text-anchor="end">Top 10% → 62%</text>
  <text x="56" y="46" font-size="11" font-weight="800" fill="var(--ink)" font-family="Georgia">Gini 0.58</text>
  <text x="155" y="282" font-size="9.5" fill="var(--ink3)" text-anchor="middle">cumulative objects % →</text>
</svg>
```

Equality diagonal = "everyone equal" anchor; annotate what the curve's sag means in business terms in a side note.

## alluvial-ribbon · proportional flows

Layout math: ribbon width `w = flow/totalFlow × stackHeight`. Stack offsets: on the source side, a ribbon's y = source rect top + cumulative widths of that source's earlier ribbons + w/2; same on the destination side with the destination's cumulative. Sort each side's ribbons by destination order to minimize crossings. **Sanity check: per rect, Σ ribbon widths = rect height**. Keep ribbons ≥4px or merge into "other". All axes off.

Worked example (stackHeight 240, totalFlow 600, flows A→X 300 / A→Y 100 / B→X 200):

```html
<svg viewBox="0 0 640 300" style="width:100%;display:block">
  <!-- SOURCE rects (x=70, w=14) -->
  <rect x="70" y="30" width="14" height="160" fill="var(--ink3)"/>  <!-- A: 160 tall -->
  <text x="62" y="110" font-size="9.5" fill="var(--ink2)" text-anchor="end">source A (400)</text>
  <rect x="70" y="196" width="14" height="80" fill="var(--ink3)"/>  <!-- B: 80 tall -->
  <text x="62" y="236" font-size="9.5" fill="var(--ink2)" text-anchor="end">source B (200)</text>
  <!-- DEST rects (x=556, w=14) -->
  <rect x="556" y="30" width="14" height="200" fill="var(--navy)"/> <!-- X: 200 tall -->
  <text x="578" y="130" font-size="11" font-weight="700" fill="var(--navy)">category X (n=500)</text>
  <rect x="556" y="236" width="14" height="40" fill="var(--teal)"/>  <!-- Y: 40 tall -->
  <text x="578" y="260" font-size="11" font-weight="700" fill="var(--teal)">category Y (n=100)</text>
  <!-- RIBBONS: stroke-width = w; y = source top + cumulative + w/2 -->
  <!-- A→X: w120, source y = 30+0+60 = 90; dest y = 30+0+60 = 90 -->
  <path d="M84,90 C320,90 320,90 556,90" fill="none" stroke="color-mix(in srgb,var(--navy) 30%,transparent)" stroke-width="120"/>
  <!-- A→Y: w40, source y = 30+120+20 = 170; dest y = 236+0+20 = 256 -->
  <path d="M84,170 C320,170 320,256 556,256" fill="none" stroke="color-mix(in srgb,var(--teal) 30%,transparent)" stroke-width="40"/>
  <!-- B→X: w80, source y = 196+0+40 = 236; dest y = 30+120+40 = 190 -->
  <path d="M84,236 C320,236 320,190 556,190" fill="none" stroke="color-mix(in srgb,var(--navy) 30%,transparent)" stroke-width="80"/>
  <!-- ✓ Verify: A Σ=120+40=160 ✓; B Σ=80 ✓; X Σ=120+80=200 ✓; Y Σ=40 ✓ -->
</svg>
```

## violin-box · distribution row

```html
<svg viewBox="0 0 420 70" style="width:100%;display:block">
  <text x="60" y="40" font-size="10.5" fill="var(--ink2)" text-anchor="end">group A (n=380)</text>
  <!-- mirrored density around y=36 -->
  <path d="M80,36 C120,36 140,16 200,14 C280,12 330,30 400,34 L400,38 C330,42 280,60 200,58 C140,56 120,36 80,36 Z"
    fill="color-mix(in srgb,var(--teal) 22%,transparent)" stroke="var(--teal)" stroke-width="1.3"/>
  <rect x="170" y="28" width="90" height="16" fill="none" stroke="var(--ink)" stroke-width="1.2"/>
  <line x1="208" y1="28" x2="208" y2="44" stroke="var(--ink)" stroke-width="2"/>
  <g font-size="8" fill="var(--ink3)" text-anchor="middle">
    <text x="170" y="22">Q1 12m</text><text x="208" y="22" font-weight="700">M 18m</text><text x="260" y="22">Q3 31m</text></g>
</svg>
```

Stack one row per group; share the x scale; annotate the business meaning of long tails.

## scatter-hull · cluster territories

```html
<svg viewBox="0 0 620 360" style="width:100%;display:block">
  <line x1="50" y1="330" x2="600" y2="330" stroke="var(--ink)" stroke-width="1.4"/>
  <line x1="50" y1="330" x2="50" y2="20" stroke="var(--ink)" stroke-width="1.4"/>
  <!-- cluster A hull: dashed convex hull + tinted fill -->
  <polygon points="120,280 180,200 260,190 300,240 240,290"
    fill="color-mix(in srgb,var(--navy) 6%,transparent)" stroke="var(--navy)" stroke-width="1.3" stroke-dasharray="5 3"/>
  <!-- cluster A dots -->
  <circle cx="160" cy="250" r="3.5" fill="var(--navy)"/>
  <circle cx="200" cy="220" r="3.5" fill="var(--navy)"/>
  <circle cx="240" cy="240" r="3.5" fill="var(--navy)"/>
  <!-- centroid label chip -->
  <rect x="175" y="192" width="72" height="18" rx="9" fill="var(--bg)" stroke="var(--navy)" stroke-width="1"/>
  <text x="211" y="205" font-size="9.5" font-weight="700" fill="var(--navy)" text-anchor="middle">cluster A</text>
  <!-- hero cluster: accent hull -->
  <polygon points="380,120 430,80 520,90 540,160 480,200 400,180"
    fill="color-mix(in srgb,var(--acc) 8%,transparent)" stroke="var(--acc)" stroke-width="1.5" stroke-dasharray="5 3"/>
  <circle cx="440" cy="130" r="4" fill="var(--acc)"/>
  <circle cx="480" cy="150" r="4" fill="var(--acc)"/>
  <!-- noise: tiny gray × -->
  <text x="340" y="300" font-size="9" fill="var(--ink3)" text-anchor="middle">×</text>
  <g font-size="9.5" fill="var(--ink3)"><text x="325" y="348" text-anchor="middle">dim 1 →</text>
    <text x="38" y="175" text-anchor="middle" transform="rotate(-90 38 175)">↑ dim 2</text></g>
</svg>
```

Hero cluster gets accent + larger dots; non-hero clusters get navy/teal/gold. Noise points `×` in `var(--ink3)`. Convex hull: compute the outermost polygon from cluster point coordinates; add 8-12px padding around the extremes. Label chips (`fill="var(--bg)" stroke="var(--line)"` rounded bbox at centroid) lift clarity.

## gauge · decision gate in flows

```html
<div style="width:64px;height:36px;border:1.5px solid var(--ink);display:flex;align-items:center;justify-content:center;font-size:9px;font-weight:700;text-align:center;flex-shrink:0;background:var(--bg)">condition<br>holds?</div>
<!-- branches: two flex rows prefixed <span style="font-size:9px;color:var(--ok);font-weight:700">Y</span> / red "N" -->
```
