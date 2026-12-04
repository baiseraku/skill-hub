---
name: paper-analyzer
description: |
  以论文每张 Figure 为主线，将学术论文转化为深度HTML长文，逐图逐面板解释研究问题、方法、结果与证据链。
  6轮强制工作流、代码仓库搜索、公式渲染、Mermaid图表。
  3种写作风格，输出可直接分享的完全离线HTML页面（公式/图表烘焙成静态标记，断网可完整显示）。
---

# Paper Analyzer — 学术论文深度解析

⚠️ **这是生产级指令。你的唯一任务：以每张 Figure 为基础展开全文，产出一篇让读者觉得"比我读论文还清楚"的深度HTML长文。**

## 快速使用

```
/paper-analyzer https://arxiv.org/abs/2605.07363
/paper-analyzer /path/to/paper.pdf
/paper-analyzer  粘贴文本
```

---

## 以 Figure 为主线（所有风格强制适用）

**全文的主体是逐图精读。** 每张正文主图独立成节，默认按 Figure 1 → Figure 2 → … 推进；
章节标题采用 `Figure N｜这张图回答的研究问题`。背景、方法、公式、代码与实验解释穿插在对应图中，
为读懂这张图服务；开头仅补充必要背景，结尾串起全文结论。逐图精读应占全文主要篇幅。
本节决定文章的组织方式，优先于下方风格模板；三种风格只改变语气、深度和篇幅，不改变逐图主线。

每张 Figure 的讲解须覆盖以下内容，可写成连贯段落，不必机械重复小标题：

1. **这张图问什么**：它承接前一张图的哪个问题，在论文论证中承担什么任务。
2. **怎么得到这张图**：解释对应的实验或方法、样本/数据、分组与对照；需要的背景、公式或源码在此引入。
3. **逐面板读图**：按 A/B/C… 定位每个 panel，讲清展示对象、坐标轴、颜色/图例、比较关系和主要观察；
   流程图、结构图则解释各部件与箭头。同类面板可合并讲解，但需点明所覆盖的编号及各自作用。
4. **结果意味着什么**：结合图注与正文核对关键数值、效应方向、统计标记和条件，解释图中证据如何支持作者的结论，
   区分直接观察与机制推断；不把相关性直接写成因果。
5. **如何推进全文**：提炼本图支持的结论，说明仍待回答的问题，顺势引出下一张图；最后一张图衔接全文结论。

**覆盖要求**：正文主图全部讲解，不能只挑几张关键图；不能用复述图注代替读图，也不能先完整讲完方法与实验后再附上图片。
已取得的 Supplementary/Extended Data Figure 中，支撑主线或关键结论的图放在对应主图处解读，其余逐张简述作用并列入补充图索引。
原图紧邻对应讲解，保留原编号与面板标签；新画的 Mermaid 概览图不能替代论文原图。
只提供文本、图片不可获得或标签无法辨认时，明确标注缺失，依据可核实的图注与正文说明，不猜测图形、数值或面板含义。
论文确实没有 Figure 时，改以其实际的 Table、算法或主要结果组织讲解，不虚构图号。

---

## 强制工作流（每一步必须执行，不可跳过）

### Round 1：获取论文全文 ⛔

| 输入 | 执行 |
|------|------|
| arxiv URL | **同时读** arxiv.org/abs/（摘要）和 arxiv.org/html/（全文HTML） |
| PDF路径 | 用PDF读取工具读全文。分多次直到全部获取 |
| 文本 | 全部使用 |

同时建立 Figure 清单：记录每张主图的编号、图注、面板编号、原图位置及对应正文段落；取得补充材料时一并登记补充图。
将原图、图注和正文交叉阅读，不能只读取文本或摘要就开始写作。

**自检**：有没有完整内容、全部主图及图注？没有 → 换方式继续；确实不可获取的部分标注缺失。

### Round 1.5：获取并导出原图（逐图讲解所需）⛔

获取并嵌入每张可取得的主图，以及讲解中使用的补充图。HTML 来源优先使用带完整标签的原图资源；
PDF 来源按下述方法渲染。导出后对照 Figure 清单核对图号、图注与面板是否对应，避免漏图、错配或裁掉标签。

⚠️ **别用「提取嵌入图片」的办法取图。** 出版排版里插图 = 位图（图形本身）+ **矢量文字层**
（面板字母 A/B/C、坐标轴标注、聚类/样本编号、图例、通路名、基因名、统计标注）。
`get_images()`、`pdfimages` 这类提取嵌入图片的手段只拿得到位图，**图上所有文字会静默消失**，
只剩图形。这不是清晰度问题——那些字根本不在提取出来的数据里，提高 JPEG 质量或渲染分辨率都救不回来。

**正确做法**：按**整幅图的区域渲染页面**（如 PyMuPDF 的 `page.get_pixmap(clip=...)`），
位图与矢量文字一起栅格化。区域按这样定：

1. 从位图 bbox 起步；
2. 并入**与之相交**、**紧邻其上方约 16pt 内**、以及**贴左/右外沿 16pt 内的单字母（A–H）面板标签**
   的文字块（面板字母可能画在上方也可能在侧边，不在 bbox 内，漏了会切掉 A/B）；
3. 纵向截到图注之前——以 `^Figure \d+\.` 开头文字块的 y0 作下界留 3pt 余量，否则图注会被切进图里；
4. 四周留 2pt。

**判别方法**：同一小块区域，把「嵌入位图」和「按页面渲染」两种结果各出一张对比，位图版有图形没文字即命中。

**分辨率**：图在 A4 正文栏宽（176mm）铺满时，渲染 zoom 取 3.5–4 可到 250–300 DPI。

**直接用现成脚本**（上述逻辑已固化，含图注边界与面板字母的处理；依赖 pymupdf，先按 6.1 建好项目 venv）：

```bash
.cache/venv/bin/python ~/.agents/skills/paper-analyzer/scripts/extract_figures.py 论文.pdf ./assets/figures \
  --pages 4:fig1,6:fig2,8:fig3 --zoom 3.6
```

不传 `--pages` 时自动探测含位图的页。输出目录会附一份 `_figmeta.json` 记录每张图的图区、像素与宽高比。

⚠️ **图区改动会改变宽高比，进而改变分页。** 如果下游还要出 PDF（如交给 md-render），
重出图之后必须重算目录页码，不能沿用旧的映射。

### Round 2：搜索开源代码 ⛔

1. 从论文中提取代码仓库链接（通常在页脚或 Introduction 末）
2. 没有则用论文标题+作者名搜索 GitHub
3. 克隆：`git clone --depth 1 <url> /tmp/paper_code`
4. 阅读 README → 核心源码文件 → 配置文件

**根据代码状态分支处理**：

| 状态 | 处理 | 文章体现 |
|------|------|---------|
| ✅ 已发布 | 读核心文件，找 ≥2 处论文方法↔源码对应 | 贴代码段（≤30行），标注 `文件路径:行号` |
| ⏳ 待发布 | 检查 README/Release 标记 | 标注状态+仓库链接 |
| ❌ 无代码 | 搜索替代实现/相关项目 | 注明"本文未提供公开代码" |

### Round 3：深度分析 ⛔ 内部完成，不展示过程

1. 逐图建立论证链：每张 Figure 回答什么问题、各 panel 提供什么证据、本图结论如何引出下一张图。
2. 对照 Figure 清单逐面板核实方法、分组、图例、关键结果及对应正文解释，定位支撑主线的补充图。
3. 将核心创新、输入→处理→输出、必要公式和源码对应分配到相关 Figure，避免另起一套重复的全文讲解。
4. 判断哪张图、哪个 panel 的证据最有说服力，区分图中直接观察、作者解释与尚未验证的推断。
5. 汇总跨图支持的全文结论、作者自述局限与独立判断，为开头概述和结尾讨论提供依据。

### Round 4：询问用户 ⛔

必须问风格选择，用户未回则默认 academic。

### Round 5：写作输出HTML ⛔

按选定风格的要求写，输出完整HTML。正文按 Figure 逐张展开，方法、实验、公式与源码放进对应图节；
目录与正文标题保留 Figure 编号，读者能从原论文任意一张图定位到解读。模板见下文。

#### 产出规格（硬要求）⛔

**交付物是完全离线的 standalone 单文件版（图片、公式、Mermaid 图表全部静态化，断网/受限 iframe 里也能完整显示）；但不要一开始就写内嵌版。顺序是：先出轻量 index → 在 index 上终审 → 通过后转 standalone → 最后烘焙成完全离线版。**

**第一步：写 `index.html`（轻量、可审）。** 图片按相对路径引用（`<img src="assets/figures/fig1.jpg">`），
公式与图表用模板里的 CDN `<script>`——CDN 只允许存在于这个中间态，不允许出现在交付件里。这样文件只有几十 KB，改一句话、调个措辞都很轻，也方便在浏览器里来回审。

**第二步：在 index 上做终审。** 按 Round 6 的清单逐项过，并按 **6.1 渲染验证（固定流程）** 在浏览器里实际打开看渲染。
**审查只发生在 index 上**——不要对着几百 KB 的 base64 去核对内容。

**第三步：终审通过后再转 standalone。** 一条命令：

```bash
python3 ~/.agents/skills/paper-analyzer/scripts/inline_images.py index.html
# → 生成 index_standalone.html（图片全部 base64 内嵌）

# 只想确认是否已达标：退出码 0 = 图片全部内嵌，2 = 还有外链
python3 ~/.agents/skills/paper-analyzer/scripts/inline_images.py index.html --check
```

这一步只解决图片，产物仍是**半成品**（公式与图表还挂在 CDN 上），必须继续第四步烘焙。

**第四步（强制）：把 standalone 烘焙成完全离线静态版。** 内嵌后的 standalone 仍含 KaTeX 与
Mermaid 的 CDN `<script>`——在线能看，断网或放进受限 iframe（Zotero 阅读器、聊天工具预览等）
公式与图表就全丢。烘焙用无头浏览器把**渲染结果**固化成静态标记，一条命令：

```bash
.cache/venv/bin/python ~/.agents/skills/paper-analyzer/scripts/bake_offline.py index_standalone.html
# → 就地重写 index_standalone.html（自动备份 .bak）：
#   KaTeX 渲染结果固化为静态 .katex 标记（$$ 与行内 $ 均支持），
#   只要页面引用了 katex.min.css 就连同全部 woff2 字体抓下来内联；
#   Mermaid 固化为内联 SVG；删除页面里全部指向 http(s)/协议相对的外链
#   <script>/<link> 及渲染器内联脚本；
#   最后阻断一切 http(s) 请求重新加载复验（公式/图表/图片数须与源一致、CSS 已落地）
#   通过后才落盘，失败则原文件保持不动。

# 只检查是否已烘焙：退出码 0 = 已完全离线；2 = 尚有 CDN 依赖（还没烘焙）
.cache/venv/bin/python ~/.agents/skills/paper-analyzer/scripts/bake_offline.py index_standalone.html --check
```

- 资源来自 skill 自带的 `vendor/`（KaTeX css/js/auto-render、mermaid.min.js、20 个 woff2 字体，
  共约 3.7MB）：渲染时把页面里的 CDN URL 改写成本地 file:// 路径、样式与字体读本地，
  **整个烘焙过程零网络**，也绕开系统代理问题。vendor 缺失时才回退 CDN / npmmirror 镜像 /
  `--no-proxy-server` 直连逐档重试（需网络），抓到的资源会自动补种回 vendor/。
- **烘焙是破坏性转换**：产物里不再有 `$$` 源码。之后要改内容，必须回 index.html 改 →
  重跑第三步、第四步，不要直接编辑烘焙产物。
- 复验通过后可加 `--shot 首屏.png` 目视抽查公式排版；确认交付无误后 `.bak` 在 Round 7 一并清理。
- 体积预期增加约 0.3–0.5 MB（20 个 KaTeX woff2 字体的 base64）。

**交付的是 `index_standalone.html`（烘焙后的完全离线版），不是 `index.html`。** 两个文件都在没问题——
index 留作可维护的源（以后要改就改它，再走一遍第三、四步），standalone 是拿去分享的那个。但**交付时要说清哪个是最终件**，
别让人误取 index 发出去（分享时只发 HTML、忘了发图目录，接收方看到的就是一整套裂图）。

- 内嵌后单文件通常 5–10 MB（8 张论文插图 base64 后膨胀约 1/3）。这是可接受的代价，不要为压体积退回外链。要压就压图片本身的质量或宽度（JPEG q≈88、宽 ≈1700px），不要改成引用。
- **不要用 `--in-place`**：那会把 index.html 本身变成几 MB 的重件，之后每次改措辞都要在这个巨型文件上定位，得不偿失。
- **交付件里不允许残留任何 CDN 外链**——第四步烘焙负责清零，Round 6 清单里 `bake_offline.py --check` 退出码 0 是交付门槛。

### Round 6：自我审查 ⛔

逐项检查，不通过则修改直到通过。

**审查对象是 `index.html`**（轻量版），在浏览器里实际打开看。审查通过后才执行 Round 5 第三步转 standalone、
第四步烘焙；转了 standalone 若又改动内容，必须回到 index 改、重新审查、再重跑第三、四步，不要直接编辑 standalone。

#### 6.1 渲染验证（固定流程）⛔

⛔ **禁止为了验证而下载浏览器。** 先探测复用本机已有 Chromium；失败也不要退回 IAB / QuickLook
（验证方式见下方"不可靠清单"），而是与用户确认后再决定是否下载。

**准备（每个项目一次）：** 项目内 venv；pip 默认走本地缓存，重复安装不会重新下载。

```bash
python3 -m venv .cache/venv
# ⚠️ pip 默认走清华镜像：官方 PyPI 常断流（实测 43MB 的 playwright 卡在 4.7MB 反复重试）
.cache/venv/bin/pip install -r ~/.agents/skills/paper-analyzer/requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple
# pymupdf 出图用（Round 1.5），playwright 渲染验证（6.1）与烘焙（第四步）用
```

**执行：** 用本 skill 自带脚本，**放在 `file://` 下直开 index.html**——headless Chromium 能正常加载
相对路径图片与 CDN 资源，不需要起本地 HTTP 服务器（起服务器可能被审批拦截）。

```bash
.cache/venv/bin/python ~/.agents/skills/paper-analyzer/scripts/verify_render.py .
# 自动对照 index.html 核对公式数/图片数，输出渲染数据 + build/shots/segNN.jpg 分段截图
# 退出码 0 = 数据全部达标；非 0 = 回 index.html 修改后重跑
```

渲染验证只针对 index.html。**不要拿 verify_render 跑烘焙后的 standalone**——它按 `$$` 对照公式数，
烘焙后源码已不在文件里，对照必然失败；烘焙产物的验证由 bake_offline.py 内置的断网复验完成。

Chromium 复用顺序（脚本已内置，不下载）：`CHROMIUM_PATH` 环境变量 → macOS
`~/Library/Caches/ms-playwright/` 下的 headless shell / Chromium.app → Linux `~/.cache/ms-playwright/`。

**数据达标后逐段目视过一遍截图**（图片/公式/表格/分栏）——这是"在浏览器里实际打开看过"的证据。

⛔ **以下方式已验证不可靠，不要改用：**

- **ZCode 内置浏览器（IAB）截图**：`surface preparation timed out`（3s 上限）常态出现，
  把页面缩短到一屏也照样超时——截图功能整体不可用。
- **qlmanage（系统 QuickLook）**：只做静态渲染——CSS 生效，但**不执行 JS**（公式显示为 `$$` 源码）、
  **不加载相对路径图片**，只能看排版，验证不了公式和图片。
- **整页 `clip` 截图**：页面超过 **16384px** 会被 Chromium 拒绝（`Clipped area is either empty
  or outside the resulting image`）→ 必须滚动 + 视口截图（verify_render.py 已处理）。
- **`playwright install chromium`**：默认 CDN 下载常极慢或卡死（实测 15 分钟 0 进度）。
  本机确实没有可复用二进制时，先告知用户体积（150MB+）再决定。

**止损原则**：任何渲染手段先做一次冒烟（30 秒内能否出结果），失败立即换路径，不要对同一失败方式
反复重试——排查 IAB 截图曾空耗四轮。

### Round 7：清理（交付后的固定动作）⛔

**验证通过、standalone 已生成、交付说明已发出后，必须清掉本次流程的全部过程产物，
只保留交付物与其源文件。** 删除一律走系统废纸篓（不用 `rm`）；截图等"审查证据"若用户可能想留，
删除前先告知落点。

**删除（存在才删）：**
- 渲染验证截图目录（`build/shots/`）及任何渲染测试页、临时 HTML
- 烘焙备份与残留（`index_standalone.html.bak`、`*.baking.tmp.html`、`*.cdnmirror.tmp.html`；
  确认交付无误后移废纸篓）
- 渲染/烘焙用的 venv（项目 `.cache/venv` 或 `$TMPDIR` 下的临时环境）
- 残缺/中断的浏览器下载缓存（如 `playwright install` 中断留下的目录）
- 一次性辅助脚本（复制到项目里的渲染脚本等；本 skill 自带的脚本不算项目产物）

**保留：**
- 交付件 `index_standalone.html` 与源文件 `index.html`、`README.md`
- `assets/figures/`（index.html 引用它，属于源文件的一部分；standalone 已内嵌全部图片）

清理后在 README 记录：交付物清单、验证结论、清理日期。项目里不应残留任何可再生的中间产物——
下一个人打开目录时，看到的应该只有交付物、源文件和说明。

---

## 三风格详细要求

---

### storytelling（故事型）— 像一篇公众号爆文

**硬标准**：
- 字数 ≥ 3000
- 段落 ≥ 15
- 引用论文原文 ≥ 3 处
- 生动类比/比喻 ≥ 2 个
- 结尾金句 1 句

**结构要求（按顺序，缺一不可）**：

```
1. 钩子开头（2-3段）
   — 反常识问题 / 引人共鸣的场景 / 让人"等等再说一遍？"的事实
   — 不要直接讲技术。先让读者好奇。

2. "为什么会这样"（3-4段）
   — 解释现有方法的逻辑和它的瓶颈
   — 用简单例子说明
   — 让读者感到"确实需要一种新方法"

3. 核心洞察（1-2段）
   — 论文最关键的那一句话发现
   — 用一句话说清楚 + 一个类比强化

4. 逐图展开（全文最重点，按主图数量分节）
   — Figure 1 → Figure 2 → …，每张主图独立一节
   — 以本图的研究问题推进故事，逐面板讲清怎么做、看到了什么、意味着什么
   — 在对应图中穿插方法类比、新旧方法对比及关键实验数据
   — 引用论文原文（公式/算法描述等）≥ 3 处，用表格呈现相关对比
   — 每图结尾承接下一图要解决的问题

5. 深层意义（2-3段）
   — 这个工作对行业意味着什么
   — 不止一个角度：技术意义、产业意义、方法学意义

6. 局限（1-2段）
   — 作者自述的局限 + 你的判断

7. 收束（1段）
   — 回到开头的场景/问题，形成闭环
   — 读者带着"我懂了"的感觉离开

8. 金句
   — 一句话，让人能记住并转述
```

**写法要求**：
- 多用"你"和读者对话（"你有没有想过""你猜怎么着"）
- 段落短，一段不超过 4 句话
- 技术词出现时要立刻给"人话解释"
- 数据要翻译成可感知的东西（"15 斤荔枝"而不只是"15 斤"）

---

### academic（学术型）— 比论文更清晰的深度解析

**硬标准**：
- 字数 ≥ 4000（⚠️ 学术型必须长于故事型）
- 段落 ≥ 20
- 论文公式引用 ≥ 5 处（用 KaTeX 渲染）
- 正文所有 Figure 逐张独立成节、逐面板解读（保留原图编号），并关联支撑结论的补充图
- 实验数据表格 ≥ 2 张
- 代码段 ≥ 2 段（如有代码）
- 指出局限 ≥ 2 处

**结构要求**：

```
1. 论文元信息
   标题 · 作者 · 链接 · 代码状态

2. 一句话总结（100字内）

3. 研究背景与动机（4-5段）
   — 这个领域在解决什么问题
   — 现有方法及其局限（按时间线或方法论分类）
   — 本文的出发点

4. 预备知识（2-3段，如需要）
   — 理解本文需要的核心概念
   — 本文用到的基础方法简介

5. 逐图精读（全文最重点，至少 8 段，按主图数量分节）
   — Figure 1 → Figure 2 → …，每张主图独立一节，不按方法/实验另写一套平行主体
   — 每图包含：研究问题 → 实验/方法与对照 → 逐面板读图 → 证据支持的结论 → 下一图
   — 在对应图中解释创新点、方法差异、实验设置、主要结果、消融及必要的源码
   — 公式用 $$...$$ KaTeX 渲染；表格与补充图紧跟其所支撑的主图
   — 关键数值、统计标记与结论对应到具体 Figure/panel，说明证据能回答什么

6. 讨论（2-3段）
   — 方法的适用边界
   — 未解决的问题
   — 对未来工作的启示

7. 局限分析（2-3段）
   — 作者自述 ≥ 1 处
   — 你的独立判断 ≥ 1 处

8. 结论（1-2段）
   — 凝练贡献
   — 展望
```

**写法要求**：
- 保持学术严谨但不死板——比论文好读
- 每个公式后要跟一句"人话"解释：这个公式在说什么
- 引用论文的 Fig/Table/Section 编号
- 表格数据要有解读，不只贴数据
- 数学符号首次出现要解释含义

---

### concise（精炼型）— 最快掌握核心

⚠️ **精炼 ≠ 敷衍。精炼是信息密度极高、但该有的全有。**

**硬标准**：
- 字数 ≥ 1200（不能低于这个数）
- 必须有：核心摘要盒 + 表格 + 可视化图表 + 金句
- ⚠️ **必须包含至少 1 个 Mermaid 图表**（架构图或对比图）

**结构要求**：

```
1. 头图（Mermaid图表）—— 全文最核心架构/对比的一张图
   类型可以是：flowchart（流程图）、graph（对比图）、或 timeline

2. 核心摘要盒
   — 5 行以内
   — 覆盖：做什么 / 怎么做 / 效果 / 适用场景

3. 逐图速读（全文主体，每张主图一节）
   — Figure 1 → Figure 2 → …，全部覆盖
   — 每图用紧凑段落说明问题、方法、各 panel 的关键观察、结论及与下一图的联系
   — 同类 panel 可合并说明但保留编号；压缩措辞，不省略整张主图

4. 核心数据表
   — 最多 5 行数据
   — 突出和 baseline 的对比

5. 金句收尾
```

**Mermaid 图表示例**（⚠️ 节点文本避免中文特殊字符，用英文或简单ASCII。用 `<br/>` 换行）：
```mermaid
flowchart TB
    subgraph DSA["DSA: 64 heads scan all L tokens"]
        Q1[Query] --> H1[Head 1..64]
        H1 --> TK1[Score: O(64L)]
    end
    subgraph MISA["MISA: route to h=8 heads"]
        Q2[Query] --> RTR[Router: O(64M)]
        RTR -->|top-8| H2[8 active heads]
        H2 --> TK2[Score: O(8L)]
    end
    DSA -->|8x fewer heads| MISA
```

---

## HTML 输出模板

生成HTML时使用此模板，确保含 KaTeX 公式渲染 + Mermaid 图表支持：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>论文标题 — 深度解读</title>
<style>
:root{--text:#1a1a1a;--bg:#fafaf8;--accent:#2563eb;--muted:#6b7280;--border:#e5e7eb;--code-bg:#f3f4f6}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,"PingFang SC","Noto Serif SC",serif;color:var(--text);background:var(--bg);line-height:1.85;padding:2.5rem 1.5rem;max-width:720px;margin:0 auto;font-size:17px}
h1{font-size:2rem;margin:0 0 .3rem;line-height:1.3}
h2{font-size:1.35rem;margin:2.8rem 0 .8rem;color:var(--accent);padding-bottom:.4rem;border-bottom:1px solid var(--border)}
h3{font-size:1.1rem;margin:1.5rem 0 .5rem;color:#333}
.meta{color:var(--muted);font-size:.9rem;margin-bottom:2.5rem;line-height:1.8}
.meta a{color:var(--accent);text-decoration:none}
blockquote{border-left:3px solid var(--accent);padding:.6rem 1.2rem;margin:1.5rem 0;background:#f0f4ff;border-radius:0 8px 8px 0}
pre{background:var(--code-bg);padding:1rem 1.2rem;border-radius:8px;overflow-x:auto;font-size:.85rem;line-height:1.5;margin:1.5rem 0;border:1px solid var(--border)}
code{font-family:"SF Mono","Fira Code",monospace;font-size:.9em}
p{margin:1rem 0}
strong{color:#111}
table{width:100%;border-collapse:collapse;margin:1.5rem 0;font-size:.93rem}
td,th{border:1px solid var(--border);padding:.6rem .9rem;text-align:left}
th{background:#f9fafb;font-weight:600}
.summary-box{background:linear-gradient(135deg,#f0f4ff,#faf5ff);padding:1.5rem;border-radius:12px;margin:1.5rem 0}
.summary-box h3{margin:0 0 .5rem;color:var(--accent)}
.golden{font-size:1.25rem;font-weight:600;color:var(--accent);text-align:center;padding:2rem 1rem;border-top:2px solid var(--accent);border-bottom:2px solid var(--accent);margin:2.5rem 0;line-height:1.5}
@media(max-width:600px){body{font-size:16px;padding:1.2rem 1rem}h1{font-size:1.5rem}}
</style>
<!-- KaTeX -->
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body,{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}]})"></script>
<!-- Mermaid -->
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>mermaid.initialize({startOnLoad:true,theme:'default',securityLevel:'loose'});</script>
</head>
<body>
<!-- 内容 -->
</body>
</html>
```

**公式用 `$$...$$` 或 `$...$`，KaTeX 自动渲染。**
- ✅ 正确：`$H^I$`、`$H^{I}$`、`$\mathbf{q}_{t,j}^I$`
- ❌ 错误：`$H^\I$`（`\I` 未定义）、`$H^I$` 写在 `<pre>` 标签内

**Mermaid 图用 `<pre class="mermaid">...</pre>` 包裹。节点文本避免中文标点和特殊字符。**

---

## 自我审查清单（Round 6）

生成后逐条检查，不通过则修改：

### 通用

（下面清单分三段执行：内容项在 **index.html** 上审；standalone/烘焙两项在**交付件**上验收；
最后一项是收尾核对。审查顺序跟随 Round 5 的四步。）

- [ ] 字数达标？（story≥3000 / academic≥4000 / concise≥1200）
- [ ] 引用论文原文 ≥ 3 处？
- [ ] 正文主体按 Figure 逐张独立成节，目录与标题保留图号，逐图精读占主要篇幅？
- [ ] Figure 清单与正文逐一对应，所有主图及其 panel 均有解读，没有仅贴图或复述图注？
- [ ] 每图讲清问题、方法/对照、读图要点、关键观察、证据支持的结论与前后图的联系？
- [ ] 原图贴近对应讲解，图号、图例与面板标签完整，缺失或不可辨认的内容已标注？
- [ ] 支撑关键结论的补充图已在相应主图处解释，其余已取得的补充图已逐张简述并索引？
- [ ] 核心创新、必要背景、公式及代码已在相关 Figure 中深度展开？
- [ ] 至少 1 个实验结果做深入解读？
- [ ] 代码状态已提及？
- [ ] 有代码则源码 ≥ 2 段 + 文件路径？
- [ ] 指出局限 ≥ 2 处（至少 1 处是作者自述的）？
- [ ] HTML 格式完整，可在浏览器打开？
- [ ] 无 AI 套话（"深入探讨""至关重要""值得注意的是"）？
- [ ] **交付的是 standalone 单文件版？图片全部 base64 内嵌，无 `<img src="相对路径">`？**
- [ ] **终审是在 `index.html`（轻量版）上做的，并在浏览器里实际打开看过？**
- [ ] **审过之后才转的 standalone，且交付时说明了哪个是最终件？**
      （`inline_images.py index.html --check` 对 index 返回 2 是正常的：index 允许留外链，交付件不允许）
- [ ] **standalone 已烘焙为完全离线静态版？**（`bake_offline.py index_standalone.html --check` 退出码 0：
      无任何 CDN script/link、公式为静态 `.katex` 标记、Mermaid 为内联 SVG、断网复验通过。
      交付说明里不再需要"离线会失效哪些外链"的免责——因为不存在外链）
- [ ] **6.1 渲染验证已跑过，数据达标（退出码 0）且截图逐段看过？**
- [ ] **Round 7 清理已执行？**（过程产物已移废纸篓，目录只剩交付物/源文件/说明）

### storytelling 专属
- [ ] 有钩子开头？
- [ ] 有 ≥ 2 个类比/比喻？
- [ ] 用"你"和读者对话？
- [ ] 有收束段落形成闭环？
- [ ] 有金句？

### academic 专属
- [ ] 字数 ≥ storytelling？
- [ ] 公式 ≥ 5 处（KaTeX 渲染）？
- [ ] 所有正文 Figure 已逐图逐面板解读，关键结论可追溯到具体图号/panel？
- [ ] 实验数据表 ≥ 2 张？
- [ ] 逐图精读主体 ≥ 8 段，方法与实验解释已融入对应图节？

### concise 专属
- [ ] 有 Mermaid 图表？
- [ ] 有核心摘要盒？
- [ ] 有对比数据表？
- [ ] 每张主图均有独立速读段落，各 panel 的关键信息未因精简而遗漏？
- [ ] 有金句？
- [ ] 字数 ≥ 1200？

---

## 参考文件

- `styles/storytelling.md` — 故事型补充规范
- `styles/academic.md` — 学术型补充规范
- `styles/concise.md` — 精炼型补充规范
- `styles/with-formulas.md` — 公式详解
- `styles/with-code.md` — 代码分析规范
- `scripts/generate_html.py` — HTML生成辅助脚本（markdown → HTML，含 base64 内嵌图片）
- `scripts/verify_render.py` — 渲染验证（固定流程，见 6.1）：复用本机 Chromium 打开 index.html，
  自动对照核对公式数/图片数并检查溢出与 `$` 残留，输出 `build/shots/` 分段截图；找不到本机
  Chromium 时直接报错退出（不下载）
- `scripts/inline_images.py` — 把已写好的 HTML 转成 standalone 单文件版（图片全部 base64 内嵌），
  带 `--check` 可判断是否已是单文件、`--in-place` 就地覆盖并备份
- `scripts/bake_offline.py` — 烘焙为完全离线静态版（Round 5 第四步，强制）：headless Chromium 渲染后，
  KaTeX 结果固化为静态标记并内联 katex.min.css + woff2 字体、Mermaid 固化为内联 SVG、删除全部外链
  `<script>/<link>`，再阻断 http 请求复验通过才落盘；`--check` 判断是否已烘焙，`--shot` 出首屏截图。
  Chromium 复用顺序同 verify_render.py（不自动下载）。渲染与样式默认走 skill 内置 `vendor/`（零网络），
  vendor 缺失时回退 CDN/镜像/直连并自动补种
- `vendor/` — 烘焙离线资源（随 skill 提交，单文件均 <50MB）：`katex/`（katex.min.css、katex.min.js、
  auto-render.min.js、fonts/ 20 个 woff2）、`mermaid.min.js`
- `requirements.txt` — Python 依赖清单（pymupdf、playwright），配合清华镜像一条命令重建项目 venv
