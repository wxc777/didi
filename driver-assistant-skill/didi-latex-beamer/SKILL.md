---
name: didi-latex-beamer
description: 创建、重构、编辑、编译并视觉验收滴滴风格的中文 LaTeX Beamer 演示文稿。用于滴滴风格汇报、中文技术分享、实习汇报、项目复盘、算法与工程成果展示，以及修复双栏对齐、内部居中、组件间隙和页面拥挤问题；尤其适合需要交付可编辑 `main.tex` 和编译后 PDF，并使用 XeLaTeX、本地中文字体、可选封面与目录、业务 poster、TikZ 图、原生图表、开源矢量图标及 Ghostscript 逐页验收的场景。
---

# 滴滴风格 LaTeX Beamer

创建可编辑、以证据为主线的中文 Beamer 演示文稿。复用样板项目提炼出的视觉语言：克制的橙色强调、清晰的层级、原生图表、紧凑的指标卡，以及可重复执行的编译与渲染验收闭环。

## 执行工作流

1. 起草前检查用户提供的全部素材，提取受众、场合、演讲时长、必要结论、实测结果、未关闭风险、作者信息和敏感内容。
2. 先搭建叙事，再编写 LaTeX。将整份演示收敛为一个核心结论，并按背景 → 问题 → 方案 → 证据 → 业务价值 → 收束组织页面。根据篇幅和场合决定是否开启封面与目录；只有任务需要且用户授权时才加入下一步计划。需要选择页面原型和常见结构时，读取 [storytelling-patterns.md](references/storytelling-patterns.md)。
3. 严守事实边界。不得虚构指标、基线、负责人、日期、实验设置或业务影响。证据缺失时，使用 `XX%`、`待补充` 等醒目占位符。
4. 新建项目时从 `assets/template/` 开始。复制该目录的内容，而不是把 `template` 目录整体套入目标目录，确保输出根目录直接包含 `main.tex` 和 `assets/`。修改已有项目时，优先复用现有宏，只改动请求涉及的内容。
5. 应用 [brand-and-layout.md](references/brand-and-layout.md) 中的视觉系统。调整双栏、固定高度卡片、图表居中或组件间隙时，必须读取 [alignment-and-spacing-standards.md](references/alignment-and-spacing-standards.md)，同时检查外部边框、内部内容组和跨栏行栅格。
6. 每页围绕一句完整结论组织内容。业务复盘除数据页外，至少考虑一张强调业务价值、用户影响或工程复用的 poster 页。优先使用表格、流程链、前后对比、指标卡和小型原生图表，减少密集项目符号。需要图表、统一面板或矢量图标时，读取 [chart-and-icon-components.md](references/chart-and-icon-components.md) 并复用内置组件。
7. 使用 `scripts/build_and_render.sh <project-dir> [render-dir] [main-tex] [1080p|4k]` 编译和渲染；默认用 1080p 档生成全稿 PNG。修复所有 LaTeX 错误及有实际影响的溢出框。
8. 完整执行 [visual-qa-checklist.md](references/visual-qa-checklist.md)。检查每一张 1080p Ghostscript PNG，不得只检查 PDF 文本层或抽查重点页。用户反复指出的页面、1080p 下难以判断的细小文字或精细几何，另用 `scripts/render_key_page.sh <pdf> <page-number>` 生成 4K 单页复核；4K 单页不能替代全稿 1080p 回归。每次修改内容、尺寸、坐标、分栏或连线后，重新构建并回归检查全部页面。
9. 交付源码、生成的 PDF 和简短说明。说明中列出构建命令、页数、执行过的验收、剩余占位符和内容假设；不得以“已编译”代替视觉验收结论。

## 做出内容决策

- 结果优先。在第 2 页或首个内容页展示最有说服力且有证据支持的数字。
- 将活动转化为工程价值：说明原始约束、采取的干预、实测变化，以及该变化为何重要。
- 区分已观察结果、结果解读和未来计划。
- 使用有判断力且信息明确的标题。优先写“局部更新将归并耗时降低 81%”，不要只写“实验结果”。
- 每页仅保留一个主要视觉关系和一条结论条。
- 将定义、详细样例、指标口径、失败案例和备份实验放入附录。
- 用户措辞和公司术语准确时予以保留；可以压缩重复内容，但不得改变原意。

## 应用版式护栏

- 使用 16:9、XeLaTeX、`ctexbeamer` 和本地相对资源路径。
- 内容页保持标题和页脚几何位置稳定；仅在封面、章节过渡页和 Q&A 页使用 `[plain]`。
- 中文使用随 Skill 提供的汉仪旗黑字体，英文和数字使用 Aspira。字体文件存在时，不得静默换成其他字体。
- 仅用 `DidiOrange` 表示指标、激活箭头、关键标签和结论。避免在大面积高饱和橙色底上放置长文本。
- 同一语义的面板、卡片、条形图和图标圆章必须复用同一组件，不得在不同页面手写近似样式。
- 边框对齐后继续检查内部内容是否居中；双栏页面先建立共同的标题行、主内容行和底部结论行，不用大段 `\vspace` 硬凑底边。
- 仅在对比关系明确时使用 2–4 栏。不得为了保住一张过载页面而一味缩小字号；应删除、拆页或把细节移入附录。
- 避免使用 Beamer 默认主题、装饰性渐变、厚重阴影、三维图表和截图式表格。

## 严格验收

运行：

```bash
skills/didi-latex-beamer/scripts/build_and_render.sh path/to/deck
```

该命令默认以 304.8 dpi 渲染标准 16:9 Beamer 页面，输出约 1920×1080 PNG。将编译成功视为必要条件，而不是完成条件。汉仪旗黑是 CFF OTF 字体；部分 Poppler 环境缺少 `Adobe-GB1` CMap，可能错误显示中文缺字。应以 Ghostscript 生成的 PNG 作为主要视觉验收依据，并按 [visual-qa-checklist.md](references/visual-qa-checklist.md) 留出逐页、跨栏和全稿三层检查。

若用户连续反馈同一页、同一组件或同一细节，或 1080p 下无法可靠判断细字、连线、裁切与像素级对齐，再生成该页 4K 图：

```bash
skills/didi-latex-beamer/scripts/render_key_page.sh path/to/deck/main.pdf 8
```

4K 档使用 609.6 dpi，对标准 16:9 Beamer 页面输出约 3840×2160 PNG。只升级需要复核的关键页，且保留最新一轮全稿 1080p 渲染作为交付门禁。

按以下顺序修复问题：

1. 编译错误和资源缺失。
2. 缺字、裁切、重叠和越界内容。
3. 难以辨认的表格、图形、标签和页脚。
4. 层级不清或信息过密。
5. 次要间距和装饰性细节。

只要仍存在可见裁切、中文缺失、过期页面渲染，或尚未披露的指标占位符，就不得宣布完成。

## 使用随附资源

- `assets/template/`：可移植的十页起始项目，包含本地字体、Logo、品牌色、复用宏、表格、TikZ 流程、指标卡、封面、目录、业务 poster、页脚和 Q&A 页。
- `references/brand-and-layout.md`：详细的颜色、字体、间距、组件和页面构成规则。
- `references/alignment-and-spacing-standards.md`：双栏共同栅格、固定高度面板居中、显式组件间隙、量化验收门槛和常见错误修复顺序。
- `references/storytelling-patterns.md`：叙事结构、页面原型、标题模式、证据规则和信息密度建议。
- `references/chart-and-icon-components.md`：条形、折线、散点、饼图、环形图与 Font Awesome Free 矢量图标的选型、组件和代码模式。
- `references/visual-qa-checklist.md`：编辑与交付时必须执行的逐页几何、连线、密度、语义和全稿回归验收标准。
- `scripts/build_and_render.sh`：确定性执行两遍 XeLaTeX 编译、PDF 信息检查和 Ghostscript 全页渲染；默认 1080p，可显式切换 4K。
- `scripts/render_key_page.sh`：将用户反复指出或 1080p 下难以判断的单页默认渲染为 4K PNG。
- `scripts/test_components.sh`：以 1080p 默认档编译并渲染内置图表、统一面板和矢量图标的 smoke test。
- `assets/template/assets/components/didi-components.tex`：统一面板、条形图、折线/散点轴样式、饼图、环形图和图标圆章组件。
