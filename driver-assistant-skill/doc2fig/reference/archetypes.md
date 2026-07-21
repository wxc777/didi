# Archetype Recipe Library

Each archetype: when to use → skeleton → recipe code. Recipes drop into the slide shell's `.bd`; class names come from `scaffold.html`. All text in recipes is placeholder; replace with real document data. All colors are `var(--*)` tokens; alpha via `color-mix`.

Discipline: pick **one** primary archetype per figure, plus at most one companion (e.g. "swimlane + verdict strip"). Hero elements get the heavy border (2px primary color) + `box-shadow:0 2px 0 var(--navy)`; demoted elements get `opacity:.75` or single-line borders.

## Slide assembly contract

Height budget inside the 1460px slide: header ≈105px, rule 15px, `.bd` ≤520px (includes the verdict strip ≈38px), footer ≈32px; total ≤650px. Three canonical `.bd` compositions; pick one per figure:

```html
<!-- (a) full-width: one dominant graphic + verdict strip. For A1, C1, C4, D1, D2 -->
<div> ...one archetype... </div>

<!-- (b) main+rail: graphic carries the claim, rail carries attribution/actions. For C3, B3, E2, E6 -->
<div style="display:grid;grid-template-columns:1.5fr 1fr;gap:24px;align-items:start">
  <div><!-- chart, viewBox ~830 units wide --></div>
  <div><div class="lbl">ATTRIBUTION</div><!-- 2-4 .panel cards --></div>
</div>

<!-- (c) split halves: two coordinated views (overview | detail, before | after). For E1+F2, E5, A4 -->
<div style="display:grid;grid-template-columns:1fr 1.35fr;gap:24px;align-items:start">
  <div><!-- left view, viewBox ~600 units --></div>
  <div><!-- right view, viewBox ~830 units --></div>
</div>
```

The verdict `.strip` always closes `.bd`. Side rails and companions are where attribution, countermeasures and portfolio actions live; the main graphic stays clean.

---

## A1 layer-stack · layered architecture

Use: system tiers, memory/storage levels, platform architecture. The point is **unequal layers**: the battleground layer is enlarged and centered, foundation layers compressed and dimmed.

```html
<!-- One row per layer: color tag | content | consumption. Hero layer gets heavy border+shadow; weak layers opacity:.75 -->
<div style="display:grid;grid-template-columns:150px 1fr 230px;border:2px solid var(--navy);box-shadow:0 2px 0 var(--navy)">
  <div style="background:var(--navy);color:var(--bg);padding:12px 13px"><b style="font-size:13px">L2 Core layer</b>
    <div style="font-size:9.5px;opacity:.85;margin-top:2px">positioning subtitle</div></div>
  <div style="padding:10px 14px;border-right:1px dashed var(--line)">
    <div style="font-size:11.5px">input → <b>core mechanism</b></div>
    <div style="display:flex;gap:24px;margin-top:7px" class="tnum">
      <span><b class="serif" style="font-size:19px">91.3%</b> <span class="note">metric name</span></span>
    </div></div>
  <div style="padding:10px 14px;display:flex;flex-direction:column;justify-content:center">
    <div style="font-size:9px;font-weight:800;letter-spacing:.14em;color:var(--navy)">CONSUMED AS</div>
    <div style="font-size:11px;margin-top:2px">injected into <b>target</b><br><span class="note">freshness note</span></div></div>
</div>
```

Inter-layer relation = small SVG double arrow + one sentence:

```html
<div style="display:flex;align-items:center;gap:10px;padding:4px 0 4px 150px">
  <svg width="26" height="30" viewBox="0 0 26 30"><path d="M13,0 L13,30 M5,8 L13,0 L21,8 M5,22 L13,30 L21,22" stroke="var(--ink3)" stroke-width="1.4" fill="none"/></svg>
  <span style="font-size:10px;color:var(--ink2)">relation between layers: <b>conflict arbitration rule</b></span>
</div>
```

Close with `.chev` capability evolution bar (gray → primary → accent = past to future) + `.strip` interaction contract.

Assembly: repeat the hero row pattern for each layer. Demoted layers use `background:var(--bg2)` + `color:var(--ink2)` text (NOT `opacity:.75`, which kills dark-theme contrast). Separate layers with the relation-arrow block. Close with `.chev` evolution bar + `.strip`.

## A2 swimlane · parallel pipelines

Use: multiple pipelines, read/write paths, cross-team flows. One `.lane` per track, nodes are `.nd`, convergence nodes get a tinted background (same tint = same join point).

```html
<div class="lane">
  <div class="ltag" style="background:var(--navy)"><b>① Write path</b><span>trigger</span></div>
  <div class="lflow">
    <div class="nd"><b>step</b><span>note ≤10 chars</span></div><span class="ar">→</span>
    <div class="nd" style="border-color:var(--navy);background:var(--navylt)"><b style="color:var(--navy)">join node</b><span>note</span></div>
  </div>
  <div class="lnote">per-lane metric note | key number</div>
</div>
```

Feedback loops: wrap lanes in `grid-template-columns:30px 1fr` and draw a thin dashed SVG arrow in the left gutter (`stroke-dasharray:5 4` + marker-end).

Closed-loop variant (guardrail / control systems): a single lane whose last node returns to the first via a dashed gutter arrow, with a `gauge` decision gate (charts.md) before the action node: threshold → detect → action → verify → (rollback branch in red). Pair with B4 chips for per-guardrail pass/fail status.

## A3 method-sections · methodology zones

Use: evaluation systems, methodology triads (how data is made / scored / attributed), parallel subtopics. Top era-ribbon + `.sec` zones below, each embedding a micro-flow or micro-chart.

```html
<!-- era ribbon: current era tinted -->
<div style="display:grid;grid-template-columns:1fr 1fr 1fr;border:1px solid var(--ink);margin-bottom:12px">
  <div style="padding:7px 14px;border-right:1px solid var(--line)"><b style="font-size:11.5px;color:var(--ink2)">V1 era</b> <span class="note">period</span><div style="font-size:10.5px;color:var(--ink2);margin-top:2px">one-line definition</div></div>
  <div style="padding:7px 14px;border-right:1px solid var(--line);background:var(--navylt)"><b style="font-size:11.5px;color:var(--navy)">V2 current</b> <span class="note">period</span><div style="font-size:10.5px;color:var(--ink2);margin-top:2px">one-line definition</div></div>
  <div style="padding:7px 14px;background:var(--teallt)"><b style="font-size:11.5px;color:var(--teal)">future</b> <span class="note">period</span><div style="font-size:10.5px;color:var(--ink2);margin-top:2px">one-line definition</div></div>
</div>
<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px">
  <div class="sec"><div class="sh"><span class="no">①</span>subtopic</div><div class="sb">
    <div style="display:flex;align-items:center">
      <div class="nd"><b>input</b><span>scale</span></div><span class="ar">→</span>
      <div class="nd"><b>action</b><span>method</span></div><span class="ar">→</span>
      <div class="nd" style="border-color:var(--navy)"><b style="color:var(--navy)">output</b><span>n=...</span></div>
    </div>
    <div class="note mt6">per-subtopic metric or open issue</div>
  </div></div>
</div>
```

## A4 kpi-fingerprint · KPI strip + behavior heat grid

Use: a profile snapshot of one entity (driver, store, service): headline KPIs plus its 24h×day activity fingerprint. The heat grid is the hero; KPI tiles are the context strip.

```html
<div style="display:grid;grid-template-columns:repeat(6,1fr);gap:8px">
  <div class="kpi"><span class="kl">metric</span><span class="kv tnum">412</span></div>
  <!-- alert tile: <span class="kv tnum" style="color:var(--red)">8.4%</span> -->
</div>
<div class="mt10 lbl">24H×WEEK FINGERPRINT</div>
<div style="display:grid;grid-template-columns:44px repeat(24,1fr);gap:2px;align-items:center">
  <span class="note">Mon</span>
  <!-- 24 cells per row; intensity is a percentage: --p:0% .. --p:100% -->
  <div class="hc" style="--p:0%;height:14px"></div>
  <div class="hc" style="--p:35%;height:14px"></div>
  <div class="hc" style="--p:85%;height:14px"></div>
  <!-- ... hour header row: even hours only, font-size:8px -->
</div>
<!-- legend: 5 .hc swatches at --p:10%/30%/50%/70%/100% + caption -->
```

Shape semantics worth annotating: twin peaks = rush hours, flat top = all-day, right slope = night-shift.

## B1 decision-cards · decisions and trade-offs

Use: technology selection, trade-offs. Chosen option = solid color chip, rejected = dashed outline + strikethrough, reasons below.

```html
<div class="panel" style="border-color:var(--teal)">
  <div style="display:flex;justify-content:space-between;align-items:center;background:var(--teal);color:var(--bg);padding:5px 12px">
    <b style="font-size:11.5px"><span class="serif" style="font-style:italic">Ⅱ</span> decision name</b><span style="font-size:9px;opacity:.8">period</span></div>
  <div style="padding:9px 12px">
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
      <span style="background:var(--teal);color:var(--bg);padding:3px 11px;font-size:11px;font-weight:700">chosen ✓</span>
      <span class="note">vs</span>
      <span style="border:1px dashed var(--ink3);color:var(--ink3);padding:2px 7px;font-size:10px;text-decoration:line-through">rejected</span></div>
    <div style="font-size:10.5px;color:var(--ink2);margin-top:7px;line-height:1.6">trigger; outcome</div></div>
</div>
```

Default companion (this archetype has no graphic of its own): a slope chart (charts.md) + KPI bars (E1) forming a "decision → metric inflection" causal layout. Never ship decision cards alone.

## B2 compare-cards · multi-option effect comparison

Use: with/without, A/B/C capability ladder, competitor experience. One column per option: colhd + content card. Baseline column gray, current column primary, new column gold + accent badge. Content can be phone chats (`.ph`), forms, UI mocks.

```html
<div style="display:grid;grid-template-columns:1fr 1.04fr 1.04fr;gap:14px">
  <div>
    <div class="colhd" style="background:var(--bg2)"><b style="color:var(--ink2)">baseline</b><span class="badge" style="background:var(--linelt);color:var(--ink2)">BASELINE</span></div>
    <div style="border:1px solid var(--line);padding:10px">
      <div class="ph"><div class="bar">product</div><div class="chat">
        <div class="cb u">user input</div>
        <div class="cb b">system reply (baseline: generic)</div>
        <div class="ac"><b>card title</b><span class="btn">action</span></div>
      </div></div>
      <div style="font-size:9.5px;color:var(--ink3);margin-top:6px;text-align:right">capability verdict phrase</div></div>
  </div>
  <!-- current column border:var(--navy); new column border:1.5px var(--gold) + badge background:var(--acc) color:var(--bg) -->
</div>
<!-- bottom capability ladder row: grid of label column + N columns, per-dimension "baseline → current → new" in escalating colors -->
```

Mid-flight evidence (recalled memory / rule / feature) goes in a `.memticket` dashed ticket inside the chat flow.

## B3 quadrant · 2×2 positioning

Use: competitor positioning, risk matrix, ROI portfolio. SVG quadrant + scatter, hero quadrant tinted.

```html
<svg viewBox="0 0 560 340" style="width:100%;display:block">
  <rect x="280" y="20" width="260" height="150" fill="color-mix(in srgb,var(--acc) 6%,transparent)"/>
  <line x1="40" y1="170" x2="540" y2="170" stroke="var(--ink)" stroke-width="1.2"/>
  <line x1="280" y1="20" x2="280" y2="320" stroke="var(--ink)" stroke-width="1.2"/>
  <text x="538" y="184" font-size="10" fill="var(--ink3)" text-anchor="end">X axis →</text>
  <text x="287" y="30" font-size="10" fill="var(--ink3)">↑ Y axis</text>
  <circle cx="420" cy="80" r="7" fill="var(--acc)"/><text x="432" y="84" font-size="11" font-weight="700" fill="var(--ink)">us</text>
  <circle cx="180" cy="230" r="5" fill="var(--ink3)"/><text x="192" y="234" font-size="10" fill="var(--ink2)">competitor A</text>
  <g font-size="9" fill="var(--tick)" font-weight="800" letter-spacing="2">
    <text x="46" y="38">QUADRANT NAME</text><text x="460" y="312" text-anchor="end">QUADRANT NAME</text></g>
</svg>
```

Anti-collision: right-edge points get `text-anchor="end"` labels on their left; quadrant corner words avoid corners containing points; labels near a reference line shift off it; after labeling, verify `x + chars×fontsize` stays inside the viewBox.

Assembly: composition (b); quadrant SVG in main slot (viewBox ~830), "portfolio actions" `.panel` cards in right rail (one per actionable object: action verb + reason), verdict `.strip` closes.

## B4 tier-table · ranked objects × metrics

Use: model tiers, channel rankings, vendor comparison. Table + hero row tint; composition shown with a 100% stacked bar (charts.md).

```html
<table style="width:100%;border-collapse:collapse;font-size:11px" class="tnum">
  <tr style="border-bottom:1.5px solid var(--ink)">
    <th style="text-align:left;padding:5px 8px;font-size:9.5px;letter-spacing:.08em;color:var(--ink3)">OBJECT</th>
    <th style="text-align:right;padding:5px 8px;font-size:9.5px;color:var(--ink3)">METRIC</th>
    <th style="text-align:left;padding:5px 8px;font-size:9.5px;color:var(--ink3)">POSITION</th></tr>
  <tr style="border-bottom:1px solid var(--linelt);background:var(--navylt)">
    <td style="padding:6px 8px"><b style="color:var(--navy)">chosen ✓</b></td>
    <td style="text-align:right;padding:6px 8px"><b class="serif" style="color:var(--navy)">91.3%</b></td>
    <td style="padding:6px 8px;font-size:10px;color:var(--ink2)">one-line position</td></tr>
</table>
```

Default companion: a `stacked-100` composition bar or `hbar` group (charts.md) under the table, so the figure has a graphic moment beyond rows.

## B5 agreement-matrix · confusion / migration matrix

Use: labeling QA, model-vs-human agreement, A→B migration (plan vs actual, channel switching). Div grid, single-hue intensity via `.hc`, diagonal emphasized, worst off-diagonal cell red.

```html
<div style="display:grid;grid-template-columns:80px repeat(4,56px);gap:2px;font-size:9.5px" class="tnum">
  <div></div><div class="note" style="text-align:center">pred A</div><!-- ... col heads -->
  <div class="note" style="display:flex;align-items:center">truth A</div>
  <div class="hc" style="--p:78%;height:30px;display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--bg);outline:1.5px solid var(--navy)">312</div>
  <div class="hc" style="--p:8%;height:30px;display:flex;align-items:center;justify-content:center">14</div>
  <!-- worst leak cell: background:color-mix(in srgb,var(--red) 30%,var(--bg2));color:var(--red);font-weight:700 -->
</div>
<div class="note mt6">diagonal = agreement 91.2% (n=1100); largest leak: A→C 6.1%, cause phrase</div>
```

Cell text flips to `color:var(--bg)` when `--p`>50%. Variant: **cohort retention triangle** (rows=cohorts, columns=period N, `--p`=retention%, upper triangle empty) covers retention reporting with the same cells.

## B6 expected-vs-actual · theory bridge

Use: funnel theory vs observed behavior, SOP vs reality, planned vs actual rollout. Two horizontal process rows with stage-aligned nodes; gray "expected" row on top, colored "actual" row below; red dashed vertical arrows mark skipped/weakened stages with one-word labels. This beats a table at showing *where reality diverges*.

```html
<div style="display:grid;grid-template-columns:90px 1fr;row-gap:26px;position:relative">
  <span class="note" style="align-self:center">expected</span>
  <div style="display:flex;gap:0;align-items:center;opacity:.65">
    <div class="nd"><b>stage 1</b></div><span class="ar">→</span>
    <div class="nd"><b>stage 2</b></div><span class="ar">→</span>
    <div class="nd"><b>stage 3</b></div></div>
  <span class="note" style="align-self:center">actual</span>
  <div style="display:flex;gap:0;align-items:center">
    <div class="nd" style="border-color:var(--navy)"><b style="color:var(--navy)">stage 1</b></div><span class="ar">→</span>
    <div class="nd" style="border-color:var(--line);background:var(--bg2);opacity:.55"><b>stage 2 weakened</b></div><span class="ar">→</span>
    <div class="nd" style="border-color:var(--navy)"><b style="color:var(--navy)">stage 3</b></div></div>
  <!-- bridge arrow over the divergent stage -->
  <svg style="position:absolute;left:46%;top:30px;overflow:visible" width="20" height="30">
    <line x1="10" y1="0" x2="10" y2="26" stroke="var(--red)" stroke-width="1.3" stroke-dasharray="4 3"/>
    <path d="M6,22 L10,28 L14,22" fill="none" stroke="var(--red)" stroke-width="1.3"/>
    <text x="16" y="16" font-size="9.5" font-weight="700" fill="var(--red)">skipped</text></svg>
</div>
```

## B7 causal-chain · root cause to impact

Use: incident postmortems, defect escapes, cascade failures. A left-to-right chain: trigger → amplifiers → impact, with the **defense layers that should have stopped it** drawn as gates between nodes; failed gates get a red ✕ and a one-line reason. Impact node carries the blast-radius number. This is the postmortem's main figure; recovery actions belong in a companion rail.

```html
<div style="display:flex;align-items:center">
  <div class="nd" style="border-color:var(--gold);background:var(--goldlt);flex:none;width:170px"><b style="color:var(--gold)">trigger</b><span>config push 14:02</span></div>
  <span class="ar">→</span>
  <!-- failed gate -->
  <div style="width:74px;flex:none;text-align:center">
    <div style="border:1.5px dashed var(--red);padding:4px 6px;font-size:9px;font-weight:700;color:var(--red);background:var(--redlt)">canary ✕</div>
    <div style="font-size:8.5px;color:var(--red);margin-top:2px">sampled 0.1%, missed</div></div>
  <span class="ar">→</span>
  <div class="nd" style="flex:none;width:170px"><b>amplifier</b><span>retry storm ×40</span></div>
  <span class="ar">→</span>
  <!-- held gate -->
  <div style="width:74px;flex:none;text-align:center">
    <div style="border:1.5px solid var(--teal);padding:4px 6px;font-size:9px;font-weight:700;color:var(--teal)">limiter ✓</div>
    <div style="font-size:8.5px;color:var(--ink3);margin-top:2px">capped at 3×</div></div>
  <span class="ar">→</span>
  <div class="nd" style="border-color:var(--red);background:var(--redlt);flex:none;width:190px"><b style="color:var(--red)">impact</b><span>P99 +1.8s · 4.2% sessions · 38min</span></div>
</div>
```

Companion rail: "what changes" panels, one per failed gate (gate → hardening action → owner/date).

## C1 chevron-pipeline · end-to-end processing chain

Use: data processing, ETL, content production lines. Top `.chev` full chain (hue deepens toward accent as it approaches the business outlet), below a split: left = module tile matrix (2-col tiles with `border-top:3px` color rings), right = one real sample's before/after.

```html
<div class="chev">
  <span class="c" style="background:var(--ink)">source<small>scale · cadence</small></span>
  <span class="c" style="background:var(--navy)">processing<small>key action</small></span>
  <span class="c" style="background:var(--teal)">intermediate<small>form</small></span>
  <span class="c" style="background:var(--acc)">business outlet<small>consumer</small></span>
</div>
```

Tile recipe:

```html
<div class="panel" style="padding:7px 11px;border-top:3px solid var(--navy)">
  <b style="font-size:11.5px">module</b>
  <div style="font-size:10px;color:var(--ink2);margin-top:1px">content</div>
  <div style="font-size:9.5px;color:var(--navy);margin-top:3px">usage: one-line application</div></div>
```

Complete `.bd` assembly (composition (a) + split):

```html
<div class="chev"><!-- 4-5 stages as above --></div>
<div class="mt10" style="display:grid;grid-template-columns:1.2fr 1fr;gap:20px">
  <div>
    <div class="lbl">MODULES</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><!-- 4-6 tiles --></div>
  </div>
  <div>
    <div class="lbl">ONE REAL SAMPLE</div>
    <!-- F1 before-after mini: mono input block → arrow → product block -->
  </div>
</div>
<div class="strip"><div class="k">VERDICT</div><div class="v">throughput/coverage conclusion with <b>number</b></div></div>
```

## C2 dual-track · two tracks converging

Use: two build paths merging into one artifact (interviews + data → knowledge base, human + model → labeled set). Two stacked tracks + SVG brace converging into a dark block on the right.

```html
<div style="display:grid;grid-template-columns:1fr 54px 150px;align-items:center">
  <div style="display:flex;flex-direction:column;gap:9px"><!-- two tracks, each a panel chain --></div>
  <svg viewBox="0 0 54 90" style="width:54px;height:90px">
    <path d="M4,18 C30,18 30,45 50,45 M4,72 C30,72 30,45 50,45" fill="none" stroke="var(--ink)" stroke-width="1.6"/>
    <path d="M44,40 L52,45 L44,50 Z" fill="var(--ink)"/></svg>
  <div style="background:var(--ink);color:var(--bg);padding:13px 14px;font-size:13px;font-weight:800;text-align:center;line-height:1.4">merged artifact</div>
</div>
```

Companions: a 2×2 WHO/WHEN/WHERE/HOW schema card grid (`border-top:3px` in four hues) + `.chev` usage chain.

## C3 funnel · conversion stages

Use: conversion, retention, approval rates. SVG stacked trapezoids; widths **monotonically decreasing and roughly proportional to values**. When magnitudes span >10× apply a width floor (≈30% of the top layer) so the last layer stays readable, and always print absolute values inside every layer so the floor cannot mislead. Same-hue depth ramp with accent for the final business layer; inter-layer conversion labels small, the worst drop in `--red` bold. Overflow guard: between-layer labels are "↓ pct" plus a ≤4-char phrase, split into two text lines if longer; long attributions go in a side rail panel; reserve ≥80px right of the SVG for labels. The side "drop attribution" rail (cause + countermeasure per layer) is what gives the funnel information gain. SVG recipe in charts.md.

## C4 alluvial-flow · proportional ribbon flow

Use: taxonomy consolidation (22 raw tags → 8 categories), traffic redistribution, budget reallocation, org→project mapping. Left column source rects (height ∝ volume), right column destination rects, bezier ribbons with `stroke-width` ∝ flow, ribbon color = destination hue, opacity .35. Source labels small with keywords; destination labels bold. No chart library does this well in HTML; hand-coding it is a signature move. Recipe in charts.md.

## D1 roadmap · time × workstream

Use: quarterly plans, parallel tracks. `.rmap` grid: columns = periods, rows = workstreams, cells hold `.bar8` bars (solid = committed, `.ol` outline = planned, `.dia` diamond = milestone, span periods with `grid-column:span N`). Phase row carries P0/P1/P2 priority tints. Close with an OKR strip.

```html
<div class="rmap">
  <div class="rhead"><div>WORKSTREAM</div><div>Jul</div><div>Aug</div><div>Q3</div><div>Q4</div></div>
  <div class="phase"><div></div>
    <div style="grid-column:span 2;background:var(--acclt);color:var(--acc);border-right:1px solid var(--line)">P0 · phase name</div>
    <div style="background:var(--goldlt);color:var(--gold);border-right:1px solid var(--line)">P1</div>
    <div style="background:var(--plumlt);color:var(--plum)">P2</div></div>
  <div class="rrow">
    <div class="rlab"><i style="background:var(--navy)"></i>stream</div>
    <div class="cell" style="grid-column:span 2">
      <div style="display:flex;align-items:center">
        <div class="bar8" style="background:var(--navy);flex:1;border-radius:3px 0 0 3px">task<small>note</small></div>
        <div class="bar8" style="background:var(--acc);flex:1;border-radius:0 3px 3px 0">milestone task<small>when</small><span class="dia" style="color:var(--acc)"></span></div></div></div>
    <div class="cell"><div class="bar8 ol" style="border:1.5px solid var(--navy);color:var(--navy)">planned<small>dependency</small></div></div>
    <div class="cell"></div></div>
</div>
```

## D2 milestone-timeline · horizontal history

Use: project history, version evolution. Horizontal axis + diamond nodes, labels alternating above/below to avoid overlap; done = solid navy, current = accent enlarged, future = outline.

```html
<svg viewBox="0 0 1100 150" style="width:100%;display:block">
  <line x1="40" y1="75" x2="1060" y2="75" stroke="var(--ink)" stroke-width="1.5"/>
  <g transform="translate(150,75)"><rect x="-5" y="-5" width="10" height="10" transform="rotate(45)" fill="var(--navy)"/>
    <text y="-16" font-size="10.5" font-weight="700" text-anchor="middle" fill="var(--ink)">event</text>
    <text y="-29" font-size="9" fill="var(--ink3)" text-anchor="middle">when</text></g>
  <g transform="translate(480,75)"><rect x="-7" y="-7" width="14" height="14" transform="rotate(45)" fill="var(--acc)"/>
    <text y="30" font-size="10.5" font-weight="700" fill="var(--acc)" text-anchor="middle">current</text></g>
  <g transform="translate(820,75)"><rect x="-5" y="-5" width="10" height="10" transform="rotate(45)" fill="var(--bg)" stroke="var(--navy)" stroke-width="1.5"/>
    <text y="-16" font-size="10.5" fill="var(--ink2)" text-anchor="middle">planned</text></g>
</svg>
```

## D3 calendar-grid · activity calendar

Use: attendance, habit cadence, release rhythm, campaign days. `grid-template-columns:repeat(7,16px)` of `.hc` day cells (gap 3px, height 16px, `--p:N%` intensity). Weekday header row at 8.5px. Active streaks at high `--p`; longest streak ring: `outline:1.5px solid var(--acc)`. Summary note below: `attendance N/30 · longest streak Nd`.

## D4 incident-timeline · phase-banded event axis

Use: incident chronology, launch war-room recap, migration cutover. Horizontal time axis with **phase bands** (normal / degraded / mitigating / recovered) as background tints; events as diamonds with alternating labels; MTTD/MTTR shown as braces between detect/mitigate markers. The phase bands are what a plain timeline lacks.

```html
<svg viewBox="0 0 1100 170" style="width:100%;display:block">
  <!-- phase bands -->
  <rect x="40" y="55" width="180" height="40" fill="color-mix(in srgb,var(--teal) 8%,transparent)"/>
  <rect x="220" y="55" width="320" height="40" fill="color-mix(in srgb,var(--red) 10%,transparent)"/>
  <rect x="540" y="55" width="260" height="40" fill="color-mix(in srgb,var(--gold) 10%,transparent)"/>
  <rect x="800" y="55" width="260" height="40" fill="color-mix(in srgb,var(--teal) 8%,transparent)"/>
  <g font-size="8.5" font-weight="800" letter-spacing="1.5" fill="var(--ink3)">
    <text x="48" y="50">NORMAL</text><text x="228" y="50" fill="var(--red)">DEGRADED</text>
    <text x="548" y="50" fill="var(--gold)">MITIGATING</text><text x="808" y="50">RECOVERED</text></g>
  <line x1="40" y1="75" x2="1060" y2="75" stroke="var(--ink)" stroke-width="1.5"/>
  <!-- events: diamond + alternating labels -->
  <g transform="translate(220,75)"><rect x="-6" y="-6" width="12" height="12" transform="rotate(45)" fill="var(--red)"/>
    <text y="-18" font-size="10.5" font-weight="700" fill="var(--ink)" text-anchor="middle">config push 14:02</text></g>
  <g transform="translate(380,75)"><rect x="-5" y="-5" width="10" height="10" transform="rotate(45)" fill="var(--navy)"/>
    <text y="28" font-size="10.5" fill="var(--ink2)" text-anchor="middle">alert fired 14:21</text></g>
  <g transform="translate(540,75)"><rect x="-5" y="-5" width="10" height="10" transform="rotate(45)" fill="var(--gold)"/>
    <text y="-18" font-size="10.5" fill="var(--ink2)" text-anchor="middle">rollback start 14:33</text></g>
  <!-- MTTD brace -->
  <path d="M222,100 L222,108 L378,108 L378,100" fill="none" stroke="var(--ink3)" stroke-width="1.1"/>
  <text x="300" y="122" font-size="9.5" font-weight="700" fill="var(--ink2)" text-anchor="middle">MTTD 19min</text>
</svg>
```

Companion: E1 blast-radius KPI rows (sessions hit, P99 delta, revenue at risk) in a side rail.

## E1 kpi-wall · metric inflections

Use: headline metric improvements. Horizontal panels: metric name + before (red/gray) → after (primary), `.serif` big numbers, attribution note. 3–4 rows max; deliberately keep one weak row (credibility).

```html
<div class="panel tnum" style="padding:8px 13px;display:flex;align-items:baseline;gap:14px">
  <span style="width:108px;font-size:10.5px;color:var(--ink2);flex-shrink:0">metric</span>
  <b class="serif" style="font-size:19px;color:var(--red)">19.9%</b>
  <span style="color:var(--ink3)">→</span>
  <b class="serif" style="font-size:19px;color:var(--ok)">98.4%</b>
  <span class="note">attribution phrase</span></div>
```

Assembly: composition (c); left = 3–4 `.panel tnum` rows (hero row `navylt`), right = waterfall or slope (viewBox ~830).

## E2 trend-chart · multi-series over time

Use: metric trajectories across rounds/time, degradation comparison. For ≤3 series: SVG dual lines + gap fill (charts.md `multi-line`, viewBox ~830 in main+rail or ~1380 full-width). For >3 series (e.g. 8 cities): `small-multiple` grid (charts.md). Companion: right rail comparison table (B4) or attribution strip.

## E3 persona-cards · segment cards

Use: user segmentation, driver/merchant archetypes. N columns: type name + count + 24h sparkline + trait phrases; the focus segment gets accent border + ★.

```html
<div style="border:1px solid var(--acc);background:var(--bg)"><!-- non-focus: var(--line) -->
  <div style="display:flex;justify-content:space-between;align-items:center;padding:6px 11px;border-bottom:1px solid var(--linelt)">
    <b style="font-size:11.5px">type</b>
    <span class="serif tnum" style="font-size:13px;color:var(--ink3)">19<span style="font-size:9px">n</span> <span style="color:var(--acc)">★</span></span></div>
  <svg viewBox="0 0 200 44" style="width:100%;display:block;padding:4px 8px 0">
    <path d="M0,40 L0,38 L45,36 L58,10 L75,12 L95,34 L130,36 L142,8 L158,12 L175,34 L200,38 L200,40 Z"
      fill="color-mix(in srgb,var(--navy) 13%,transparent)" stroke="var(--acc)" stroke-width="1.4"/></svg>
  <div style="display:flex;justify-content:space-between;padding:0 10px 2px;font-size:8px;color:var(--ink3)"><span>0h</span><span>12h</span><span>24h</span></div>
  <div style="padding:5px 11px 8px;font-size:10px;color:var(--ink2);line-height:1.5">trait phrase<br><b style="color:var(--ink)">core metric verdict</b></div></div>
```

Companion: a three-beat sample strip (context → reasoning → decision), three flex color blocks in a row.

## E4 forest-ci · effect sizes with confidence intervals

Use: experiment effects across segments, regression drivers, feature impact ranking. One row per factor: label | CI whisker + point | inline value. Sorted by estimate; significant rows colored, non-significant gray; zero/1 reference line dashed; optional family separator row. Inline suffix style: `+0.45*** (0.32–0.58)`. Recipe in charts.md. This is the most credible-looking chart in the library; use it whenever the doc reports effects with uncertainty.

## E5 dumbbell-delta · paired comparison + signed gap

Use: two segments/platforms/periods compared across many dimensions. Left panel: per-row gray connector between two series markers (circle vs square, dual-encoded). Right panel: diverging bars of the signed gap, sharing row order, y-labels blanked. Zero line in both. Recipe in charts.md.

## E6 lorenz-gini · concentration curve

Use: "top X% contribute Y%" stories: GMV concentration, supply inequality, content long-tail. Square plot, gray equality diagonal, navy curve, fill between at 12% alpha, red dashed callout arrows at Top1%/Top10%, Gini value as a corner stat. Recipe in charts.md.

## E7 scatter-hull · cluster territories

Use: segment maps, embedding spaces, market positioning with groups. Scatter dots colored by cluster; each cluster wrapped in a dashed convex hull with 3% fill; centroid label chips (`var(--bg)` rounded bbox with `var(--line)` stroke); noise points as tiny gray ×. Hero cluster gets accent hull. Recipe in charts.md.

## E8 violin-box · distribution comparison

Use: duration/income/latency distributions across groups; says more than averages. One horizontal violin per row (mirrored density path) + inner IQR box + median line; Q1/median/Q3 labeled above at 7–8px. Recipe in charts.md.

## F1 before-after · one-sample traceability

Use: demonstrating a processing capability with one real sample (JSON → narrative, raw → structured, draft → final). Mono block above, product block below, key phrases in the product underlined in source colors (`border-bottom:2px solid` per source), with a swatch legend.

```html
<div class="panel" style="padding:7px 12px;font-family:ui-monospace,Menlo,monospace;font-size:9.5px;line-height:1.7;color:var(--ink2);background:var(--bg2)">
"field_a": { "k": "v" },<br>"field_b": { "k": "v" }</div>
<div style="display:flex;justify-content:center;color:var(--ink3);font-size:11px;padding:2px 0">↓ processing action (constraints)</div>
<div class="panel" style="padding:9px 13px;font-size:11.5px;line-height:1.9;border-color:var(--gold);background:var(--goldlt)">
product text, <span style="border-bottom:2px solid var(--navy)">phrase from source A</span>, <span style="border-bottom:2px solid var(--teal)">phrase from source B</span>.</div>
<div class="note mt6" style="display:flex;gap:14px"><span><span class="dot" style="background:var(--navy)"></span>source A</span><span><span class="dot" style="background:var(--teal)"></span>source B</span></div>
```

## F2 waterfall · additive decomposition

Use: cost/revenue/metric increment decomposition (GMV makeup, latency budget, spend allocation). Floating bars per factor (+teal/−red), dashed running connectors, accent terminal bar. Recipe in charts.md.

---

## Selection cheat-sheet

| Document content | Primary | Alternate |
|---|---|---|
| System has layers/tiers | A1 layer-stack | A2 |
| Multiple parallel pipelines | A2 swimlane | C1 |
| Methodology / eval system | A3 method-sections | A2 |
| Entity profile snapshot | A4 kpi-fingerprint | E1 |
| What was chosen and why | B1 decision-cards | B4 |
| With/without, before/after UX | B2 compare-cards | E1 |
| Objects positioned on 2 axes | B3 quadrant | B4 |
| Objects ranked on metrics | B4 tier-table | E4 |
| Agreement / migration matrix | B5 agreement-matrix | B4 |
| Cohort retention | B5 (retention triangle) | E2 |
| Budget pacing vs target | E2 (+ threshold line) | D1 |
| Forecast with uncertainty | E2 (+ fan band) | E4 |
| Guardrail / SLO control loop | A2 closed-loop + B4 chips | E2 |
| Plan vs reality divergence | B6 expected-vs-actual | A2 |
| Incident root cause | B7 causal-chain | A2 |
| Incident chronology | D4 incident-timeline | D2 |
| Incident postmortem deck | D4 + B7 + E1 blast radius + D1 hardening | — |
| Data/content processing chain | C1 chevron-pipeline | A2 |
| Two paths merging | C2 dual-track | C1 |
| Conversion / retention stages | C3 funnel | E1 |
| Many-to-few reallocation | C4 alluvial-flow | C3 |
| Future schedule | D1 roadmap | D2 |
| Past evolution | D2 milestone-timeline | D1 |
| Activity cadence | D3 calendar-grid | A4 |
| Metric improvements | E1 kpi-wall + slope | E2 |
| Series over time/rounds | E2 trend-chart | E1 |
| Segments / archetypes | E3 persona-cards | B3 |
| Effects with uncertainty | E4 forest-ci | B4 |
| Two groups × many dims | E5 dumbbell-delta | B4 |
| Concentration ("top X% = Y%") | E6 lorenz-gini | C3 |
| Cluster / territory map | E7 scatter-hull | B3 |
| Distributions beyond averages | E8 violin-box | E2 |
| One sample proves capability | F1 before-after | B2 |
| Numeric makeup decomposition | F2 waterfall | C3 |


Composite scenarios (combine 2–3 primary archetypes): A/B experiment → E4+B4+E1; SLO dashboard → E2(threshold)+A2(closed-loop)+E1; OKR scorecard → E1+D1; cost decomposition → F2+E2; city×time gap → E2(small-multiple)+A4; cohort retention → B5(triangle)+E2; geo rollout → D3+E1; headcount → F2+stacked-100; dependency DAG → A2+D1.
