# pdf-reading-report

> PDF 阅读报告流水线 — 解析正文与图表，生成结构化分析和可编译的 LaTeX 阅读报告。

## 一句话介绍

把论文、报告、白皮书、手册或章节 PDF 转成可复用的分析资产：解析 JSON、图表裁剪、文档分析、对比结论，以及 `report/main.tex` 和编译后的 PDF。

## 适用场景

| 场景 | 产出 |
|------|------|
| 单篇论文精读 | 方法、贡献、证据、局限和关键图表说明 |
| 多篇文献对比 | 共同主题、差异、适用边界、比较结论 |
| 技术报告解读 | 背景、架构、指标、落地建议 |
| 白皮书 / 政策简报 | 核心主张、证据链、风险和启发 |
| 手册 / 章节整理 | 结构化笔记、术语说明、可分享阅读报告 |

## 核心能力

### 解析与资产

| 能力 | 说明 |
|------|------|
| PDF 解析 | 提取页面文本、表格网格、metadata 和嵌入图片信息 |
| 图表识别 | 基于 caption 抽取 Figure / Table 区域，支持裁剪图像 |
| 结构化分析 | 按文档类型生成分析 JSON，便于后续复用 |
| 多文档比较 | 生成 comparison 分析，组织共同主题和差异 |
| LaTeX 报告 | 写作 `report/main.tex`，并尝试编译 `main.pdf` |

### 支持文档类型

- academic paper
- technical report
- whitepaper
- policy brief
- manual
- book chapter
- mixed batch

## 工作流程

```
1. 确定范围    → 单篇 / 多篇、语言、读者、交付物
2. 准备目录    → documents/、scripts/、analysis/、report/
3. 解析 PDF    → 生成 parsed JSON 和图表裁剪
4. 人工检查    → 查看图表裁剪质量，筛选可用视觉材料
5. 写分析      → 每篇文档一份 analysis JSON，多篇增加 comparison
6. 写报告      → 叙事化 LaTeX 阅读报告，不拼接摘要
7. 编译验证    → 尝试生成 report/main.pdf
```

## 快速使用

在 Agent 对话中直接说：

```text
用 pdf-reading-report 读 documents/foo.pdf，生成中文阅读报告
```

或多文档对比：

```text
把 documents/ 下这 3 篇论文做一个对比阅读报告，重点比较方法差异和适用边界
```

### 推荐调用模板

```text
/pdf-reading-report
PDFs: documents/foo.pdf, documents/bar.pdf
Language: zh
Goal: comparative reading report on method differences
Output: report/main.pdf
Audience: team briefing
```

## 产出结构

```text
workspace/
├── documents/          # 源 PDF
├── scripts/            # parse_pdf.py、compile_latex.sh
├── analysis/           # parsed JSON、analysis JSON、图表裁剪
└── report/
    ├── main.tex
    └── main.pdf
```

## 写作规则

- 默认使用简体中文，除非用户指定其他语言
- 写完整论述段落，解释“为什么重要”，不是摘要拼接
- 图表只使用从 PDF 中解析和检查过的素材
- 不编造数据、图表、引用或实验结果
- TeX 环境不可用时，明确报告编译失败原因和已完成产物

## 触发关键词

Agent 在以下情况会自动启用本技能：

- 阅读、总结、比较 PDF
- PDF 笔记、阅读报告、文献报告
- 提取 PDF 中的图、表、结构
- PDF 转 LaTeX 报告
- 多 PDF 对比分析

## 安装

```bash
# 一键安装全部技能
bash install-skills/scripts/install.sh

# 或单独安装
d-skills add ./pdf-reading-report -a cursor -g -y
```

安装后重启 IDE 或新开对话即可使用。
