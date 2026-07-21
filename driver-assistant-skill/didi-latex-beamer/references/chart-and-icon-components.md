# 图表与矢量图标组件

需要制作数据图表、业务 poster、目录卡片或带图标的信息组时读取本参考。所有组件位于 `assets/template/assets/components/didi-components.tex`，模板已默认加载。

## 1. 依赖与选择

- 使用 `pgfplots` 绘制折线、散点、柱状、面积和坐标轴图。它生成 PDF 矢量图，适合需要数据坐标和统一轴样式的页面。
- 使用 `pgf-pie` 绘制饼图与环形图。仅在 2--5 个部分构成整体且总和为 100 时使用。
- 使用 `fontawesome5` 提供业务语义图标。字体直接嵌入 PDF，缩放不会失真，也不需要下载外部位图。
- 继续使用 TikZ 绘制流程、关系和业务飞轮；不要用饼图或散点图表达流程关系。

官方能力与许可：

- [PGFPlots](https://ctan.org/pkg/pgfplots) 支持折线、散点、柱状、面积及二维/三维图形。
- [pgf-pie](https://ctan.org/pkg/pgf-pie) 基于 PGF/TikZ 绘制饼图及变体。
- [Font Awesome Free](https://fontawesome.com/license/free) 的字体采用 SIL OFL 1.1；图标 SVG 采用 CC BY 4.0，代码采用 MIT。

## 2. 选择图表类型

| 关系 | 优先图表 | 不应使用的情况 |
|---|---|---|
| 类别大小或完成率 | 横向条形图 | 类别超过 7 个且标签很长 |
| 时间趋势或有序阶段变化 | 折线图 | 横轴只是无顺序类别 |
| 两个连续变量的关系与离群点 | 散点图 | 没有逐样本成对数据 |
| 2--5 个部分构成整体 | 饼图或环形图 | 总和不为 100 或需要精确比较 |
| 精确数值与多列口径 | 表格 | 只想表达一个明显趋势 |

不得为了展示图表能力虚构数据。没有逐样本成对观测时，不生成散点图；没有时间或顺序关系时，不把类别强行连成趋势线。

## 3. 统一面板和图标

```tex
\begin{didipanel}[height=2.6cm,valign=top]
  {\scriptsize\bfseries 面板标题}\hfill
  {\tiny\textcolor{TextGray}{口径或单位}}
  % 图表或正文
\end{didipanel}

\begin{didiaccentpanel}[height=1.4cm,valign=center]
  \DidiIconBadge{\faDatabase}\hspace{0.1cm}
  {\small\bfseries\textcolor{DidiOrange}{关键资产}}
\end{didiaccentpanel}
```

同一份演示中的中性面板、强调面板、图标圆章和条形图必须复用这些组件，不要在页面内重新手写相近但不同的边框、圆角或颜色。

## 4. 横向条形图

在 `tikzpicture` 中使用 `\DidiHBar`。参数依次为可选颜色、标签、数值、显示文本、纵坐标和最大值。

```tex
\begin{tikzpicture}[x=0.028cm,y=0.55cm]
  \DidiHBar{更新}{86}{86\%}{2}{100}
  \DidiHBar{新增}{37}{37\%}{1}{100}
  \DidiHBar{先删后增}{4}{4\%}{0}{100}
\end{tikzpicture}
```

## 5. 折线图

```tex
\begin{tikzpicture}
  \begin{axis}[
    didi line,width=\linewidth,height=3.3cm,
    ymin=0,ymax=10,
    symbolic x coords={阶段一,阶段二,阶段三},xtick=data
  ]
    \addplot[color=TextGray,mark=o] coordinates
      {(阶段一,5.2) (阶段二,6.7) (阶段三,7.4)};
    \addplot[color=DidiOrange,mark=*] coordinates
      {(阶段一,6.1) (阶段二,7.8) (阶段三,8.6)};
  \end{axis}
\end{tikzpicture}
```

折线图标题必须说明横轴为何有序，例如日期、版本或阶段。若展示多维能力画像，应明确“维度画像”，不要称为时间趋势。

## 6. 散点图

```tex
\begin{tikzpicture}
  \begin{axis}[
    didi scatter,width=\linewidth,height=3.3cm,
    xlabel={耗时 / s},ylabel={质量分}
  ]
    \addplot[scatter,only marks,mark=*,color=DidiOrange]
      coordinates {(3.2,7.1) (4.5,7.8) (5.1,8.4) (7.4,6.9)};
  \end{axis}
\end{tikzpicture}
```

每个点必须代表一条真实观测。只有计算方法明确时才添加回归线、相关系数或象限阈值。

## 7. 饼图与环形图

```tex
\DidiPie{45/主项,35/次项,20/其他}
\DidiDonut{40,40,20}{提取}
```

切片顺序使用橙色、64% 橙和 32% 橙。必须在图旁按相同顺序写出类别与百分比；不要依赖颜色让观众猜测含义。

## 8. 组件测试

运行：

```bash
skills/didi-latex-beamer/scripts/test_components.sh
```

脚本会编译并渲染条形、折线、散点、饼图、环形图和 Font Awesome 图标示例。修改组件或升级 TeX 环境后必须执行。
