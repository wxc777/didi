#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skill_dir="$(cd "$script_dir/.." && pwd)"
source_dir="$skill_dir/assets"
out_dir="${1:-/tmp/didi-beamer-component-smoke}"
render_profile="${2:-1080p}"

case "$render_profile" in
  1080p)
    render_dpi="304.8"
    ;;
  4k)
    render_dpi="609.6"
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

mkdir -p "$out_dir"
find "$out_dir" -maxdepth 1 -type f -name 'component-smoke.*' -delete

cd "$source_dir"
xelatex -interaction=nonstopmode -halt-on-error -output-directory="$out_dir" component-smoke.tex
xelatex -interaction=nonstopmode -halt-on-error -output-directory="$out_dir" component-smoke.tex

gs -q -dSAFER -dBATCH -dNOPAUSE \
  -sDEVICE=png16m -r"$render_dpi" \
  -sOutputFile="$out_dir/component-smoke.png" \
  "$out_dir/component-smoke.pdf"

if rg -n "Overfull|Undefined control sequence|LaTeX Error" "$out_dir/component-smoke.log"; then
  echo "error: component smoke test produced layout or LaTeX errors" >&2
  exit 4
fi

echo "built: $out_dir/component-smoke.pdf"
echo "rendered: $out_dir/component-smoke.png ($render_profile, $render_dpi dpi)"
