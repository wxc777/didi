#!/usr/bin/env bash
# 前置步骤：从 eval jsonl 用 LLM 自动识别评测结构，输出 eval_schema JSON。
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${DIR}/.." && pwd)"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

CONFIG="${ROOT}/config.yaml"
EVAL_JSONL=""
SCHEMA_OUTPUT=""
BADCASES_THRESHOLD=""

usage() {
  cat <<'EOF'
extract eval schema: LLM 从 eval-jsonl 识别维度/主指标，写出 JSON 配置文件。
模型在 config.yaml 的 llm 段配置（llm.model_key → llm.models.<别名>）。

用法:
  bash scripts/extract_eval_schema.sh [options]

参数:
  --config PATH            配置文件（默认 config.yaml）
  --eval-jsonl PATH        原始评测 jsonl（必填）
  --schema-output PATH     输出 JSON 路径（必填）
  --badcases-threshold F   badcase 分数线（auto|6|0.6）
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --config) CONFIG="$2"; shift 2 ;;
    --eval-jsonl) EVAL_JSONL="$2"; shift 2 ;;
    --schema-output) SCHEMA_OUTPUT="$2"; shift 2 ;;
    --badcases-threshold) BADCASES_THRESHOLD="$2"; shift 2 ;;
    *) echo "unknown: $1" >&2; usage; exit 1 ;;
  esac
done

resolve_path() {
  local p="$1"
  if [[ "${p}" = /* ]]; then echo "${p}"; else echo "${ROOT}/${p}"; fi
}

[[ -n "${EVAL_JSONL}" ]] || { echo "Error: --eval-jsonl 必填" >&2; exit 1; }
[[ -n "${SCHEMA_OUTPUT}" ]] || { echo "Error: --schema-output 必填" >&2; exit 1; }

CONFIG="$(resolve_path "${CONFIG}")"
EVAL_JSONL="$(resolve_path "${EVAL_JSONL}")"
SCHEMA_OUTPUT="$(resolve_path "${SCHEMA_OUTPUT}")"
[[ -f "${CONFIG}" ]] || { echo "Error: config 不存在: ${CONFIG}" >&2; exit 1; }
[[ -f "${EVAL_JSONL}" ]] || { echo "Error: eval jsonl 不存在: ${EVAL_JSONL}" >&2; exit 1; }

CMD=(
  python3 -m autoprompt
  --config "${CONFIG}"
  --eval-jsonl "${EVAL_JSONL}"
  --extract-schema-only
  --schema-output "${SCHEMA_OUTPUT}"
)
[[ -n "${BADCASES_THRESHOLD}" ]] && CMD+=(--badcases-threshold "${BADCASES_THRESHOLD}")

echo "=== extract eval schema ==="
echo "  config:        ${CONFIG}"
echo "  eval-jsonl:    ${EVAL_JSONL}"
echo "  schema-output: ${SCHEMA_OUTPUT}"
echo ""

"${CMD[@]}"
