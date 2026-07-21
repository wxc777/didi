# Task Monitor

通用长时任务监控：轮询日志与 PID，可选每次轮询发送进度报告；任务结束时通过 LLM 生成含**运行结果 / 执行成果 / 日志问题**三块的完整报告，并经 Feishu webhook 通知。

不限于 `rag_synthetic`——任意任务只需提供日志路径与 task profile（内置或 custom）。

## 安装

```bash
cd task_monitor
cp config/default.yaml.example config/default.yaml   # 编辑 LLM 与 webhook
python -m pip install -e . --no-build-isolation
```

## 快速开始

1. 编写 job 配置（或由 `monitor-task-automation` skill 生成）：

```yaml
name: monitor-my-job-20260622
task_type: custom
log_path: /abs/path/to/job.log
pid_path: /abs/path/to/job.pid          # 可选，默认同目录 {log_stem}.pid
output_dir: /abs/path/to/output         # 成果文件目录
poll_interval_seconds: 900              # 默认 15 分钟
notify_each_poll: false                 # true = 每次轮询发进度 webhook
webhook_url: null                       # 缺省用 default.yaml
custom:
  success_markers: ["Training complete"]
  failure_markers: ["Traceback", "FATAL"]
  artifacts:
    - type: glob_json
      glob: "{output_dir}/metrics.json"
      fields: ["accuracy", "loss"]
```

2. 启动监控：

```bash
task-monitor start --config runs/my-job.yaml --foreground
# 或后台（skill 默认）：
nohup task-monitor start --config runs/my-job.yaml >> runs/my-job.monitor.log 2>&1 &
```

3. 查看 / 停止：

```bash
task-monitor status --config runs/my-job.yaml
task-monitor stop --config runs/my-job.yaml
```

## CLI 选项

| 命令 | 说明 |
|------|------|
| `start --config PATH` | 启动监控，终态通知后自动退出 |
| `start --once` | 只轮询一次（仍 running 则退出） |
| `start --dry-run-notify` | 不发送 webhook，仅打印报告 |
| `start --no-llm` | 使用模板报告，不调用 LLM |
| `start --foreground` | 前台运行 |
| `status` / `stop` | 查看状态 / 停止监控进程 |

## 内置 Task Profile

见 [`config/task-profiles.yaml`](config/task-profiles.yaml)：

| Profile | 典型日志 | 成果 |
|---------|----------|------|
| `generate-testset` | `generate_testset.log` | 样本数、evalset.jsonl |
| `run-eval` | `run_eval.log` | `*_eval_result.json` 指标 |

新增任务类型：编辑 `task-profiles.yaml` 或使用 job 内 `custom` 块。

## Artifact 类型

| type | 说明 |
|------|------|
| `eval_result_json` | 读取 `*_eval_result.json` |
| `grep_field` | 从日志或文件 regex 提取 |
| `glob_json` | glob 匹配 JSON 字段 |
| `file_stat` | 文件大小 |
| `line_count` | jsonl 行数 |

## 报告内容

通知以**飞书 Markdown 卡片**（`lark_md`）发送，标题与正文分离，支持 **粗体**、列表、表格等格式。

**进度报告**（`notify_each_poll: true`）：巡检结论、当前阶段、耗时、进程状态、日志行数、ERROR/WARNING 概览、最近 meaningful 日志、已有成果。

**终态报告**：运行结果 + 执行成果 + 日志问题（含进程状态、日志行数、ERROR/WARNING 数量；不展开具体 ERROR/WARNING 日志文本）。`run-eval` 会把核心评测指标拆成固定字段展示，不直接发送原始指标字典或通用指标表格；当 ERROR >= 20 或 WARNING >= 50 且 LLM 启用时，会在日志问题下追加一段简要异常分析。

## 通知模板

模板位于 [`config/notify-templates/`](config/notify-templates/)，按 task profile 自动匹配：

| 模板 | task_type | 项目 |
|------|-----------|------|
| `rag_synthetic.yaml` | `generate-testset` | rag_synthetic 数据合成 |
| `rag_eval_v2.yaml` | `run-eval` | rag_eval_v2 RAG 评测 |

在 [`config/task-profiles.yaml`](config/task-profiles.yaml) 中为 profile 指定 `notify_template`；job 的 `custom.notify_template` 可覆盖。

模板字段说明：

- `progress` / `final`：进度与终态报告标题、Markdown 正文（`{job_name}`、`{artifacts_md}` 等占位符）
- `chain_*`：接力成功/失败/完成通知
- `header_color`：卡片头颜色（`progress` / `final_success` / `final_failed` / `chain`）
- 常用占位符：`{status_label}`、`{stage}`、`{duration}`、`{process_alive_label}`、`{pid}`、`{log_line_count}`、`{new_lines}`、`{issue_overview}`、`{meaningful_lines_md}`、`{issues_md}`
- `run-eval` 常用指标占位符：`{eval_sample_count}`、`{eval_context_precision}`、`{eval_context_recall}`、`{eval_answer_relevancy}`、`{eval_faithfulness}`、`{eval_response_quality}`、`{eval_rejection_accuracy}`、`{eval_latency_mean_ms}`、`{eval_latency_p90_ms}`、`{eval_fallback_overview}`、`{log_issue_analysis_md}`

自定义任务可在 job yaml 中指定：

```yaml
task_type: custom
custom:
  notify_template: rag_synthetic
  success_markers: ["done"]
```

模板终态报告默认以结构化字段为准；LLM 仅用于大量 ERROR/WARNING 时生成日志简析。`--no-llm` 时仅使用模板渲染。

## 成功后自动执行下一步（on_success）

当前任务**成功**时，可在终态 webhook 之后按顺序执行**一个或多个**接力步骤；每步可跑 shell/脚本，并可选启动下游 `task-monitor` 监控长时任务。

**失败时不执行任何接力**（不跑 shell、不启动 chain_monitor）。

### 单步（向后兼容）

```yaml
on_success:
  script: /nfs/.../leowu/task_monitor/scripts/on_success_run_eval.sh
  chain_monitor:
    task_type: run-eval
    name_template: monitor-run-eval-{timestamp}
```

### 多步列表（逐步执行）

```yaml
on_success:
  steps:
    - name: run-eval
      script: /nfs/.../leowu/task_monitor/scripts/on_success_run_eval.sh
      chain_monitor:
        task_type: run-eval
        name_template: monitor-run-eval-{timestamp}
        poll_interval_seconds: 900
        notify_each_poll: false

    - name: post-check
      shell: echo "eval chain started"

    - name: cleanup
      script: /nfs/.../scripts/cleanup.sh
```

也可用顶层字段 `on_success_steps:`（与 `on_success.steps` 等价）。

**执行规则：**

| 场景 | 行为 |
|------|------|
| 当前任务 `failed` | 跳过全部 steps |
| 某步 shell 失败 | 停止后续 steps，发失败 webhook |
| 某步无 `chain_monitor` | 立即执行下一步 |
| 某步有 `chain_monitor` | 启动下游 monitor，**剩余 steps 写入下游 job yaml**，由下游成功后继续 |

```yaml
name: monitor-generate-testset-20260622_230942
task_type: generate-testset
log_path: /nfs/.../rag_synthetic/output/20260622_230942/logs/generate_testset.log
pid_path: /nfs/.../rag_synthetic/output/20260622_230942/logs/generate_testset.pid
output_dir: /nfs/.../rag_synthetic/output/20260622_230942
workspace_root: /nfs/.../leowu
poll_interval_seconds: 900
```

### Manifest 约定

接力脚本最后一行输出 `TASK_MONITOR_CHAIN=` + JSON，供 `chain_monitor` 解析下游日志/PID/输出目录：

```bash
echo 'TASK_MONITOR_CHAIN={"log_path":"/abs/.../run_eval.log","pid_path":"/abs/.../run_eval.pid","output_dir":"/abs/.../output/rag/TIMESTAMP"}'
```

- shell 退出码非 0：不发接力通知中的下游 monitor
- 有 `chain_monitor` 但缺少有效 manifest：发 webhook 提示「命令已执行但未解析到监控路径」

### 模板变量

内联 `shell` 支持 `{output_dir}`、`{log_path}`、`{pid_path}`、`{job_name}`、`{workspace_root}`。

执行脚本时还会注入环境变量：`OUTPUT_DIR`、`WORKSPACE_ROOT`、`JOB_NAME`。

### 内置脚本

[`scripts/on_success_run_eval.sh`](scripts/on_success_run_eval.sh)：generate-testset 成功后启动 `evalstation/rag_eval_v2` 后台评测（对齐 README 611–643），并输出 `TASK_MONITOR_CHAIN`。

## 与 rag_synthetic 配合

后台跑 pipeline 后，监控同目录日志与 PID：

```bash
LOG_FILE="output/${TIMESTAMP}/logs/generate_testset.log"
# ... nohup run_pipeline.sh ... &
echo $! > "${OUT_DIR}/logs/generate_testset.pid"
```

Job 示例：

```yaml
name: monitor-generate-testset-20260621
task_type: generate-testset
log_path: /nfs/.../output/20260621_141239/logs/generate_testset.log
pid_path: /nfs/.../output/20260621_141239/logs/generate_testset.pid
output_dir: /nfs/.../output/20260621_141239
poll_interval_seconds: 900
```

也可在 Cursor 中调用 **monitor-task-automation** skill 自动生成并启动。

## 测试

```bash
pip install -e ".[dev]"
pytest
```
