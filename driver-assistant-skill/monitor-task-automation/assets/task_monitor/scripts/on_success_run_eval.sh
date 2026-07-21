#!/usr/bin/env bash
# Chain script: after generate-testset succeeds, start rag_eval_v2 in background.
# Outputs TASK_MONITOR_CHAIN JSON on the last line for task_monitor chain_monitor.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
EVAL_DIR="${WORKSPACE_ROOT}/evalstation/rag_eval_v2"
SYNTHETIC_OUT="${WORKSPACE_ROOT}/rag_synthetic/output"

cd "${EVAL_DIR}"

LATEST_RUN=$(ls -d "${SYNTHETIC_OUT}"/[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]_[0-9][0-9][0-9][0-9][0-9][0-9] 2>/dev/null | sort -r | head -1)
EVALSET="${LATEST_RUN}/evalset.jsonl"
if [[ ! -f "${EVALSET}" ]]; then
  echo "未找到 evalset.jsonl，请先在 rag_synthetic 完成 generate-testset" >&2
  exit 1
fi

if [[ -n "${OUTPUT_DIR:-}" ]]; then
  expected="${OUTPUT_DIR}"
  if [[ "${LATEST_RUN}" != "${expected}" && "${LATEST_RUN}" != "$(readlink -f "${expected}" 2>/dev/null || echo "${expected}")" ]]; then
    echo "WARN: LATEST_RUN=${LATEST_RUN} differs from monitored output_dir=${OUTPUT_DIR}" >&2
  fi
fi

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUT_DIR="output/rag/${TIMESTAMP}"
LOG_FILE="${OUT_DIR}/logs/run_eval.log"
mkdir -p "$(dirname "${LOG_FILE}")"
: > "${LOG_FILE}"

nohup python main.py run \
  --input "${EVALSET}" \
  --timestamp "${TIMESTAMP}" \
  --knowledge-base online \
  --rag-workers 8 \
  --recall-methods dense,bm25 \
  --topk 5 \
  --timeout 120 \
  --resumable \
  --sample-concurrency 16 \
  --llm-concurrency 64 \
  --context-concurrency 8 \
  >> "${LOG_FILE}" 2>&1 &

PID=$!
echo "${PID}" > "${OUT_DIR}/logs/run_eval.pid"
echo "PID=${PID}  OUT_DIR=${OUT_DIR}  EVALSET=${EVALSET}  日志=${LOG_FILE}"

ABS_OUT_DIR="$(cd "${OUT_DIR}" && pwd)"
ABS_LOG_FILE="${ABS_OUT_DIR}/logs/run_eval.log"
ABS_PID_FILE="${ABS_OUT_DIR}/logs/run_eval.pid"
echo "TASK_MONITOR_CHAIN={\"log_path\":\"${ABS_LOG_FILE}\",\"pid_path\":\"${ABS_PID_FILE}\",\"output_dir\":\"${ABS_OUT_DIR}\"}"
