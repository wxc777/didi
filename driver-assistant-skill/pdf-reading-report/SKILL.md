---
name: pdf-reading-report
description: Parse any PDF (papers, reports, whitepapers, manuals, book chapters), extract structured text and captioned figures/tables, and produce a LaTeX reading report with compiled PDF. Use when the user asks for a reading report, PDF notes, document summary, multi-PDF comparison, PDF-to-LaTeX workflow, or wants any PDF turned into structured notes and a shareable report.
---

# PDF Reading Report

Turn **any PDF** into structured analysis artifacts and a polished reading report — usually Simplified Chinese prose with LaTeX + PDF output.

## Defaults

- Shared Python: `/Users/didi/alaem_code/.venv/bin/python`
- Bundled parser: `scripts/parse_pdf.py` (caption-driven figure/table extraction; latest from production use)
- Bundled compiler: `scripts/compile_latex.sh`
- Preferred project layout at workspace root:

```text
workspace/
├── documents/          # source PDFs (name varies: papers/, pdfs/, docs/)
├── scripts/            # copy or symlink from this skill
├── analysis/           # parsed JSON, analysis JSON, image crops
└── report/
    ├── main.tex
    ├── refs.bib        # optional, for drafting
    └── main.pdf
```

- When the workspace contains **multiple reading rounds** (e.g. `reading-01/`, `reading-02/`), treat each subdirectory as its own root — never mix `analysis/` or `report/` at a shared parent root.
- Default narrative language: **Simplified Chinese**, unless the user specifies otherwise.
- Do **not** insert spaces between Chinese and English in prose unless the user asks for typographic spacing.

## When To Apply

Apply when the user asks to:

- read, summarize, or compare one or more PDFs
- extract figures, tables, and structure from a PDF
- produce reading notes, a briefing, or a literature-style report
- compile a LaTeX report to PDF from parsed PDF content
- reuse a stable multi-document reading workflow across projects

## Core Workflow

1. **Scope** — Confirm source PDF(s), output language, audience, and whether the deliverable is single-doc or comparative.
2. **Classify** — Infer document type (see [references/document-types.md](references/document-types.md)): academic paper, technical report, whitepaper, policy brief, manual, book chapter, or mixed batch.
3. **Layout** — Create or reuse `documents/`, `scripts/`, `analysis/`, `report/` under the active workspace root.
4. **Bootstrap scripts** — Copy `scripts/parse_pdf.py` and `scripts/compile_latex.sh` from this skill into the project if not already present.
5. **Parse** — Run the parser once per PDF; inspect crops before writing.
6. **Analyze** — Write one analysis JSON per document using the schema for its type (see [references/analysis-contracts.md](references/analysis-contracts.md)).
7. **Compare** (multi-doc) — Add `analysis/comparison.json` with shared themes, differences, and report thesis.
8. **Select visuals** — Review all extracted figures/tables; pick only what supports the argument (see [references/visual-selection.md](references/visual-selection.md)).
9. **Write report** — Author `report/main.tex` as narrative prose, not a stitched abstract dump (see [references/report-writing.md](references/report-writing.md)).
10. **Compile** — Run `scripts/compile_latex.sh report/main.tex` when TeX is available.

Detailed steps and contracts: [references/workflow.md](references/workflow.md).

## Parsing

```bash
"/Users/didi/alaem_code/.venv/bin/python" "scripts/parse_pdf.py" \
  "documents/example.pdf" \
  -o "analysis/example_parsed.json" \
  --image-dir "analysis/images_example"
```

The parser extracts:

- per-page text and pdfplumber table grids
- captioned **Figure/Fig./Table N** items in reading order
- cropped region images (vector layouts, not only embedded rasters)
- continued multi-page tables as repeated records under the same number
- PDF metadata and embedded image inventory

Parsed JSON fields: `pages`, `figures`, `tables`, `extracted_items`, `images`, `metadata`. Full schema: [references/parsed-json-schema.md](references/parsed-json-schema.md).

### Parser expectations

- Do **not** assume `page.get_images()` is enough — many PDFs store plots/tables as vector drawings.
- Prefer caption-driven region crops; handle caption-above, caption-beside, rotated table captions, and multi-page table continuations.
- Trim white margins and correct rotation on export; always **manually inspect** crops before placing them in the report.

## Report Writing (summary)

- Write in full argumentative paragraphs; match the user's voice when samples exist.
- Explain **why** methods or claims matter, not only **what** they say.
- Prefer natural hedging over declarative AI tone; avoid rhetorical flourishes and pithy section closers.
- Do **not** draw figures with fabricated data — only use parser crops or concept diagrams grounded in definitions.
- Citations and bibliography are **optional** unless the user asks; default to a clean reading report without `\parencite` / `\printbibliography`.

Full checklist: [references/report-writing.md](references/report-writing.md).

## LaTeX & TeX

- Engine: `xelatex`; Chinese: `ctex`
- Compile: `"scripts/compile_latex.sh" "report/main.tex"`
- TinyTeX install and package setup: [references/latex-setup.md](references/latex-setup.md)

## Validation Checklist

- [ ] One `*_parsed.json` per source PDF
- [ ] Parsed JSON includes usable `figures` / `tables` / `extracted_items` when visuals exist
- [ ] Figure crops reviewed manually before inclusion
- [ ] One `*_analysis.json` per document, schema matches document type
- [ ] `analysis/comparison.json` exists for multi-document work
- [ ] `report/main.tex` reads as narrative, not bullet-stitched summaries
- [ ] PDF compilation attempted; missing tools reported explicitly if compile fails

## Reference Index

| Topic | File |
|---|---|
| End-to-end workflow | [references/workflow.md](references/workflow.md) |
| Document type routing | [references/document-types.md](references/document-types.md) |
| Parsed JSON schema | [references/parsed-json-schema.md](references/parsed-json-schema.md) |
| Analysis JSON contracts | [references/analysis-contracts.md](references/analysis-contracts.md) |
| Visual selection | [references/visual-selection.md](references/visual-selection.md) |
| Report prose rules | [references/report-writing.md](references/report-writing.md) |
| LaTeX setup | [references/latex-setup.md](references/latex-setup.md) |
