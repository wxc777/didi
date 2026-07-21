---
name: monitor-task-automation
description: Starts the task_monitor project to poll any long-running task log/PID and send Feishu webhook reports (progress and final LLM summary). If the target workspace has no task_monitor project, first bootstrap one from this skill's bundled template. Supports on_success command chaining and downstream monitor. Invoke only when the user explicitly asks to monitor a task or names this skill.
---

# Monitor Task Automation

启动目标工作区的 `task_monitor/` 独立项目，轮询**任意**长时任务的日志与 PID；可选每次轮询发送进度报告；终态时 LLM 生成含运行结果、执行成果、日志问题的完整报告，经 **Feishu Markdown 卡片** webhook 通知后监控进程退出。若目标工作区没有 `task_monitor/`，先用本 skill 内置模板构建一个最小可运行项目。

**成功后可选接力**：按顺序执行一个或多个接力步骤（shell/脚本）；长时步骤可启动下游 `task-monitor`，剩余步骤自动写入下游配置。**当前任务失败时不执行任何接力。**

**Invocation rule:** 仅当用户明确要求监控任务或点名此 skill 时调用。不要从上下文自动触发。

**Environment rule:** 需要 Shell 权限；日志/PID 路径须为本机可读（通常为 NFS 绝对路径）。不要求 Agents Window / Cursor Automations。

## Workflow

```
用户调用 skill
  → 收集配置（含可选 on_success / chain_monitor）
  → 确认 workspace_root 并确保 task_monitor/ 存在
  → 推断或询问 task_type / custom markers
  → 展示 job 摘要表
  → 用户确认
  → 写入 task_monitor/runs/{slug}.yaml
  → pip install -e {workspace}/task_monitor（若未安装）
  → nohup task-monitor start ...
  → 回报 monitor PID、status/stop 命令
```

## Step 1 — 收集配置

用 `AskQuestion` 收集缺失项；其余可对话式询问。

| 字段 | 必填 | 说明 |
|------|------|------|
| Task name | 是 | 短标签，如 `monitor-train-20260622` |
| Log file path | 是 | 绝对路径 |
| PID file path | 否 | 默认同目录 `{log_stem}.pid` |
| Output dir | 视情况 | 成果文件目录；eval / 自定义 artifact 需要 |
| Task type | 推断或问 | 内置 profile 或 `custom` |
| Poll interval | 否 | **默认 900 秒（15 分钟）**；用户可指定任意秒数或 `15m`/`1h` |
| Notify each poll | 否 | 默认 `false`；`true` = 每次检查发进度 webhook |
| Webhook URL | 否 | 默认从 `task_monitor/config/default.yaml` 读取 |
| On success action | 否 | 无 / 单步命令 / **多步列表** / 多步含下游监控 |
| Next steps | 视情况 | 一个或多个命令；可粘贴 README 片段或选用内置脚本 |
| Chain monitor task_type | 视情况 | 如 `run-eval`（某步为长时任务时加在该 step 上） |
| Workspace root | 视情况 | 模板替换用，默认从 log_path 推断 |

## Step 0 — 确保 task_monitor 项目存在

先确定 `workspace_root`：

- 用户显式提供时使用该路径。
- 否则优先用 `log_path` 向上查找已存在的 `task_monitor/`、`rag_synthetic/`、`evalstation/` 等项目根；无法可靠判断时必须询问用户。
- 不要把 skill 安装目录当成业务工作区。

在写 job 前运行本 skill 自带 bootstrap：

```bash
python scripts/bootstrap_task_monitor.py --workspace-root "{{WORKSPACE_ROOT}}"
```

行为：

- 若 `{workspace}/task_monitor/pyproject.toml` 已存在，只校验项目并补齐缺失的 `runs/` 或占位 `config/default.yaml`，不覆盖已有文件。
- 若 `{workspace}/task_monitor/` 不存在，从 `assets/task_monitor/` 复制安全模板并创建 `runs/`、`config/default.yaml`。
- 若 `{workspace}/task_monitor/` 已存在但不是 task-monitor 项目，立即停止并让用户确认，避免覆盖业务目录。
- 若 bootstrap 输出 `NEEDS_CONFIG`，在真实发送通知前要求用户提供 job 级 `webhook_url`，或先编辑 `{workspace}/task_monitor/config/default.yaml`。不要把真实 webhook/API key 写进本 skill 仓库。

**Task type 推断（日志文件名）：**

- `generate_testset.log` → `generate-testset`
- `run_eval.log` → `run-eval`
- 其他 → `custom`（询问 `success_markers`、成果文件 glob/字段）

**on_success 推断规则：**

- `task_type: generate-testset` 且用户说「完成后跑评测 / run_eval / 自动下一步」→ 默认 `task_monitor/scripts/on_success_run_eval.sh` + `chain_monitor.task_type: run-eval`
- 用户粘贴 shell 片段 → 写入 `on_success.steps[].shell` 或保存为脚本后引用 `script`
- 用户给出**多个**后续任务 → 写入 `on_success.steps` 列表，逐步执行；带 `chain_monitor` 的 step 会把**后续 steps** 传给下游 monitor
- 用户未提及接力 → 不写 `on_success` 块

**Custom 任务额外收集：**

- `success_markers`：字符串列表
- `failure_markers`：可选，默认 `Traceback` / `FATAL`
- `artifacts`：如 `glob_json`、`grep_field`、`file_stat`（见 [`task_monitor/README.md`](task_monitor/README.md)）
- `stage_patterns`：可选，进度阶段识别

## Step 2 — Task profiles

读取目标工作区的 `task_monitor/config/task-profiles.yaml` 获取 success markers、artifact 规则、issue 扫描配置、**notify_template**。

内置 notify 模板（目标工作区 `task_monitor/config/notify-templates/`）：

| task_type | notify_template | 项目 |
|-----------|-----------------|------|
| `generate-testset` | `rag_synthetic` | rag_synthetic 数据合成 |
| `run-eval` | `rag_eval_v2` | rag_eval_v2 RAG 评测 |

内置 profile 仅为示例；**可监控任意项目任务**，不限 `rag_synthetic`。

## Step 3 — 展示 job 摘要表

用户确认前展示（plain language，无 YAML 块）：

| 项 | 值 |
|----|-----|
| Job 名称 | `monitor-{slug}` |
| Task type | `generate-testset` / `run-eval` / `custom` |
| 日志 / PID / 输出目录 | 绝对路径 |
| 轮询间隔 | 默认 15 分钟或用户指定 |
| 每次轮询通知 | 是 / 否 |
| 成功后动作 | 无 / 单步 / **N 步列表**（**仅成功时触发；失败则跳过**） |
| 是否接力监控 | 某步含 `chain_monitor` 时 / 否 |
| 下游 monitor 命名 | `monitor-run-eval-{timestamp}` 等 |
| 通知格式 | Feishu Markdown 卡片（`lark_md`） |
| 通知模板 | `rag_synthetic` / `rag_eval_v2`（随 task_type 自动匹配） |
| LLM | `config/default.yaml` 中的 model |
| Webhook | URL 或「使用默认」 |

## Step 4 — 写入 job 配置并启动

Job 文件路径：`{workspace}/task_monitor/runs/{slug}.yaml`

模板：

```yaml
name: {{TASK_NAME}}
task_type: {{TASK_TYPE}}
log_path: {{LOG_PATH}}
pid_path: {{PID_PATH}}          # 可省略
output_dir: {{OUTPUT_DIR}}      # 视需要
workspace_root: {{WORKSPACE_ROOT}}   # 可选，模板替换用
poll_interval_seconds: {{INTERVAL_SECONDS}}
notify_each_poll: {{true|false}}
webhook_url: null               # 或用户 URL
custom:                         # 仅 task_type=custom 或覆盖内置项
  success_markers: [...]
  artifacts: [...]

# 可选：仅当前任务 success 时按序执行（单步写法仍兼容）
on_success:
  steps:
    - name: run-eval
      script: {{WORKSPACE}}/task_monitor/scripts/on_success_run_eval.sh
      chain_monitor:
        task_type: run-eval
        name_template: monitor-run-eval-{timestamp}
        poll_interval_seconds: {{INTERVAL_SECONDS}}
        notify_each_poll: false
    - name: post-check
      shell: echo "eval started"
```

启动命令（项目根 = `{workspace}/task_monitor`）：

```bash
python scripts/bootstrap_task_monitor.py --workspace-root "{{WORKSPACE_ROOT}}"
python -m pip install -e "{{WORKSPACE_ROOT}}/task_monitor" --no-build-isolation
cd "{{WORKSPACE_ROOT}}/task_monitor"
mkdir -p runs
nohup task-monitor start --config runs/{{slug}}.yaml \
  >> runs/{{slug}}.monitor.log 2>&1 &
```

若用户要求先试跑：`task-monitor start --config runs/{{slug}}.yaml --once --dry-run-notify --foreground`

**回报用户：**

- Monitor 后台 PID（或 `runs/{{slug}}.monitor.log` 路径）
- `task-monitor status --config runs/{{slug}}.yaml`
- `task-monitor stop --config runs/{{slug}}.yaml`
- 说明：终态 webhook 发送后监控进程自动退出；`notify_each_poll=true` 时运行中也会发进度报告
- 若配置了 `on_success.steps`：说明**仅成功时**按序执行；含 `chain_monitor` 的 step 完成后，剩余 steps 由下游 monitor 继续

## Step 5 — 应用配置

LLM 与默认 webhook 在目标工作区 `task_monitor/config/default.yaml`（从 `default.yaml.example` 复制）。**仅 yaml 配置，不用环境变量覆盖 api_key。**

默认 webhook（job 未指定时使用）由 `task_monitor/config/default.yaml` 提供；本 skill 仓库不保存具体 webhook URL。

## 报告规范

通知以**飞书 interactive 卡片 + lark_md** 发送（非纯 text）。标题在卡片 header，正文为 Markdown。

### 进度报告（`notify_each_poll: true`）

标题：`【任务进度】{task_name} — 第 {n} 次检查`（模板 `progress.title`）

含：运行中状态、阶段、耗时、新增日志行、ERROR/WARNING 累计、最近 meaningful 日志、已有成果。

### 终态报告

标题：`【任务完成】{task_name} — 成功/失败`（模板 `final.title`）

三块：**运行结果** / **执行成果**（评测分数、样本数、输出文件等）/ **日志问题**（ERROR 样例、Traceback、issue_patterns）。

- `rag_synthetic` 模板额外突出：样本数、evalset 行数/路径
- `rag_eval_v2` 模板额外突出：评测指标表格（`metrics_mean`）

失败且配置了 `on_success` 时，终态报告末尾追加：`失败任务已跳过下一步接力。`

### 接力通知

使用模板 `chain_success` / `chain_failed` / `chain_complete` 等（若 profile 有 notify_template）。

- 成功启动下游 monitor：`【任务接力】{parent} → {child}` + 日志/配置路径
- on_success 失败或 manifest 缺失：`【任务接力失败】...`

LLM 失败或未启用（`--no-llm`）时 `task_monitor` 用 YAML 模板 fallback，仍包含三块 Markdown。

## House rules

- 不要在仓库中写入 webhook 密钥；job yaml 中 `webhook_url: null` 即可。
- 日志/PID 使用绝对路径（NFS）。
- 高频 `notify_each_poll` + 短 interval 会产生大量 webhook；默认 15 分钟并提示用户。
- 不要创建 Cursor Automations；本 skill 只操作 `task_monitor` CLI。
- **失败不接力**：`detection.status != success` 时绝不写/执行 `on_success`。

## Examples

**用户：** 帮我监控 generate_testset.log，完成后飞书通知

1. 推断 `generate-testset`，默认 15 分钟，不每次通知
2. 写 job yaml → nohup start

**用户：** 监控 generate_testset.log，完成后自动跑 rag_eval_v2，再执行 post-check

1. 写 `on_success.steps`：第一步 `on_success_run_eval.sh` + `chain_monitor`；第二步 `shell: echo ...`
2. `nohup task-monitor start ...`
3. 回报：第一步成功后启动 run_eval monitor，post-check 写入下游 yaml、在 eval 成功后再跑

**用户：** 监控 generate_testset.log，完成后自动跑 rag_eval_v2 并继续监控 run_eval.log

1. 写单步或 `steps` 首步：`on_success.script` + `chain_monitor`
2. `nohup task-monitor start ...`
3. 回报：当前 monitor PID + 下游 monitor 将在**成功**后自动创建

**用户：** 监控训练日志，每 5 分钟发进度

1. `poll_interval_seconds: 300`，`notify_each_poll: true`
2. `task_type: custom`，收集 success_markers 与 metrics.json artifact

**用户：** 监控 run_eval.log，终态要评测分数

1. `task_type: run-eval`，指定 `output_dir`
2. 终态报告自动读 `*_eval_result.json`

## Reference

- 项目文档：目标工作区 `task_monitor/README.md`
- Profile 定义：目标工作区 `task_monitor/config/task-profiles.yaml`
- 通知模板：目标工作区 `task_monitor/config/notify-templates/`（`rag_synthetic.yaml`、`rag_eval_v2.yaml`）
- 内置接力脚本：目标工作区 `task_monitor/scripts/on_success_run_eval.sh`
