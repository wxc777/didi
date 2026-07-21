# monitor-task-automation

> 长时任务自动监控 — 轮询日志和 PID，飞书报告进度与终态，成功后可继续接力下一步。

## 一句话介绍

为数据合成、评测、训练、批处理等长时任务启动独立 `task_monitor`，自动检查运行状态、沉淀成果与日志问题，并通过飞书卡片通知结果。

## 适用场景

| 场景 | 产出 |
|------|------|
| 数据合成 | 样本数、输出文件、错误日志、终态报告 |
| RAG 评测 | 指标表格、评测结果 JSON、失败原因摘要 |
| 模型训练 | 运行时长、阶段进度、warning/error 样例 |
| 离线批处理 | PID 存活状态、日志增量、成果目录检查 |
| 自动接力 | 当前任务成功后启动评测、检查或下游 monitor |

## 核心能力

### 监控对象

| 对象 | 说明 |
|------|------|
| 日志文件 | 读取新增日志行，识别阶段、成功标记和失败标记 |
| PID 文件 | 判断任务进程是否仍在运行 |
| 输出目录 | 提取成果文件、指标 JSON、样本数等 artifact |
| 下游步骤 | 仅在当前任务成功后执行 on-success 接力 |

### 通知能力

- 默认终态通知，按需开启每次轮询通知
- 飞书 interactive 卡片 + Markdown 正文
- 终态报告包含运行结果、执行成果、日志问题三块
- LLM 摘要失败时可回退到模板化报告

### 模板项目

如果目标工作区还没有 `task_monitor/`，skill 会用内置模板 bootstrap 一个最小可运行项目；如果已有项目，则只补齐必要目录，不覆盖已有配置。

## 工作流程

```
1. 收集配置    → 任务名、日志路径、PID、输出目录、轮询间隔
2. 准备项目    → 在目标工作区创建或复用 task_monitor/
3. 识别类型    → generate-testset / run-eval / custom
4. 展示摘要    → 用户确认 job 配置和通知策略
5. 后台启动    → nohup task-monitor start
6. 终态通知    → 飞书报告结果，成功后按需接力
```

## 快速使用

在 Agent 对话中直接说：

```text
用 monitor-task-automation 监控这个 generate_testset.log，完成后飞书通知
```

或带接力任务：

```text
监控 generate_testset.log，成功后自动跑 run_eval，并继续监控 run_eval.log
```

也可以指定频率：

```text
监控这个训练日志，每 5 分钟发一次进度，失败时总结错误原因
```

## 常用配置

| 配置 | 默认 | 说明 |
|------|------|------|
| 轮询间隔 | 15 分钟 | 可指定 `300`、`5m`、`1h` 等 |
| 每次轮询通知 | 否 | 开启后运行中也会发进度卡片 |
| Webhook | 读取目标项目配置 | 不把真实 webhook 写进 skill 仓库 |
| 任务类型 | 自动推断或 custom | 内置 `generate-testset`、`run-eval` 示例 |
| 成功后动作 | 无 | 可配置单步、多步或下游 monitor |

## 安全边界

- 不在 skill 仓库保存 webhook、API key 或其他密钥
- 失败任务不会执行任何成功后接力
- 日志、PID、输出目录应使用本机可读的绝对路径
- 短间隔加每次轮询通知会产生大量消息，默认使用较稳妥的 15 分钟

## 触发关键词

Agent 仅在以下情况启用本技能：

- 用户明确要求监控任务、日志或 PID
- 用户点名 `monitor-task-automation`
- 用户要求长时任务完成后飞书通知
- 用户要求任务成功后自动跑下一步

## 安装

```bash
# 一键安装全部技能
bash install-skills/scripts/install.sh

# 或单独安装
d-skills add ./monitor-task-automation -a cursor -g -y
```

安装后重启 IDE 或新开对话即可使用。
