# driver-assistant-skill

司机助手相关的 Agent Skills 集合，用于前端开发、文档配图、滴滴风格演示文稿等场景。

**代码仓库**：[https://git.xiaojukeji.com/driver_agent/driver-assistant-skill](https://git.xiaojukeji.com/driver_agent/driver-assistant-skill)

对外文档见 [`doc/`](./doc/README.md)。

## 技能列表

| 目录 | 名称 | 说明 | 文档 |
|------|------|------|------|
| `didi-frontend/` | didi-frontend | 滴滴风格前端规范：设计 token、组件模式、数据可视化、质量门禁等 | [详情](./doc/didi-frontend.md) |
| `doc2fig/` | doc2fig | 将业务文档转为汇报级 HTML 图表（双主题、手写 SVG、29 种图型） | [详情](./doc/doc2fig.md) |
| `didi-latex-beamer/` | didi-latex-beamer | 创建、重构、编译并逐页视觉验收滴滴风格中文 LaTeX Beamer | [详情](./doc/didi-latex-beamer.md) |
| `cooper-workflows/` | cooper-workflows | Cooper 高频工作流：本地文档发布到知识库、空间整理、搜索读取、文件上传 | [详情](./doc/cooper-workflows.md) |
| `monitor-task-automation/` | monitor-task-automation | 启动 task_monitor 轮询长时任务日志/PID，发送飞书进度与终态报告，并支持成功后接力任务 | [详情](./doc/monitor-task-automation.md) |
| `merge-master/` | merge-master | 先提交并按需推送当前分支改动，再合入最新 master，处理冲突后停在 merge 提交前 | [详情](./doc/merge-master.md) |
| `luban-jupyter-mcp-skill/` | luban-jupyter-mcp-skill | 通过 Luban Jupyter MCP 连接、检查、编辑与执行 Jupyter Notebook 工作流 | [详情](./doc/luban-jupyter-mcp-skill.md) |
| `pdf-reading-report/` | pdf-reading-report | 解析 PDF 正文和图表，生成结构化分析、LaTeX 阅读报告与编译 PDF | [详情](./doc/pdf-reading-report.md) |
| `install-skills/` | install-skills | 一键安装本仓库其他 skill 到 AI Agent（元技能，不参与自动部署） | [详情](./doc/install-skills.md) |

## 安装 Skill

基于 [d-skills](https://skillshub.intra.xiaojukeji.com) 安装，支持 Cursor、Claude Code、Codex、SmartWork、Windsurf 等平台。

### 一键安装（推荐）

```bash
git clone https://git.xiaojukeji.com/driver_agent/driver-assistant-skill.git
cd driver-assistant-skill
bash install-skills/scripts/install.sh
```

不指定平台时，d-skills 会**自动检测**本机已安装的 Agent 并安装。

预览安装动作（不写入）：

```bash
bash install-skills/scripts/install.sh --dry-run
```

### 指定平台

```bash
# 安装到 Cursor
bash install-skills/scripts/install.sh --agent cursor

# 安装到多个平台
bash install-skills/scripts/install.sh --agent cursor,claude-code,smartwork

# 安装到所有支持的平台
bash install-skills/scripts/install.sh --all-agents
```

### 手动安装

```bash
# 安装 d-skills
npm install d-skills@latest --registry=http://npm.intra.xiaojukeji.com -g

# 安装单个 skill 到指定平台
d-skills add ./didi-frontend -a cursor -g -y
d-skills add ./doc2fig -a claude-code -g -y
d-skills add ./didi-latex-beamer -a codex -g -y
d-skills add ./didi-frontend -a cursor -a smartwork -g -y
```

### 常见平台 `--agent` 值

| 平台 | `--agent` |
|------|-----------|
| Cursor | `cursor` |
| Claude Code | `claude-code` |
| Codex | `codex` |
| SmartWork | `smartwork` |
| Windsurf | `windsurf` |
| GitHub Copilot | `github-copilot` |

安装完成后，**重启 IDE 或新开 Agent 对话** 即可生效。

## 目录结构

```
driver-assistant-skill/
├── README.md
├── didi-frontend/          # 前端开发 skill
│   ├── SKILL.md
│   └── references/
├── doc2fig/                # 文档配图 skill
│   ├── SKILL.md
│   ├── scaffold.html
│   └── reference/
├── didi-latex-beamer/      # 滴滴风格 LaTeX Beamer skill
│   ├── SKILL.md
│   ├── agents/
│   ├── assets/
│   ├── references/
│   └── scripts/
├── cooper-workflows/       # Cooper 工作流 skill
│   ├── SKILL.md
│   ├── README.md
│   └── scripts/
├── monitor-task-automation/ # 长时任务监控 skill
│   ├── SKILL.md
│   └── task-profiles.md
├── merge-master/          # 安全合并 master 工作流 skill
│   ├── SKILL.md
│   └── agents/
├── luban-jupyter-mcp-skill/ # Luban Jupyter MCP skill
│   ├── SKILL.md
│   ├── agents/
│   └── references/
├── pdf-reading-report/    # PDF 阅读报告 skill
│   ├── SKILL.md
│   ├── README.md
│   ├── scripts/
│   └── references/
└── install-skills/         # 安装工具 skill
    ├── SKILL.md
    └── scripts/
        └── install.sh
```

## 新增 Skill

1. 在仓库根目录新建子文件夹，例如 `my-skill/`
2. 添加 `my-skill/SKILL.md`（含 `name` 和 `description` frontmatter）
3. 重新运行安装脚本：

```bash
bash install-skills/scripts/install.sh
```

新 skill 会被自动发现并安装。

## 使用示例

安装后在 Agent 对话中可直接提及：

- 「用 didi-frontend 重构这个页面」
- 「用 doc2fig 给这份文档做配图」
- 「用 didi-latex-beamer 把这份项目复盘做成中文技术汇报」
- 「把这份 md 发布到 Cooper 知识库」
- 「用 monitor-task-automation 监控这个长时任务日志」
- 「用 merge-master 把最新 master 合到当前分支」
- 「用 luban-jupyter-mcp-skill 帮我检查这个 Jupyter Notebook」
- 「用 pdf-reading-report 读这篇论文并生成中文阅读报告」
- 「安装 driver-assistant 的 skill 到 Cursor」

`didi-latex-beamer` 会交付可编辑的 `main.tex`、相对路径资源和编译后的 PDF，并默认以 1080p 渲染全稿逐页验收；只有关键页需要精细复核时才追加 4K 单页，且不会用单页检查替代全稿回归。

`merge-master` 会先检查当前分支是否有未提交改动；如有，会停止 merge 并给出保存当前改动的 commit message，要求先提交当前分支改动。若当前分支已有本地提交未推送，会先提示推送自己的分支，再继续合入 `origin/master` 并处理冲突。

`luban-jupyter-mcp-skill` 会优先通过 Luban Jupyter MCP 工具连接既有 notebook，读取结构后再编辑或执行单元格；使用前需提供 `notebook_name`、`notebook_path`，并确保 Jupyter server 和 token 已配置。

`pdf-reading-report` 会先解析 PDF 正文、图表和表格，再生成结构化分析与 LaTeX 阅读报告；不会编造 PDF 中不存在的数据、图表或引用。
