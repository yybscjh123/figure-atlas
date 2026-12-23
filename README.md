# Figure Atlas

**从真实参考图到可编辑的论文插图。** 给出数据、方法段落或现有图稿，先厘清图要回答的问题，检索并查看参考原图，再用代码或分层矢量绘制，交付前检查成图。

Figure Atlas is an agent skill for scientific figures. It separates reference retrieval, evidence, design and rendering. The agent reads the images and draws the figure. Local tools rank candidate references, check image availability, build contact sheets, track visual decisions and inspect SVG exports.

## 快速使用

将仓库下载为本地目录，将包含 `SKILL.md`、`references`、`agents` 和 `scripts` 的目录命名为 `figure-atlas`，放到你的 Agent 技能目录。也可以在项目中直接指向 `SKILL.md` 执行。检索和 SVG 检查只需 Python 3.10+ 标准库。下载与预览还需 Pillow 9.1+，可用 `python -m pip install "Pillow>=9.1"` 安装。数据绘图环境由具体任务决定。

> 用 $figure-atlas 把附件数据画成双栏英文主图。先看两张原图，说明各借鉴哪一点，再选一个方案。保留异常点，给我 SVG、预览和可重跑的脚本。

> 用 $figure-atlas 根据方法段画一张示意图。汇合两类证据，在图中区分测量值、代理指标和待验证的假设。先给我两个构图方向。

## 参考图怎么选

先读材料，写清楚读者最需要看懂的关系，再按关系到 [CNS Paper Figure Gallery](https://github.com/daydayup-xq/cns-paper-figure-gallery) 找图。比如要表达组织图像和表达矩阵如何汇合，就分别找能展示两路输入的流程图、能展示同一位置的配对图。用户给的样图决定风格。稿件、样图和筛选记录保留在本地。

[检索与看图指南](references/visual.md) · [可运行的双任务样例](references/plan.json) · [构图选择](references/layout.md)

```bash
python scripts/scout.py references/plan.json --cache work/cache --out work/candidates.json --limit 10
python scripts/acquire.py work/candidates.json --out work/one --per-role 2 --attempts 6
python scripts/plates.py work/one/review.json --out work/one/board
python scripts/decide.py work/one/board/plates.json --init work/one/choices.json
```

打开预览板，再按编号看清原图。将具体面板、借鉴点和舍弃理由填到 `choices.json`，没看过的保留 `unseen`。用以下命令检查来源、汇总选择并查看还有哪些需求没满足。

```bash
python scripts/decide.py work/one/board/plates.json --choices work/one/choices.json --out work/one/ledger.json
python -m unittest discover -s benchmark -p "test_*.py"
```

例如试跑时，[Science Fig. 1A](https://doi.org/10.1126/science.adv7924) 的两路特征在向量处汇合，适合借鉴分支连接方式。[Nature Fig. 1b](https://doi.org/10.1038/s41586-025-08897-0) 同样有编码步骤，但连续地图强调时间推演，移到分组预测图里容易让读者误解。脚本能校验编号和记录是否齐全。选图仍需逐张判断。

## 可复查的设计决策

| 环节 | 可检查的产物 |
|---|---|
| 证据与表达 | 观察单位、可支持结论、容易误读的推断 |
| 参考检索 | 可追溯的图源、实际看到的设计、放弃借鉴的元素 |
| 构图 | 两个不同阅读顺序的草案及选用原因 |
| 绘制 | 数据脚本或独立可编辑的矢量对象 |
| 检查 | 尺寸、文字、灰度、数值或连线、渲染后目视检查 |

```bash
python scripts/atlas.py spatial --section hero --limit 4
python scripts/atlas.py clinical --file clinical.json --section results --prefer cancer
python scripts/preflight.py figure.svg --mm 180 120
```

检索返回候选的元数据和链接。网络受限时可以直接输入本地图片。仅有标题或配色时，不声称看过原图。预检不验证生物学结论、标注重叠或期刊合规性。默认无需付费生图 API。

## Benchmark

[公开数据题与复现方法](benchmark/README.md) · [主流程](SKILL.md) · [参考图判读](references/visual.md) · [分类型绘图规范](references/production.md)

### 一次真实的同题对照

四种工作流分别处理同一份公开数据。先看分布中两组重叠的位置，再看差异最大的特征。每个方法仅生成一版，允许一轮目视修订。这是样图对照，不能据此推断哪个 Skill 在其他任务上更强。

![四份独立绘制的核形态组图](benchmark/preview.png)

<details>
<summary>揭晓方法和复现示例</summary>

- 1A · K-Dense Scientific Visualization，采用上游风格、导出和审核脚本。
- 1B · Academic Figure，实际检索案例并参考原版模板重画。
- 1C · Engineering Figure Agent，调用上游 plot 函数，并补充布局与精确标注。
- 1D · Figure Atlas，参考真实图表案例，用 Python 重建。此次无法读取出版商原图，转用 Academic Figure 公开图鉴。

[查看 Figure Atlas 矢量原图](benchmark/example/figure.svg) · [重绘脚本](benchmark/example/plot.py) · [设计记录](benchmark/example/notes.md)

在 benchmark 目录中先运行 `python inputs/export.py`，再运行 `python example/plot.py inputs/wdbc.csv`。安装 numpy、matplotlib、scikit-learn、pandas。字体替换可能改变文字布局。

</details>

## Design influences

- [CNS Paper Figure Gallery](https://github.com/daydayup-xq/cns-paper-figure-gallery) 提供公开图目索引。原图及数据各自遵循原作者的许可。
- [PaperBanana](https://github.com/llmsresearch/paperbanana) 与 [PaperBanana Skill](https://github.com/PlutoLei/paperbanana-skill) 启发检索、规划和复查的分工。
- [K-Dense Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) 与 [Academic Figure](https://github.com/HututuWorks/academic-figure) 启发统计表达和案例筛选。
- [Scientific Figure Design](https://github.com/qhy991/Scientific-Figure-Design)、[SciFigure](https://github.com/SciAoyan/SciFigure) 和 [Engineering Figure Agent](https://github.com/heyu-233/engineering-figure-agent) 启发对象分层和不同类型图的交付方式。

在线找图使用 CNS 图库的公开索引及出版方图片链接。也可用本地缓存和自带样图离线运行。本项目未打包第三方论文图片或上游 Skill。当前版本 0.2.0。
