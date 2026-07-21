#!/usr/bin/env bash
# 薄启动层：运行参数以 config.yaml 为准；命令行参数仅作临时覆盖。
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${DIR}/.." && pwd)"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

CONFIG="${ROOT}/config.yaml"
# --schema-llm 前置步骤专用
SCHEMA_MODE=""
SCHEMA_OUTPUT=""
EVAL_JSONL=""
BADCASES_THRESHOLD=""
PASSTHRU=()

usage() {
  cat <<'EOF'
autoprompt: badcase 归因 → 整合 → 优化 → [评估插件] → 迭代

默认读取 config.yaml（llm / baseline / run / eval_runner）。
下列参数均可选，仅在与 config 不同时通过命令行覆盖。

用法:
  bash scripts/run_autoprompt.sh [options]

参数:
  --config PATH
  --output-dir PATH
  --data-source PATH
  --system-prompt PATH
  --rule-context PATH
  --eval-jsonl PATH
  --eval-schema PATH
  --badcases-threshold F
  --badcase-pass-rate F
  --workers N
  --max-cases N
  --max-rounds N
  --schema-llm             前置 LLM 提取 schema（须 --schema-output 与 --eval-jsonl）
  --schema-output PATH
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --config) CONFIG="$2"; shift 2 ;;
    --schema-llm) SCHEMA_MODE="llm"; shift ;;
    --schema-output) SCHEMA_OUTPUT="$2"; shift ;;
    --eval-jsonl) EVAL_JSONL="$2"; shift 2 ;;
    --output-dir|--data-source|--system-prompt|--rule-context|--eval-schema)
      PASSTHRU+=("$1" "$2"); shift 2 ;;
    --badcases-threshold)
      BADCASES_THRESHOLD="$2"
      PASSTHRU+=("$1" "$2")
      shift 2
      ;;
    --badcase-pass-rate|--workers|--max-cases|--max-rounds)
      PASSTHRU+=("$1" "$2"); shift 2 ;;
    *) echo "unknown: $1" >&2; usage; exit 1 ;;
  esac
done

resolve_path() {
  local p="$1"
  if [[ "${p}" = /* ]]; then echo "${p}"; else echo "${ROOT}/${p}"; fi
}

CONFIG="$(resolve_path "${CONFIG}")"
[[ -f "${CONFIG}" ]] || { echo "Error: config 不存在: ${CONFIG}" >&2; exit 1; }

EVAL_SCHEMA=""
if [[ "${SCHEMA_MODE}" == "llm" ]]; then
  [[ -n "${EVAL_JSONL}" && -n "${SCHEMA_OUTPUT}" ]] || {
    echo "Error: --schema-llm 须同时指定 --eval-jsonl 与 --schema-output" >&2
    exit 1
  }
  EVAL_JSONL="$(resolve_path "${EVAL_JSONL}")"
  SCHEMA_OUTPUT="$(resolve_path "${SCHEMA_OUTPUT}")"
  EXTRACT_CMD=(
    bash "${DIR}/extract_eval_schema.sh"
    --config "${CONFIG}"
    --eval-jsonl "${EVAL_JSONL}"
    --schema-output "${SCHEMA_OUTPUT}"
  )
  [[ -n "${BADCASES_THRESHOLD}" ]] && EXTRACT_CMD+=(--badcases-threshold "${BADCASES_THRESHOLD}")
  echo "=== 前置：LLM 提取 eval schema ==="
  "${EXTRACT_CMD[@]}"
  EVAL_SCHEMA="${SCHEMA_OUTPUT}"
  echo ""
fi

CMD=(python3 -m autoprompt --config "${CONFIG}")
if ((${#PASSTHRU[@]})); then
  CMD+=("${PASSTHRU[@]}")
fi
[[ -n "${EVAL_SCHEMA}" ]] && CMD+=(--eval-schema "$(resolve_path "${EVAL_SCHEMA}")")

echo "=== autoprompt ==="
echo "  config: ${CONFIG}"
echo ""

"${CMD[@]}"
