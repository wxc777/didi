#!/usr/bin/env bash
set -euo pipefail

TEX_FILE="${1:?Usage: compile_latex.sh <tex-file>}"
TEX_DIR="$(cd "$(dirname "$TEX_FILE")" && pwd)"
TEX_BASE="$(basename "$TEX_FILE" .tex)"

TINYTEX_BIN="$HOME/Library/TinyTeX/bin/universal-darwin"
if [[ -d "$TINYTEX_BIN" ]]; then
  export PATH="$TINYTEX_BIN:$PATH"
fi

cd "$TEX_DIR"
xelatex -interaction=nonstopmode -halt-on-error "$TEX_BASE.tex"
xelatex -interaction=nonstopmode -halt-on-error "$TEX_BASE.tex"
echo "=== Compiled: $TEX_DIR/$TEX_BASE.pdf ==="
