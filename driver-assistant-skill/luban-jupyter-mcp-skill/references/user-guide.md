# Luban Jupyter MCP 用户指南

当需要向用户解释 Luban Jupyter MCP，或帮助用户写出更好的请求时，使用这份参考。

## 用户应提供什么

请用户提供相对于 Jupyter server root 的 notebook 路径、任务目标和约束。以下信息通常很有帮助：

- notebook 名称或路径，例如 `analysis.ipynb` 或 `notebooks/report.ipynb`。
- 目标单元格索引、章节标题，或相关代码的大致描述。
- agent 只需要检查 notebook，还是可以执行代码。
- 期望输出，例如图表、表格、修复后的错误、整理后的 notebook，或总结说明。
- 数据安全约束，例如哪些文件不能被覆盖。

## 首次使用前检查

每个对话第一次使用 Luban Jupyter MCP 前，agent 会先做一次静态检查：确认当前会话有 `mcp__jupyter` 工具、知道要连接哪个 notebook，并检查 Jupyter server 的连接方式是否合理。这个检查不会安装包、启动服务或执行 notebook 代码。

如果你正在配置 Jupyter STDIO provider，请准备好 Jupyter server URL、token、端口和 notebook 路径。若使用 Docker，在 macOS/Windows 上通常需要 `http://host.docker.internal:8888`；Linux Docker 通常需要 host network 并使用 `http://localhost:8888`。不要在不信任的环境里把生产 token 直接交给动态连接工具。

## 示例提示词

- “用 Luban Jupyter MCP 检查 `analysis.ipynb`，告诉我哪个单元格失败了。”
- “连接到 `notebooks/forecast.ipynb`，读取结构，并总结每个部分在做什么。”
- “调试 `modeling.ipynb` 的第 5 个单元格；可以运行临时探查代码，但修改 notebook 前请先问我。”
- “在数据加载部分后面添加一个可复现的分析单元格，并执行它。”
- “创建一个名为 `eda.ipynb` 的新 notebook，并添加用于探索这个 CSV 的起始单元格。”

## Notebook 状态与内核状态

notebook 文件保存单元格、Markdown、代码、元数据和已保存输出。内核保存实时变量、import 状态、包状态和执行历史。一个 notebook 文件看起来可能是正确的，但内核状态已经过期；内核里也可能存在没有保存进 notebook 的临时变量。

为了保证可复现性，请让 agent 把重要的 import、赋值和环境设置写进 notebook 单元格。临时检查可以只在内核里运行，不保存到 notebook。

## 需要确认的操作

agent 应在以下操作前向用户确认：

- 删除单元格。
- 重启内核。
- 安装包。
- 运行会改变文件或环境状态的 shell 命令。
- 执行可能覆盖数据、删除数据、发送网络请求，或运行时间很长的代码。

## pip 源排障

如果安装依赖时遇到代理错误、无法连接 pip 服务器、网络超时，或下载速度过慢，可以迁移到公司 pip 源。可使用以下 pip 配置：

```ini
[global]
index-url = http://didiyum.sys.xiaojukeji.com/didiyum/pip/simple/
trusted-host = didiyum.sys.xiaojukeji.com
```

## 推荐请求模板

```text
使用 Luban Jupyter MCP 处理 notebook <路径>。我的目标是 <目标>。重点关注 <单元格或章节>。你可以 <只检查 / 执行代码 / 修改 notebook>。在执行 <具体风险操作> 前请先问我。
```
