---
name: doc2fig
description: Turn a business document into a presentation-grade figure deck (one self-contained HTML, dual theme, hand-written SVG, 29 archetypes, five-pass refinement). Use when the user asks for 配图/画图/可视化/汇报图/PPT级图表 or screenshot-ready slides.
---

# doc2fig · Business Document → Presentation-Grade Figure Deck

Deliverable: **one self-contained HTML file** with a top tab bar switching between N landscape figures (1460×≤650px each), screenshot-ready at ≥1500px browser width. Zero external dependencies. Dual light/dark theme; light is default and screenshot theme.

## Preflight (non-optional)

Before any file edits, pass every gate. Skipping gates produces figures that misrepresent the business or break visually.

| Gate | Required check | If fail |
|---|---|---|
| Document | Source document read end-to-end | Read it before continuing |
| Data | Every metric in the figure list is sourced from the document or codebase | Ask the user. NEVER invent numbers |
| Rules | [reference/rules.md](reference/rules.md) loaded | Load it |
| Scaffold | [scaffold.html](scaffold.html) copied to target path | Copy it |

```text
DOC2FIG_PREFLIGHT: document=pass data=pass rules=pass scaffold=pass → mutation=open
```

## Workflow

```
- [ ] 1  Figure list    → reference/archetypes.md (selection cheat-sheet)
- [ ] 2  Build slides   → reference/archetypes.md (recipes) + reference/charts.md (SVG)
- [ ] 3  Refine         → reference/passes.md (five passes, pass 5 = screenshot gate)
- [ ] 4  Owner review   → delete any figure that fails the "what would the report lose?" test
```

**Step 1 · Figure list.** Scan the document for: (a) the one decision this period was about, (b) 3–5 headline metrics with before-values, (c) every named system/pipeline, (d) every comparison, (e) every dated plan, (f) any distribution/concentration claim. Map hits to archetypes via the [selection cheat-sheet](reference/archetypes.md). Write one line per figure: `title | archetype | information gain | source section`. Show the list to the user before building.

**Step 2 · Build.** Per slide: header triplet first (kick = business position, ttl = one claim, sub = how to read), then body from recipes, then verdict strip and footer. Build the densest figure first.

**Step 3 · Refine.** Run [five passes](reference/passes.md) in order. Passes 1–4 are code sweeps; pass 5 is the screenshot gate over every tab in both themes.

**Step 4 · Owner review.** For each figure: what business value does it prove? Is the most important element visually heaviest? What would the report lose without it? Delete failures.

## Splitting rules

Worth a figure (any of):
- Multi-layer / multi-module structure
- One or more pipelines
- A contrast (before/after, with/without, multi-model)
- A decision and its trade-off
- Evolution over time
- Multi-object × multi-dimension
- One real sample demonstrating a capability
- Concentration or distribution

Not a figure: restated conclusions, a single number, bullet lists with no logical chain. 6–12 figures typical. One claim per figure; every figure carries information gain beyond the prose.

## File index

| File | What it contains | When to load |
|---|---|---|
| [reference/rules.md](reference/rules.md) | 16 hard rules, locked type scale, color roles | Preflight (always) |
| [reference/archetypes.md](reference/archetypes.md) | Assembly contract, 29 archetype recipes, selection cheat-sheet | Step 1–2 |
| [reference/charts.md](reference/charts.md) | Shared SVG conventions, 19 chart recipes with coordinate math | Step 2 (when a figure needs a chart) |
| [reference/passes.md](reference/passes.md) | Five refinement passes, screenshot procedure, quality gate | Step 3 |
| [scaffold.html](scaffold.html) | HTML/CSS template with dual-theme tokens and all CSS primitives | Preflight (copy to target) |

## Worked example

One figure from list to slide:

```
"Driver churn funnel | C3 + comp(b) | adds drop attribution missing from prose | §2.3"
→ ghost: Churn
→ kick: MARKETPLACE SUPPLY · DRIVER LIFECYCLE        fig: Marketplace
→ ttl: 26% of new drivers churn before first 10 rides; onboarding UX is the biggest leak
→ sub: left funnel shows 5 lifecycle stages; right rail attributes each drop
→ .bd: composition (b) main+rail; funnel viewBox ~830; 3 .panel cards in rail
→ strip: VERDICT | 52% of churn is onboarding-attributable; targets 18% recovery by Q3
→ ft: churn = no ride in 14d after activation; Q2 cohort average | Driver Lifecycle Review
```

A marketplace quarterly review (architecture, 8-city gap, churn, A/B test, budget, roadmap) → 6 figures:

| ttl | Arch | Comp | Recipe |
|---|---|---|---|
| 三层闭环把缺口信号推进到动作 | A1 | (a) | 3-layer stack |
| 8城缺口从峰时集中转为局部拖尾 | E2 | (a) | small-multiple 4×2 |
| 26%新司机在首10单前流失 | C3 | (b) | funnel + .panel rail |
| 新模型显著提升成交且未放大取消 | E4 | (b) | forest-ci + winner rail |
| 超支由峰时补贴拉动 | F2 | (c) | E1 + waterfall |
| 四线并行交付供需治理 | D1 | (a) | .rmap 4×4 |
