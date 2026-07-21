#!/usr/bin/env bash
set -euo pipefail

project_dir="${1:-.}"
render_input="${2:-tmp/pdfs/visual}"
main_tex="${3:-main.tex}"
render_profile="${4:-1080p}"

case "$render_profile" in
  1080p)
    render_dpi="304.8"
    expected_size="1920x1080"
    ;;
  4k)
    render_dpi="609.6"
    expected_size="3840x2160"
    ;;
  *)
    echo "error: unsupported render profile: $render_profile (expected 1080p or 4k)" >&2
    exit 2
    ;;
esac

for command_name in xelatex gs; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "error: required command not found: $command_name" >&2
    exit 127
  fi
done

project_abs="$(cd "$project_dir" && pwd)"
if [[ "$render_input" = /* ]]; then
  render_dir="$render_input"
else
  render_dir="$project_abs/$render_input"
fi

if [[ ! -f "$project_abs/$main_tex" ]]; then
  echo "error: LaTeX entry file not found: $project_abs/$main_tex" >&2
  exit 2
fi

pdf_name="${main_tex%.tex}.pdf"
pdf_path="$project_abs/$pdf_name"
mkdir -p "$render_dir"
find "$render_dir" -maxdepth 1 -type f -name 'page-*.png' -delete

cd "$project_abs"
xelatex -interaction=nonstopmode -halt-on-error "$main_tex"
xelatex -interaction=nonstopmode -halt-on-error "$main_tex"

if [[ ! -f "$pdf_path" ]]; then
  echo "error: expected PDF was not produced: $pdf_path" >&2
  exit 3
fi

gs -q -dSAFER -dBATCH -dNOPAUSE \
  -sDEVICE=png16m -r"$render_dpi" \
  -sOutputFile="$render_dir/page-%02d.png" \
  "$pdf_path"

if command -v pdfinfo >/dev/null 2>&1; then
  pdfinfo "$pdf_path" | sed -n '1,24p'
fi

page_count="$(find "$render_dir" -maxdepth 1 -type f -name 'page-*.png' | wc -l | tr -d ' ')"
echo "built: $pdf_path"
echo "rendered: $page_count page(s) in $render_dir"
echo "render profile: $render_profile ($expected_size for a standard 16:9 Beamer page, $render_dpi dpi)"
