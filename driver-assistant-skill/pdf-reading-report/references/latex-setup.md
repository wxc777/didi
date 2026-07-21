# LaTeX Setup

## Compile

```bash
scripts/compile_latex.sh report/main.tex
```

The helper runs: `xelatex` → `biber` → `xelatex` × 2.

For citation-free reports, keep an empty `refs.bib` or remove biber calls from a project-local compile script.

## TinyTeX (macOS, no sudo)

```bash
curl -sL "https://tinytex.yihui.org/install-bin-unix.sh" | sh -s -- "" --no-path
```

Install location: `~/Library/TinyTeX/bin/universal-darwin`

The compile script prepends this path automatically when present.

## Common Packages

```bash
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
tlmgr option repository https://mirrors.tuna.tsinghua.edu.cn/CTAN/systems/texlive/tlnet
tlmgr install ctex biblatex biblatex-gb7714-2015 biber pgf latexmk
```

## Minimal Preamble (Chinese report)

```latex
\documentclass[12pt,a4paper]{article}
\usepackage[UTF8]{ctex}
\usepackage[a4paper,margin=2.5cm]{geometry}
\usepackage{fontspec}
\usepackage{graphicx}
\usepackage{hyperref}
\usepackage{setspace}
\linespread{1.24}
```

Add `tikz`, `pgfplots`, `booktabs`, `caption` as needed.

## Troubleshooting

| Issue | Fix |
|---|---|
| `xelatex not found` | Install TinyTeX or MacTeX |
| `biber not found` | `tlmgr install biber` |
| Missing `ctex` | `tlmgr install ctex` |
| CJK garbled | Ensure `xelatex`, not `pdflatex` |
| Figure not found | Use relative path from `report/` to `analysis/images_*` |
