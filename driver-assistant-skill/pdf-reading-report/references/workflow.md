# Workflow Reference

## Project Layouts

### Single reading workspace

```text
workspace/
├── documents/
│   ├── report_a.pdf
│   └── report_b.pdf
├── scripts/
│   ├── parse_pdf.py
│   └── compile_latex.sh
├── analysis/
│   ├── report_a_parsed.json
│   ├── report_a_analysis.json
│   ├── images_report_a/
│   ├── report_b_parsed.json
│   ├── report_b_analysis.json
│   ├── images_report_b/
│   └── comparison.json          # multi-doc only
└── report/
    ├── main.tex
    ├── refs.bib                 # optional
    └── main.pdf
```

### Multi-round parent folder

When one parent directory holds several independent reading rounds, **each round gets its own subtree**:

```text
parent/
├── round-01-topic/
│   ├── documents/
│   ├── scripts/
│   ├── analysis/
│   └── report/
└── round-02-topic/
    └── (same pattern)
```

Never place shared `analysis/` or `report/` at `parent/` when rounds are independent.

## Step-by-Step

### 1. Bootstrap

Copy utility scripts from the skill bundle into the project:

```bash
cp /path/to/pdf-reading-report/scripts/parse_pdf.py scripts/
cp /path/to/pdf-reading-report/scripts/compile_latex.sh scripts/
chmod +x scripts/compile_latex.sh
```

Or symlink if the user prefers a single canonical copy.

### 2. Parse each PDF

```bash
PYTHON="/Users/didi/alaem_code/.venv/bin/python"

"$PYTHON" scripts/parse_pdf.py \
  "documents/foo.pdf" \
  -o "analysis/foo_parsed.json" \
  --image-dir "analysis/images_foo"
```

Naming convention:

- `{slug}_parsed.json` — raw parser output
- `images_{slug}/` — cropped figures and tables
- `{slug}_analysis.json` — human/agent synthesis

`slug` = short filesystem-safe identifier derived from filename or title.

### 3. Inspect parser output

Before analysis or writing:

1. Open `analysis/images_*/*.png` and verify crops are legible and correctly oriented.
2. Skim `extracted_items` ordering against the PDF.
3. Note missing captions (some PDFs use non-standard labels like `图 1` — parser currently targets `Figure|Fig.|Table` English patterns).

### 4. Write analysis JSON

Pick the contract matching document type — see [analysis-contracts.md](analysis-contracts.md).

### 5. Multi-document comparison

When ≥2 PDFs share a theme, add `analysis/comparison.json`:

```json
{
  "documents": ["Doc A short label", "Doc B short label"],
  "shared_theme": "",
  "shared_backbone": "",
  "key_differences": [
    {"dimension": "", "a": "", "b": ""}
  ],
  "thesis": "",
  "writing_strategy": ""
}
```

### 6. Write LaTeX report

- Default structure for 2-doc comparative reports:
  1. Opening paragraph (no standalone `引言` heading unless requested)
  2. `一、Document A` (or paper/report title)
  3. `二、Document B`
  4. `三、总结`
- Single-doc reports: opening + themed sections + brief closing.
- See [report-writing.md](report-writing.md) for prose rules.

### 7. Compile

```bash
scripts/compile_latex.sh report/main.tex
```

If `biber` is not needed (no citations), the script still runs it — either add a minimal `refs.bib` or adjust the compile script for citation-free projects.

## Agent Handoff Artifacts

Minimum set to leave behind:

| Artifact | Purpose |
|---|---|
| `analysis/*_parsed.json` | Reproducible extraction |
| `analysis/images_*/*` | Visual evidence |
| `analysis/*_analysis.json` | Structured reading notes |
| `analysis/comparison.json` | Multi-doc synthesis input |
| `report/main.tex` | Editable final narrative |
| `report/main.pdf` | Shareable deliverable |
