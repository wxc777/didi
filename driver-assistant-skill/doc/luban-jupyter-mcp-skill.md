# luban-jupyter-mcp-skill

> Luban Jupyter MCP 工作流 — 连接、检查、编辑和执行 notebook，让 Agent 通过工具操作而不是手改 JSON。

## 一句话介绍

指导 Agent 使用 `mcp__jupyter` 工具处理 Jupyter Notebook：先连接 notebook、读取结构，再按任务插入、移动、执行或调试单元格，保证 notebook 变更可追踪、可复现。

## 适用场景

| 场景 | 示例 |
|------|------|
| 检查 notebook | 读取结构，说明每个章节和单元格在做什么 |
| 调试失败单元格 | 查看输出和 traceback，定位依赖或环境问题 |
| 添加分析 | 插入 Markdown 说明和可执行代码单元格 |
| 执行实验 | 运行已有单元格或新增单元格，收集输出 |
| 教用户使用 MCP | 给出 notebook 路径、目标、权限边界的提示词模板 |

## 核心能力

### 工具化操作

| 任务 | 工具思路 |
|------|----------|
| 激活 notebook | 使用 `use_notebook` 连接已有文件或创建新文件 |
| 查看结构 | 使用 `read_notebook` brief 格式读取整体轮廓 |
| 读取细节 | 使用 `read_cell` 或 detailed 格式读取目标单元格 |
| 添加内容 | 使用 `insert_cell` 或 `insert_execute_code_cell` |
| 执行代码 | 使用 `execute_cell` 或临时 `execute_code` |
| 调整结构 | 使用 `move_cell`、`delete_cell`、`restart_notebook` |

### 可复现约定

- notebook 单元格是持久记录，重要 import、赋值和环境设置应写入单元格
- `execute_code` 只用于临时探查，不承载后续 notebook 依赖
- 修改前先读取相邻单元格，保持已有风格和顺序
- 汇报结果时说明单元格索引、输出和错误信息

## 工作流程

```
1. 静态检查    → 确认 MCP 工具、notebook 路径、Jupyter server 配置
2. 激活文件    → connect 既有 notebook 或按用户要求 create 新 notebook
3. 读取结构    → brief 概览，再读取相关单元格详情
4. 最小操作    → 插入、执行、移动或调试目标单元格
5. 汇报结果    → 单元格索引、输出、错误和后续建议
```

## 快速使用

```text
用 luban-jupyter-mcp-skill 检查 notebooks/analysis.ipynb，告诉我哪个单元格失败了
```

```text
连接到 notebooks/forecast.ipynb，读取结构，并总结每个部分在做什么
```

```text
在数据加载部分后面添加一个可复现的 EDA 单元格，可以执行代码，但删除单元格前先问我
```

### 推荐请求模板

```text
使用 Luban Jupyter MCP 处理 notebook <路径>。
目标是 <目标>。
重点关注 <单元格或章节>。
你可以 <只检查 / 执行代码 / 修改 notebook>。
在执行 <具体风险操作> 前请先问我。
```

## 安全边界

- 不直接编辑 `.ipynb` JSON
- 首次使用前做静态检查，不安装包、不启动服务、不执行 notebook 代码
- 删除单元格、重启内核、安装依赖、运行会改文件的 shell 命令前先确认
- 动态连接 Jupyter server 可能暴露 token，生产环境需谨慎

## 触发关键词

Agent 在以下情况会自动启用本技能：

- 连接或创建 Jupyter Notebook
- 检查 notebook 结构、单元格、输出
- 插入、移动、删除或执行 notebook 单元格
- 调试失败单元格或重启内核
- 用户提到 Luban Jupyter MCP、`mcp__jupyter`

## 安装

```bash
# 一键安装全部技能
bash install-skills/scripts/install.sh

# 或单独安装
d-skills add ./luban-jupyter-mcp-skill -a cursor -g -y
```

安装后重启 IDE 或新开对话，并确保 Jupyter MCP server 已配置。
