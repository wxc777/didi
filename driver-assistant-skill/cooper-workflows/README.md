# Cooper Workflows

Cooper 高频工作流 skill，覆盖「本地文档 ↔ Cooper」的常见操作。

## 安装

在 `driver-assistant-skill` 仓库根目录：

```bash
bash install-skills/scripts/install.sh
```

或单独安装：

```bash
d-skills add ./cooper-workflows -a cursor -g -y
```

**前置依赖**：

- `cooper` skill（mcporter + Cooper MCP 配置，见 [SkillsHub](https://skillshub.intra.xiaojukeji.com)）
- Python 3
- mcporter CLI

## 快速示例

```bash
# 发布本地 md 到知识库
python3 cooper-workflows/scripts/publish_kb_page.py \
  --file "docs/example.md" \
  --kb "目标知识库"

# 批量发布
python3 cooper-workflows/scripts/batch_publish_kb.py \
  --dir "./docs" --kb "目标知识库"

# 上传 PDF 到个人空间
python3 cooper-workflows/scripts/upload_to_space.py \
  --file report.pdf --space 0
```

## 与 cooper skill 的关系

| skill | 定位 |
|-------|------|
| **cooper** | 完整 MCP API 参考、配置、全部 26 个工具 |
| **cooper-workflows** | 日常高频工作流 + 可执行脚本 |
