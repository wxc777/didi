# pdf-reading-report skill

A reusable Cursor skill for turning **any PDF** into structured analysis artifacts and a LaTeX reading report with compiled PDF output.

## What It Does

- Parses PDFs with caption-driven figure/table extraction (PyMuPDF + pdfplumber)
- Exports structured JSON, cropped visuals, and per-document analysis files
- Supports single-document and multi-document comparative reports
- Produces `report/main.tex` + `report/main.pdf`
- Works for academic papers, technical reports, whitepapers, manuals, book chapters, and general documents

## Project Structure

```text
pdf-reading-report/
├── .gitignore
├── README.md
├── SKILL.md
├── scripts/
│   ├── parse_pdf.py       # latest production parser
│   └── compile_latex.sh
└── references/
    ├── workflow.md
    ├── document-types.md
    ├── parsed-json-schema.md
    ├── analysis-contracts.md
    ├── visual-selection.md
    ├── report-writing.md
    └── latex-setup.md
```

## Install

Personal skills directory:

```bash
cp -R pdf-reading-report ~/.cursor/skills/
```

Or inside a repository:

```text
.cursor/skills/pdf-reading-report/
```

## Quick Start

```bash
# 1. Bootstrap a reading workspace
mkdir -p my-reading/{documents,scripts,analysis,report}
cp pdf-reading-report/scripts/* my-reading/scripts/

# 2. Parse
/Users/didi/alaem_code/.venv/bin/python my-reading/scripts/parse_pdf.py \
  my-reading/documents/example.pdf \
  -o my-reading/analysis/example_parsed.json \
  --image-dir my-reading/analysis/images_example

# 3. Write report/main.tex (agent-assisted), then compile
my-reading/scripts/compile_latex.sh my-reading/report/main.tex
```

## Recommended Invocation

```text
/pdf-reading-report
PDFs: documents/foo.pdf, documents/bar.pdf
Language: zh
Goal: comparative reading report on method differences
Output: report/main.pdf
Audience: team briefing
```

## Parser Source

`scripts/parse_pdf.py` matches the latest version used across the 社会计算 reading assignments (论文阅读3–5 and 期末论文), including caption-driven crops, rotation correction, white-margin trimming, and multi-page table continuation handling.

## Relation to academic-reading-report

This skill generalizes the earlier `academic-reading-report` personal skill:

- Removed course-specific defaults (assignment title block, student identity)
- Added document-type routing and flexible analysis schemas
- Kept the production parser and LaTeX compile workflow
- Split detailed guidance into `references/` for progressive disclosure
