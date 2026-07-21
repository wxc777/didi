---
name: luban-jupyter-mcp-skill
description: 指导 coding agent 和用户通过 Luban Jupyter MCP 使用 mcp__jupyter 工具完成 notebook 工作流。适用于连接或创建 Jupyter notebook、检查 notebook 结构、读取单元格、插入或移动单元格、执行 notebook 代码、调试失败单元格、重启内核、解释 notebook 状态，或教用户如何提出 Luban Jupyter MCP 相关请求。
---

# Luban Jupyter MCP

## 核心流程

在存在可用 Jupyter server 和 notebook 上下文时，使用 `mcp__jupyter` 工具处理 notebook，不要直接编辑 `.ipynb` JSON。

1. 每个对话首次使用本 skill 时，先完成“首次调用前静态检查”。
2. 再用 `use_notebook` 激活 notebook。
   - 对已有 notebook 使用 `mode: "connect"`。
   - 只有当用户明确要新建 notebook 时，才使用 `mode: "create"`。
   - 同时提供 `notebook_name` 和 `notebook_path`；路径相对于 Jupyter server root。
3. 编辑或执行前，先用 `read_notebook` 的 `brief` 格式读取结构。
4. 对目标单元格，用 `read_cell` 或 `read_notebook` 的 `detailed` 格式读取完整内容。
5. 根据任务选择最小、最直接的工具。
6. 总结 notebook 变更和执行结果时，说明单元格索引、输出，以及工具返回的错误信息。

当用户询问如何使用 Luban Jupyter MCP、需要提示词示例，或需要理解该提供哪些信息时，读取 `references/user-guide.md`。

## 首次调用前静态检查

每个对话第一次准备调用任何 `mcp__jupyter` 工具前，执行一次静态检查。静态检查只做确认和读取，不安装包、不启动服务、不运行 notebook 代码、不泄露 token。依据 Jupyter STDIO provider 文档：https://jupyter-mcp-server.datalayer.tech/providers/jupyter-stdio/

1. 确认当前会话已暴露 `mcp__jupyter` 工具命名空间，并且至少包含本 skill 使用的核心工具：`use_notebook`、`read_notebook`、`read_cell`、`insert_cell`、`insert_execute_code_cell`、`execute_cell`、`execute_code`、`move_cell`、`delete_cell`、`restart_notebook`。
2. 确认用户是否已经提供 notebook 目标信息：`notebook_name`、`notebook_path`，以及是连接已有 notebook 还是创建新 notebook。缺少时先询问，不要猜测路径。
3. 如果能看到 MCP 客户端配置，确认 server 名称为 `jupyter`，并使用 STDIO provider 的 `uvx` 或 Docker 启动方式：
   - `uvx` 快速配置应调用 `jupyter-mcp-server@latest`。
   - Docker 配置应使用 `datalayer/jupyter-mcp-server:latest`，macOS/Windows 通常用 `http://host.docker.internal:8888`，Linux Docker 通常需要 `--network=host` 并使用 `http://localhost:8888`。
4. 确认连接变量采用以下一种模式：
   - 简化模式：`JUPYTER_URL`、`JUPYTER_TOKEN`，可选 `ALLOW_IMG_OUTPUT`。
   - 文档/运行时分离模式：`DOCUMENT_URL`、`DOCUMENT_TOKEN`、`DOCUMENT_ID`、`RUNTIME_URL`、`RUNTIME_TOKEN`，可选 `ALLOW_IMG_OUTPUT`。
5. 如果用户在排查环境或首次配置，提醒他们 JupyterLab 环境需要 `jupyterlab==4.4.1`、`jupyter-collaboration==4.0.2`、`jupyter-mcp-tools>=0.1.4`、`ipykernel`、`pycrdt`，并确认 JupyterLab 已用匹配端口和 token 启动。
6. 如果需要动态连接 Jupyter server，提醒用户这会把 Jupyter token 提供给 LLM；生产环境不建议这样做。用户确认后，再按当前可用工具能力继续。
7. 静态检查失败时，停止调用 Luban Jupyter MCP 工具，并用最小信息告诉用户缺少什么：工具未暴露、notebook 路径缺失、Jupyter server 未配置、token/端口不匹配，或 Docker 主机地址不适配。

## 工具选择

| 任务 | 工具 | 使用场景 |
| --- | --- | --- |
| 激活 notebook | `use_notebook` | 开始任何 notebook 工作流，或切换当前激活的 notebook。 |
| 检查 notebook | `read_notebook` | 获取整体结构、分页查看大型 notebook，或读取指定范围的详细内容。 |
| 检查单个单元格 | `read_cell` | 需要某个单元格的源码、元数据、执行次数或输出。 |
| 插入代码或 Markdown | `insert_cell` | 添加内容但不立即执行。 |
| 插入并执行代码 | `insert_execute_code_cell` | 添加可复现的代码单元格，并立即收集输出。 |
| 执行已有单元格 | `execute_cell` | 重新运行属于 notebook 工作流的既有代码。 |
| 执行临时代码 | `execute_code` | 运行 magic 命令、shell 命令、性能分析、快速计算，或临时查看已有变量，不保存为单元格。 |
| 调整 notebook 顺序 | `move_cell` | 移动单元格，同时保留元数据和输出。 |
| 删除单元格 | `delete_cell` | 用户意图明确后，删除指定单元格。 |
| 重置状态 | `restart_notebook` | 内核状态过期、损坏，或用户明确要求时重启内核。 |

## 执行规则

- 将 notebook 单元格视为持久记录。需要可复现的代码，应通过 `insert_cell` 或 `insert_execute_code_cell` 放进 notebook 单元格；已有的持久单元格用 `execute_cell` 执行。
- 将 `execute_code` 视为临时内核草稿区。只用它执行 `%timeit`、`%pip`、`!shell`、临时 `print`、变量检查和小型计算。
- 不要用 `execute_code` 做后续 notebook 单元格依赖的 import、赋值、数据修改或环境设置；这些内容应写入 notebook 单元格。
- 破坏性或会改变环境的操作要先确认：删除单元格、重启内核、安装包、执行会修改文件的 shell 命令，或运行可能覆盖用户数据的代码。
- 使用 `%pip`、`!pip` 或其它方式安装依赖时，如果输出提示代理错误、无法连接 pip 服务器、网络超时，或下载速度过慢，提醒用户迁移到公司 pip 源。除非用户明确确认，不要擅自修改用户的 pip 配置：

  ```ini
  [global]
  index-url = http://didiyum.sys.xiaojukeji.com/didiyum/pip/simple/
  trusted-host = didiyum.sys.xiaojukeji.com
  ```

- 对长时间运行的单元格，在需要进度反馈时使用 `execute_cell`，设置 `stream: true` 和合理的 `progress_interval`。
- 保持 notebook 顺序和意图。执行 `move_cell` 或 `delete_cell` 前，重新读取当前索引，因为之前的编辑会改变单元格编号。
- 报告错误时说明失败单元格索引，并概括相关 traceback 或输出。不要省略能解释失败原因的部分输出。

## 常见工作流

### 分析已有 notebook

1. 使用 `mode: "connect"` 调用 `use_notebook`。
2. 使用 `response_format: "brief"` 调用 `read_notebook`，读取足够的结构信息。
3. 对可疑或相关单元格，使用 `read_cell` 或详细格式的 `read_notebook`。
4. 用单元格索引说明发现，并给出简洁的下一步建议。

### 调试失败单元格

1. 激活 notebook，并读取 notebook 概览。
2. 使用 `include_outputs: true` 读取失败单元格。
3. 如果失败依赖上游状态，检查相关上游单元格。
4. 只把 `execute_code` 用于临时探查，例如检查变量 shape 或已安装版本。
5. 将持久修复添加为新的 notebook 单元格；如需替换过时内容，先插入修正后的单元格，并在确认后删除旧单元格；然后用 `execute_cell` 运行受影响单元格。

### 添加可复现分析

1. 读取相邻单元格，匹配 notebook 的风格和依赖关系。
2. 需要说明时，用 `insert_cell` 插入 Markdown 解释。
3. 用 `insert_execute_code_cell` 插入并执行代码。
4. 总结新增单元格索引和输出。

### 向用户解释 Luban Jupyter MCP

读取 `references/user-guide.md`，然后用面向用户的语言回答。重点说明 notebook 路径、目标单元格、期望结果，以及是否只检查还是也可以执行代码。
