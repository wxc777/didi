---
name: cooper-workflows
description: >-
  Cooper 高频工作流：将本地 Markdown/文档发布到知识库、在 Cooper 空间创建文档/文件夹、
  搜索并读取 Cooper 内容、上传本地文件到空间，以及批量发布、标签、协作者等扩展操作。
  当用户说「发布到 Cooper/知识库」「上传文档到 Cooper」「同步本地文档到知识库」
  「在 Cooper 创建文件夹/文档」「搜索 Cooper 文档」「读取 Cooper 页面」时使用。
  依赖 cooper skill 的 mcporter 配置。
metadata:
  {
    'openclaw':
      {
        'emoji': '📤',
        'requires': { 'bins': ['mcporter', 'python3'], 'mcpServers': ['Cooper'] },
        'related_skills': ['cooper']
      }
  }
---

# Cooper Workflows

面向日常操作的 Cooper 工作流 skill。底层 API 与配置见 **cooper** skill；本 skill 聚焦「本地 ↔ Cooper」的常见任务。

## 前置检查（每次必做）

1. 读取 `~/.mcporter/mcporter.json`，确认 Cooper 的 `baseUrl`/`url` 为 `http://127.0.0.1:28582/v1/hub/cooper_mcp`
2. 确认 `headers.Authorization` 长度 ≥ 100；否则报错、执行 `open https://mcphub.intra.xiaojukeji.com/`、中止任务
3. 验证连接：`mcporter list` 应显示 Cooper healthy

## 工具脚本

脚本目录：`scripts/`（相对本 skill 根目录）

| 脚本 | 用途 |
|------|------|
| `publish_kb_page.py` | 本地 .md/.txt → 知识库页面 + 发布 |
| `batch_publish_kb.py` | 批量发布目录下多个 .md |
| `upload_to_space.py` | 本地任意文件 → Cooper 空间 |
| `cooper_helper.py` | 共享库（配置校验、名称解析） |

执行前 `cd` 到 scripts 目录，或传绝对路径。

---

## 工作流 1：发布本地文档到知识库

**适用**：`.md`、`.txt`、`.json`、`.yaml` 等文本文件

**步骤**：

1. 确认目标知识库（名称或 ID）
2. 可选：列出目录找 parentId
   ```bash
   mcporter call Cooper.getKnowledgeDirectory knowledgeId="<kb_id>" parentResourceId="0" type=1 --output json
   ```
3. 执行发布脚本（**推荐**）：
   ```bash
   python3 scripts/publish_kb_page.py \
     --file "/path/to/doc.md" \
     --kb "目标知识库" \
     --parent-id 0
   ```
4. 向用户回报 `edit_url` 和 `publish_status`

**参数**：

| 参数 | 说明 |
|------|------|
| `--file` | 本地文件路径 |
| `--kb` | 知识库名称或数字 ID |
| `--title` | 可选，默认取文件名 |
| `--parent-id` | 父页面 ID，根目录 `0` |
| `--no-publish` | 只建草稿不发布 |
| `--dry-run` | 仅校验 |

**批量发布**：

```bash
python3 scripts/batch_publish_kb.py \
  --dir "/path/to/docs" \
  --kb "目标知识库" \
  --glob "**/*.md"
```

**手动方式**（大文件或需精细控制时）：

```python
import json, subprocess
with open("doc.md") as f:
    content = f.read()
args = {"spaceId": "<kb_id>", "name": "标题", "parentId": "0",
        "content": content, "contentType": "markdown"}
subprocess.run(["mcporter", "call", "Cooper.createKnowledgePage",
                "--args", json.dumps(args, ensure_ascii=False), "--output", "json"])
# 然后 publishKnowledgePage pageId=<返回的 resourceId>
```

---

## 工作流 2：Cooper 空间 — 创建文件夹/文档

**个人空间** `spaceId="0"`；团队空间先列出：

```bash
mcporter call Cooper.listCooperSpaces type=1 --output json   # 我拥有的
mcporter call Cooper.listCooperSpaces type=2 --output json   # 我参与的
```

**浏览目录**：

```bash
mcporter call Cooper.getCooperSpaceDirectory spaceId="0" parentId="0" --output json
```

**创建文件夹**：

```bash
mcporter call Cooper.createCooperDirectory spaceId="0" name="2026年工作" parentId="0" --output json
```

**创建 Markdown 文档**（内容含特殊字符时用 `--args`）：

```bash
mcporter call Cooper.createCooperDocument --args '{
  "spaceId": "0",
  "parentId": "<folder_id>",
  "name": "需求文档",
  "content": "# 标题\n\n正文..."
}' --output json
```

**从本地 md 创建空间文档**：读取文件内容后调用 `createCooperDocument`，逻辑同工作流 1，但 API 换为 `createCooperDocument`（无 publish 步骤）。

---

## 工作流 3：搜索与读取

**全文搜索**：

```bash
mcporter call Cooper.search key="记忆系统" --output json
```

**最近资源**：

```bash
mcporter call Cooper.listRecent queryType=2 pageNum=0 pageSize=20 type="coo_doc" --output json
```

**读取内容**：

| 类型 | appId |
|------|-------|
| Cooper 文档 | 2 |
| 知识库页面 | 4 |

```bash
mcporter call Cooper.readContent resourceId=<id> appId=4 range="" --output json
```

**读表格区域**：`range="Sheet1!A1:D10"`（仅表格，appId=2）

**推荐流程**：search → 取 resourceId → readContent → 摘要或回答用户

---

## 工作流 4：上传本地文件到空间

**适用**：PDF、图片、xlsx 等二进制文件

```bash
python3 scripts/upload_to_space.py \
  --file "/path/to/report.pdf" \
  --space "0" \
  --parent-id 0
```

**上传到新建文件夹**：

```bash
python3 scripts/upload_to_space.py \
  --file "/path/to/report.pdf" \
  --space "0" \
  --folder "项目附件"
```

**手动方式**：

```bash
base64 -i report.pdf | tr -d '\n' > /tmp/file.b64
mcporter call Cooper.uploadFileToCooperSpace --args '{
  "spaceId": "0", "parentId": "0",
  "fileName": "report.pdf",
  "fileContentBase64": "<content>"
}' --output json
```

---

## 扩展工作流

### 发布 + 打标签

```bash
# 1. 发布（得 page_id）
# 2. 查已有标签
mcporter call Cooper.getKnowledgeBaseTags knowledgeId="<kb_id>" --output json
# 3. 添加标签（新标签 tagId=""）
mcporter call Cooper.addPageTag pageId="<page_id>" tagId="" tagName="技术文档" --output json
```

### 发布 + 添加协作者

```bash
mcporter call Cooper.addKnowledgePageCooperators \
  pageId="<page_id>" invitees="ldap1,ldap2" role="PAGE_MEMBER" notifyDc=true --output json
```

### 下载 Cooper 附件

```bash
mcporter call Cooper.downloadCooperFile spaceId="<space_id>" resourceId="<file_id>" --output json
```

### 创建表格并写入数据

```bash
mcporter call Cooper.createCooperSheet spaceId="0" parentId="0" name="数据报表" --output json
mcporter call Cooper.appendSheetData --args '{
  "resourceId": "<sheet_id>", "range": "Sheet1!A1",
  "content": "[[\"列1\",\"列2\"],[\"a\",\"b\"]]", "isNewSheet": false
}' --output json
```

### 本地目录 → 知识库子树

1. `getKnowledgeDirectory` 确认父页面
2. `batch_publish_kb.py --parent-id <parent>`
3. 或逐文件 `publish_kb_page.py` 并指定不同 `--parent-id`

---

## 决策树

```
用户要给 Cooper 传内容？
├─ 文本/Markdown → 知识库？ → publish_kb_page.py
├─ 文本/Markdown → 空间文档？ → createCooperDocument
├─ 二进制文件 → upload_to_space.py
├─ 查找已有内容？ → search / listRecent → readContent
└─ 整理空间？ → createCooperDirectory → 再创建文档或上传
```

## 输出规范

任务完成后向用户报告：

- 操作类型（创建/发布/上传/读取）
- 目标位置（知识库名/空间名/parentId）
- 资源 ID 和可点击链接（edit_url）
- 发布状态（若适用）

## 错误处理

| 错误 | 处理 |
|------|------|
| 401/403 | API-KEY 过期，引导重新配置 |
| 知识库/空间名不唯一 | 列出匹配项让用户选择 |
| 文件不存在 | 检查路径后重试 |
| 不支持的文本格式 | 改用 upload_to_space.py |

## 更多 API

完整 MCP 工具列表、标签/评论/协作者等见 **cooper** skill。
