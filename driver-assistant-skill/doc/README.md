# 司机助手 Agent Skills

> 面向 AI 编程 Agent 的技能集合，覆盖前端开发、文档配图、滴滴风格演示文稿、Cooper 协作、长时任务监控、Notebook 与 PDF 阅读等场景，帮助团队用自然语言驱动高质量产出。

**代码仓库**：[https://git.xiaojukeji.com/driver_agent/driver-assistant-skill](https://git.xiaojukeji.com/driver_agent/driver-assistant-skill)

## 提效 Skill 一览

| 技能 | 一句话介绍 | 适用场景 | 提效点 | 调用示例 | 文档 |
|------|------------|----------|--------|----------|------|
| **didi-frontend** | 滴滴风格前端操作系统，Token 驱动双主题，数据密集但透气 | 页面搭建、组件重构、数据看板、上线前质检 | 设计规范自动对齐，状态全覆盖，无需反复口头交代风格 | 「用 didi-frontend 重构这个页面」 | [详情](./didi-frontend.md) |
| **doc2fig** | 业务文档一键转汇报级配图，单 HTML 含 6–12 张截图级图表 | 技术 Review、季度汇报、方案评审、文档配图 | 替代 PPT/Figma 手工排版，分钟级出图，双主题开箱即用 | 「用 doc2fig 给这份文档做配图」 | [详情](./doc2fig.md) |
| **didi-latex-beamer** | 滴滴风格中文 Beamer，覆盖证据叙事、模板排版、编译和逐页验收 | 技术分享、答辩、项目复盘、算法与工程成果展示 | 复用品牌模板和原生组件，自动构建 PDF，并完成 1080p 全稿视觉回归 | 「用 didi-latex-beamer 创建中文技术汇报」 | [详情](./didi-latex-beamer.md) |
| **cooper-workflows** | 本地文档一键发布到 Cooper 知识库/空间，支持搜索读取与文件上传 | 技术文档同步、知识库维护、Cooper 协作 | 免手动复制粘贴，脚本化发布与批量同步 | 「把这份 md 发布到 Cooper 知识库」 | [详情](./cooper-workflows.md) |
| **monitor-task-automation** | 长时任务日志/PID 监控，飞书进度与终态报告，成功后可接力下一步 | 数据合成、评测、训练、批处理等长时任务 | 免手动盯日志，统一沉淀运行结果、成果文件与日志问题 | 「用 monitor-task-automation 监控这个任务」 | [详情](./monitor-task-automation.md) |
| **merge-master** | 先提交并按需推送当前分支改动，再安全合入 `origin/master` | 多人协作分支同步、合并冲突处理、提交前复核 | 先保护当前工作，再固化 fetch/merge/验证边界，避免误提交或误推送 | 「用 merge-master 把最新 master 合到当前分支」 | [详情](./merge-master.md) |
| **luban-jupyter-mcp-skill** | 通过 Luban Jupyter MCP 连接、检查、编辑与执行 Notebook | Notebook 调试、结构梳理、实验补充、教学说明 | 通过工具操作单元格，避免直接手改 `.ipynb` JSON | 「用 luban-jupyter-mcp-skill 检查这个 Notebook」 | [详情](./luban-jupyter-mcp-skill.md) |
| **pdf-reading-report** | PDF 解析、图表抽取、结构化分析与 LaTeX 阅读报告流水线 | 论文精读、报告解读、多 PDF 对比、阅读笔记 | 从 PDF 到 parsed JSON、分析资产和可分享报告一站完成 | 「用 pdf-reading-report 读这篇论文并生成报告」 | [详情](./pdf-reading-report.md) |
| **install-skills** | 一条命令将本仓库技能同步到多个 AI Agent 平台 | 首次接入、技能更新、多 IDE 部署 | 免手动复制配置，自动发现新 skill，支持 Cursor / Claude Code 等 | `bash install-skills/scripts/install.sh` | [详情](./install-skills.md) |

## 快速开始

### 1. 克隆仓库

```bash
git clone https://git.xiaojukeji.com/driver_agent/driver-assistant-skill.git
cd driver-assistant-skill
```

### 2. 安装技能

在仓库根目录执行：

```bash
bash install-skills/scripts/install.sh
```

不指定平台时，会自动检测本机已安装的 Agent（Cursor、Claude Code、SmartWork 等）并完成安装。

### 3. 重启 IDE

安装完成后，**重启 IDE 或新开 Agent 对话**，技能即可生效。

### 4. 在对话中调用

直接用自然语言提及即可，例如：

- 「用 didi-frontend 重构这个页面」
- 「用 doc2fig 给这份技术文档做配图」
- 「用 didi-latex-beamer 把这份项目复盘做成中文技术汇报」
- 「把这份 md 发布到 Cooper 知识库」
- 「用 monitor-task-automation 监控这个长时任务日志」
- 「用 merge-master 把最新 master 合到当前分支」
- 「用 luban-jupyter-mcp-skill 帮我检查这个 Jupyter Notebook」
- 「用 pdf-reading-report 读这篇论文并生成中文阅读报告」
- 「安装 driver-assistant 的 skill 到 Cursor」

`didi-latex-beamer` 会交付可编辑源码和编译后的 PDF，默认检查每一张 1080p 全稿渲染图；关键页可追加 4K 复核，但不能替代全稿回归。

`merge-master` 的默认安全顺序是：先检查当前分支改动；若有未提交改动，则给出保存当前改动的 commit message 并要求先提交；若本地提交未推送，则提示先推送自己的分支；之后才合入 `origin/master` 并处理冲突。

`luban-jupyter-mcp-skill` 会优先通过 MCP 工具读取和修改 notebook 单元格，不直接编辑 `.ipynb` JSON；使用前需提供 notebook 路径并确保 Jupyter server 已配置。

## 适用平台

基于 [SkillsHub / d-skills](https://skillshub.intra.xiaojukeji.com) 分发，支持：


| 平台             | 标识               |
| -------------- | ---------------- |
| Cursor         | `cursor`         |
| Claude Code    | `claude-code`    |
| Codex          | `codex`          |
| SmartWork      | `smartwork`      |
| Windsurf       | `windsurf`       |
| GitHub Copilot | `github-copilot` |


## 仓库结构

```
driver-assistant-skill/
├── doc/                    # 对外文档（本目录）
├── didi-frontend/          # 前端开发技能
├── doc2fig/                # 文档配图技能
├── didi-latex-beamer/      # 滴滴风格 LaTeX Beamer 技能
├── cooper-workflows/       # Cooper 工作流技能
├── monitor-task-automation/ # 长时任务监控技能
├── merge-master/           # 安全合并 master 技能
├── luban-jupyter-mcp-skill/ # Luban Jupyter MCP 技能
├── pdf-reading-report/      # PDF 阅读报告技能
└── install-skills/         # 安装工具
```

## 提效价值


| 维度 | 传统方式 | 使用 Skills 后 |
|------|----------|----------------|
| 前端一致性 | 靠人工对齐设计规范 | Token 驱动，自动遵循滴滴风格 |
| 汇报配图 | 手工 PPT / Figma，数小时 | 一份 HTML，6–12 张截图级图表 |
| 演示文稿 | 手工组织叙事、排版和逐页检查 | 模板化 LaTeX、自动编译渲染与全稿视觉验收 |
| Cooper 协作 | 手动复制、上传、找页面 | 脚本化发布、上传和搜索读取 |
| 长时任务 | 人工盯日志、手写总结 | 自动轮询、飞书报告、成功后接力 |
| 文档阅读 | 手动摘录 PDF 和图表 | 解析、分析、LaTeX 报告一站完成 |
| 技能分发 | 逐个复制粘贴配置 | 一条命令，多平台同步 |


## 了解更多

- [代码仓库](https://git.xiaojukeji.com/driver_agent/driver-assistant-skill)
- [didi-frontend 使用指南](./didi-frontend.md)
- [doc2fig 使用指南](./doc2fig.md)
- [didi-latex-beamer 使用指南](./didi-latex-beamer.md)
- [cooper-workflows 使用指南](./cooper-workflows.md)
- [monitor-task-automation 使用指南](./monitor-task-automation.md)
- [merge-master 使用指南](./merge-master.md)
- [luban-jupyter-mcp-skill 使用指南](./luban-jupyter-mcp-skill.md)
- [pdf-reading-report 使用指南](./pdf-reading-report.md)
- [install-skills 安装指南](./install-skills.md)
