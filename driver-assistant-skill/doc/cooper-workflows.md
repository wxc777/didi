# cooper-workflows

> Cooper 高频工作流 — 本地文档发布、空间整理、搜索读取、文件上传，一套脚本打通日常协作。

## 一句话介绍

把本地 Markdown、文本和附件快速同步到 Cooper 知识库或空间，支持批量发布、目录整理、搜索读取和协作者扩展，减少重复复制粘贴。

## 适用场景

| 场景 | 操作 |
|------|------|
| 技术文档同步 | 将本地 `.md` 发布为 Cooper 知识库页面 |
| 知识库维护 | 批量发布目录下文档，指定父页面形成知识树 |
| 空间整理 | 在个人或团队空间创建文件夹、文档、表格 |
| 资料归档 | 上传 PDF、图片、xlsx 等二进制文件到 Cooper 空间 |
| 内容检索 | 搜索 Cooper 文档、读取知识库页面或表格区域 |

## 核心能力

### 发布与同步

| 能力 | 说明 |
|------|------|
| 单文档发布 | `publish_kb_page.py` 将本地文本文件创建为知识库页面并发布 |
| 批量发布 | `batch_publish_kb.py` 按 glob 扫描目录，批量生成知识库页面 |
| 空间文档 | 通过 Cooper API 在空间中创建 Markdown 文档 |
| 附件上传 | `upload_to_space.py` 上传 PDF、图片、表格等文件 |

### Cooper 操作

- 搜索 Cooper 内容，并读取文档或知识库页面正文
- 浏览个人空间或团队空间目录
- 创建文件夹、文档、表格并追加数据
- 发布后按需添加标签或协作者
- 下载 Cooper 附件用于本地处理

### 依赖关系

`cooper-workflows` 聚焦高频任务编排；底层连接依赖 `cooper` skill、`mcporter` CLI 和 Cooper MCP 配置。使用前需确保 Cooper MCP 连接健康，且本机有 Python 3。

## 工作流程

```
1. 明确目标    → 知识库页面 / 空间文档 / 二进制文件 / 读取已有内容
2. 校验连接    → 检查 mcporter 与 Cooper MCP 配置
3. 定位空间    → 确认知识库、spaceId、parentId 或目录位置
4. 执行脚本    → 发布、批量发布、上传或搜索读取
5. 回报结果    → 资源 ID、位置、链接、发布状态
```

## 快速使用

### 发布本地 Markdown 到知识库

```bash
python3 cooper-workflows/scripts/publish_kb_page.py \
  --file "docs/example.md" \
  --kb "目标知识库"
```

### 批量发布目录

```bash
python3 cooper-workflows/scripts/batch_publish_kb.py \
  --dir "./docs" \
  --kb "目标知识库" \
  --glob "**/*.md"
```

### 上传文件到个人空间

```bash
python3 cooper-workflows/scripts/upload_to_space.py \
  --file "report.pdf" \
  --space 0
```

在 Agent 对话中也可以直接说：

```text
把这份 md 发布到 Cooper 知识库
```

或：

```text
用 cooper-workflows 把 docs/ 下的文档批量同步到团队知识库
```

## 安全边界

- 使用前必须有可用的 Cooper MCP / mcporter 配置
- 不在本 skill 中保存 Cooper token 或敏感配置
- 发布前确认目标知识库、空间和父目录，避免传错位置
- 批量发布建议先 `--dry-run` 校验文件清单

## 触发关键词

Agent 在以下情况会自动启用本技能：

- 发布到 Cooper / 知识库
- 上传文档到 Cooper
- 同步本地文档到知识库
- 在 Cooper 创建文件夹或文档
- 搜索 Cooper 文档、读取 Cooper 页面
- 批量发布 Markdown 到 Cooper

## 安装

```bash
# 一键安装全部技能
bash install-skills/scripts/install.sh

# 或单独安装
d-skills add ./cooper-workflows -a cursor -g -y
```

安装后重启 IDE 或新开对话即可使用。
