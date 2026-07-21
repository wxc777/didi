# install-skills

> 一键将 driver-assistant-skill 仓库中的技能安装到 AI 编程 Agent。

## 一句话介绍

一条命令，把 `didi-frontend`、`doc2fig` 等技能同步到 Cursor、Claude Code、SmartWork 等多个平台，无需手动复制配置。

## 适用场景

| 场景 | 操作 |
|------|------|
| 首次接入 | 运行安装脚本，完成全部技能部署 |
| 新增技能 | 在仓库新建子目录后重新运行脚本 |
| 多平台同步 | 指定 `--agent` 安装到多个 IDE |
| 更新技能 | 重新运行脚本覆盖安装 |

## 支持平台

| 平台 | `--agent` 值 |
|------|--------------|
| Cursor | `cursor` |
| Claude Code | `claude-code` |
| Codex | `codex` |
| SmartWork | `smartwork` |
| Windsurf | `windsurf` |
| GitHub Copilot | `github-copilot` |
| Gemini CLI | `gemini-cli` |

完整列表见 [SkillsHub / d-skills 文档](https://skillshub.intra.xiaojukeji.com)。

## 快速使用

### 一键安装（推荐）

在仓库根目录执行：

```bash
bash install-skills/scripts/install.sh
```

不指定平台时，**自动检测**本机已安装的 Agent 并完成安装。

### 常用参数

```bash
# 预览安装动作，不实际写入
bash install-skills/scripts/install.sh --dry-run

# 安装到 Cursor
bash install-skills/scripts/install.sh --agent cursor

# 安装到多个平台
bash install-skills/scripts/install.sh --agent cursor,claude-code,smartwork

# 安装到所有支持的平台
bash install-skills/scripts/install.sh --all-agents
```

### 手动安装单个技能

```bash
# 安装 d-skills CLI
npm install d-skills@latest --registry=http://npm.intra.xiaojukeji.com -g

# 安装指定技能
d-skills add ./didi-frontend -a cursor -g -y
d-skills add ./doc2fig -a claude-code -g -y
```

## 安装流程

脚本自动完成以下步骤：

1. **前置检查** — Node.js ≥ 18
2. **安装 d-skills** — 未安装则自动安装 CLI
3. **发现技能** — 扫描含 `SKILL.md` 的子目录，跳过 `install-skills` 自身
4. **执行安装** — `d-skills add <skill-path> -a <agent> -g -y`
5. **Cursor 链接修复** — 目标含 cursor 时，补建 `~/.cursor/skills/` 符号链接
6. **验证** — 检查常见全局 skill 路径

## 安装后

1. **重启 IDE** 或新开 Agent 对话
2. Cursor 用户可确认：`ls -la ~/.cursor/skills/`
3. 在对话中直接提及技能名称即可调用

## 新增技能

1. 在仓库根目录新建子文件夹，如 `my-skill/`
2. 添加 `my-skill/SKILL.md`（含 `name` 和 `description` frontmatter）
3. 重新运行安装脚本：

```bash
bash install-skills/scripts/install.sh
```

新技能会被自动发现并安装。

## 故障排查

### d-skills 找不到命令

```bash
export PATH="$(npm config get prefix)/bin:$PATH"
```

### 权限错误（EACCES）

```bash
mkdir -p ~/.npm-global && npm config set prefix '~/.npm-global'
export PATH=~/.npm-global/bin:$PATH
npm install d-skills@latest --registry=http://npm.intra.xiaojukeji.com -g
```

### 安装后 Agent 未识别

- 重启 IDE 或新开对话
- Cursor 用户确认符号链接：`ls -la ~/.cursor/skills/`

## 触发关键词

Agent 在以下情况会自动启用本技能：

- 用户要求安装、更新、同步 skill
- 用户提到 `d-skills`、安装 skill、全局 skill
