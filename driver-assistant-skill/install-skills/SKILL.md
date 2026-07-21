---
name: install-skills
description: >-
  Installs all sibling skills from driver-assistant-skill to AI coding agents via
  d-skills (Cursor, Claude Code, Codex, SmartWork, Windsurf, etc.). Use when the
  user asks to install, update, or deploy skills, or mentions 安装 skill/同步 skill.
---

# driver-assistant-skill · 安装 Skill

将本仓库下除 `install-skills` 外的所有 skill 安装到 AI 编程 Agent（通过 d-skills）。

## 何时使用

- 用户要求安装、更新、同步本目录下的 skill
- 新增 skill 子目录后需要一键部署
- 用户提到 `d-skills`、安装 skill、全局 skill

## 执行方式（优先脚本）

**所有命令在用户真实终端执行，不使用 Agent 沙箱。**

在仓库根目录执行：

```bash
bash install-skills/scripts/install.sh
```

### 常用参数

```bash
# 仅预览，不写入
bash install-skills/scripts/install.sh --dry-run

# 安装到 Cursor
bash install-skills/scripts/install.sh --agent cursor

# 安装到多个平台
bash install-skills/scripts/install.sh --agent cursor,claude-code,smartwork

# 安装到所有 d-skills 支持的平台
bash install-skills/scripts/install.sh --all-agents

# 不指定 --agent 时，d-skills 自动检测本机已安装的 Agent
bash install-skills/scripts/install.sh
```

## 支持的平台

通过 `d-skills --agent <name>` 指定，常见值：

| 平台 | `--agent` |
|------|-----------|
| Cursor | `cursor` |
| Claude Code | `claude-code` |
| Codex | `codex` |
| SmartWork | `smartwork` |
| Windsurf | `windsurf` |
| GitHub Copilot | `github-copilot` |
| Gemini CLI | `gemini-cli` |

完整列表见 [SkillsHub / d-skills 文档](https://skillshub.intra.xiaojukeji.com)。

## 安装流程（脚本自动完成）

1. **前置检查**：Node.js >= 18
2. **d-skills CLI**：未安装则自动安装
3. **发现 skill**：扫描含 `SKILL.md` 的子目录，跳过 `install-skills`
4. **d-skills 安装**：`d-skills add <skill-path> -a <agent> -g -y`
5. **Cursor 链接修复**（仅当目标含 cursor）：补建 `~/.cursor/skills/` 符号链接
6. **验证**：检查常见全局 skill 路径

## 手动安装单个 skill

```bash
npm install d-skills@latest --registry=http://npm.intra.xiaojukeji.com -g
d-skills add ./didi-frontend -a cursor -a claude-code -g -y
```

## 故障排查

**d-skills 找不到命令**

```bash
export PATH="$(npm config get prefix)/bin:$PATH"
```

**权限错误（EACCES）**

```bash
mkdir -p ~/.npm-global && npm config set prefix '~/.npm-global'
export PATH=~/.npm-global/bin:$PATH
npm install d-skills@latest --registry=http://npm.intra.xiaojukeji.com -g
```

**安装后 Agent 未识别**

- 重启 IDE 或新开对话
- Cursor 用户确认：`ls -la ~/.cursor/skills/`

## 完成后的回复模板

1. 已安装 skill 名称列表
2. 目标平台（agent）
3. 提示重启 IDE 或新开对话
