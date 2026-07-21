#!/usr/bin/env bash
set -euo pipefail

pdf_input="${1:-main.pdf}"
page_number="${2:-}"
render_dir="${3:-tmp/pdfs/key-pages}"
render_profile="${4:-4k}"

if [[ ! "$page_number" =~ ^[1-9][0-9]*$ ]]; then
  echo "usage: $0 <pdf> <page-number> [render-dir] [1080p|4k]" >&2
  exit 2
fi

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

if ! command -v gs >/dev/null 2>&1; then
  echo "error: required command not found: gs" >&2
  exit 127
fi

if [[ ! -f "$pdf_input" ]]; then
  echo "error: PDF not found: $pdf_input" >&2
  exit 2
fi

pdf_abs="$(cd "$(dirname "$pdf_input")" && pwd)/$(basename "$pdf_input")"
if [[ "$render_dir" = /* ]]; then
  render_abs="$render_dir"
else
  render_abs="$(pwd)/$render_dir"
fi

mkdir -p "$render_abs"
output_file="$render_abs/page-$(printf '%02d' "$page_number")-$render_profile.png"

gs -q -dSAFER -dBATCH -dNOPAUSE \
  -sDEVICE=png16m -r"$render_dpi" \
  -dFirstPage="$page_number" -dLastPage="$page_number" \
  -sOutputFile="$output_file" \
  "$pdf_abs"

if [[ ! -f "$output_file" ]]; then
  echo "error: page $page_number was not rendered; check the PDF page count" >&2
  exit 3
fi

echo "rendered: $output_file ($render_profile, $expected_size for a standard 16:9 Beamer page, $render_dpi dpi)"
