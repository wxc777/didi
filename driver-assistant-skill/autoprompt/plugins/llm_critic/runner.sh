#!/usr/bin/env bash
# 评估插件：Step1 生成 → Step2 评估
# 配置见 eval_config.yaml；autoprompt 每轮只传入 --data-source 与 --system-prompt
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

EVAL_CONFIG="${DIR}/eval_config.yaml"
DATA_SOURCE=""
SYSTEM_PROMPT=""
CLI_WORKERS=""
CLI_MAX_CASES=""
CLI_EVAL_MODEL=""
CLI_GENERATION_MODEL=""
CLI_GROUP_ID=""
CLI_OUTPUT_DIR=""

usage() {
  cat <<'EOF'
runner.sh: 评估子流程（Step1 + Step2）

必填（autoprompt 每轮传入）:
  --output-dir PATH        结果输出目录
  --data-source PATH       待评估数据 jsonl
  --system-prompt PATH     本轮 system prompt 文件

可选（默认读 eval_config.yaml，手动跑时可覆盖）:
  --config PATH
  --output-dir PATH        结果输出目录（默认：system-prompt 所在目录）
  --workers N
  --max-cases N
  --eval-model M
  --generation-model M
  --group-id ID
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --config) EVAL_CONFIG="$2"; shift 2 ;;
    --data-source) DATA_SOURCE="$2"; shift 2 ;;
    --system-prompt) SYSTEM_PROMPT="$2"; shift 2 ;;
    --output-dir) CLI_OUTPUT_DIR="$2"; shift 2 ;;
    --workers) CLI_WORKERS="$2"; shift 2 ;;
    --max-cases) CLI_MAX_CASES="$2"; shift 2 ;;
    --eval-model) CLI_EVAL_MODEL="$2"; shift 2 ;;
    --generation-model) CLI_GENERATION_MODEL="$2"; shift 2 ;;
    --group-id) CLI_GROUP_ID="$2"; shift 2 ;;
    --critic-model) CLI_EVAL_MODEL="$2"; shift 2 ;;
    --answer-model) CLI_GENERATION_MODEL="$2"; shift 2 ;;
    *) echo "unknown: $1" >&2; usage; exit 1 ;;
  esac
done

resolve_path() {
  local p="$1"
  if [[ "${p}" = /* ]]; then echo "${p}"; else echo "${ROOT}/${p}"; fi
}

[[ -n "${DATA_SOURCE}" ]] || { echo "Error: --data-source 必填" >&2; exit 1; }
[[ -n "${SYSTEM_PROMPT}" ]] || { echo "Error: --system-prompt 必填" >&2; exit 1; }

EVAL_CONFIG="$(resolve_path "${EVAL_CONFIG}")"
DATA_SOURCE="$(resolve_path "${DATA_SOURCE}")"
SYSTEM_PROMPT="$(resolve_path "${SYSTEM_PROMPT}")"
[[ -f "${EVAL_CONFIG}" ]] || { echo "Error: eval config 不存在: ${EVAL_CONFIG}" >&2; exit 1; }
[[ -f "${DATA_SOURCE}" ]] || { echo "Error: data-source 不存在: ${DATA_SOURCE}" >&2; exit 1; }
[[ -f "${SYSTEM_PROMPT}" ]] || { echo "Error: system-prompt 不存在: ${SYSTEM_PROMPT}" >&2; exit 1; }

GENERATION_MODEL=""
eval "$(python3 "${DIR}/eval_config.py" --config "${EVAL_CONFIG}" --shell-export)"
[[ -n "${CLI_WORKERS}" ]] && WORKERS="${CLI_WORKERS}"
[[ -n "${CLI_MAX_CASES}" ]] && MAX_CASES="${CLI_MAX_CASES}"
[[ -n "${CLI_EVAL_MODEL}" ]] && EVAL_MODEL="${CLI_EVAL_MODEL}"
[[ -n "${CLI_GENERATION_MODEL}" ]] && GENERATION_MODEL="${CLI_GENERATION_MODEL}"
[[ -n "${CLI_GROUP_ID}" ]] && GROUP_ID="${CLI_GROUP_ID}"

if [[ -n "${CLI_OUTPUT_DIR}" ]]; then
  OUTPUT_DIR="$(resolve_path "${CLI_OUTPUT_DIR}")"
else
  OUTPUT_DIR="$(dirname "${SYSTEM_PROMPT}")"
fi
mkdir -p "${OUTPUT_DIR}"

S1=(
  python3 "${DIR}/step1_generate_answers.py"
  --output-dir "${OUTPUT_DIR}"
  --data-source "${DATA_SOURCE}"
  --system-prompt "${SYSTEM_PROMPT}"
  --group-id "${GROUP_ID}"
  --workers "${WORKERS}"
  --max-cases "${MAX_CASES}"
)
[[ -n "${GENERATION_MODEL}" ]] && S1+=(--generation-model "${GENERATION_MODEL}")

S2=(
  python3 "${DIR}/step2_critic_eval.py"
  --answers-dir "${OUTPUT_DIR}"
  --output-dir "${OUTPUT_DIR}"
  --group-id "${GROUP_ID}"
  --workers "${WORKERS}"
  --eval-model "${EVAL_MODEL}"
  --max-cases "${MAX_CASES}"
)

echo "=== runner_eval Step1 ==="
echo "  data-source:   ${DATA_SOURCE}"
echo "  system-prompt: ${SYSTEM_PROMPT}"
echo "  output-dir:    ${OUTPUT_DIR}"
echo "  workers:       ${WORKERS}"
echo "  eval-model:    ${EVAL_MODEL}"
"${S1[@]}"
echo "=== runner_eval Step2 ==="
"${S2[@]}"
echo "=== runner_eval done: ${OUTPUT_DIR}/${GROUP_ID}_eval_${EVAL_MODEL}.jsonl ==="
