# skill-hub

我在用的编码 agent 自定义 skills 合集，共 29 个。覆盖论文与申请写作、图表与报告排版、单细胞 RNA-seq 与科研方法规划、数据结论分级、Git 提交、界面去 AI 味与批注修改、任务编排与计划清单、子代理模型与思考档位设置，以及一批约束 agent 行为的写作/流程规范。

这些 skill 统一装在 `~/.agents/skills/<名字>/` 下，这里是唯一真源。DSH / dsh-tui、Codex、ZCode、MiniMax Code、Antigravity 这类会扫描通用 skills 根的 agent 都能直接读到，不需要再往各自的 skills 目录里复制或软链。

每个 skill 是一个目录，核心是一份 `SKILL.md`：frontmatter 里是 `name` 与 `description`（描述同时决定 agent 何时自动触发），正文是给 agent 看的操作说明；部分 skill 还带 `scripts/`、`references/`、`assets/`、`styles/` 等辅助文件。

## 目录

| Skill | 一句话用途 | 附带内容 |
|---|---|---|
| [academic-humanizer](./academic-humanizer/) | 学术写作与基金申请的 AI 腔清理，数字、结果、引用一个不改 | `assets/`、`examples/before-after.md`、`LICENSE`、`README.md` |
| [agent-handoff](./agent-handoff/) | 把项目进度写成零上下文可接手的 `HANDOFF.md` 并持续维护 | `assets/HANDOFF-template.md` |
| [anti-defensive-writing](./anti-defensive-writing/) | 论文写作与 rebuttal 的反防御性写作：只围绕最值得发表的价值组织叙事 | SKILL.md |
| [archify](./archify/) | 架构/流程/时序/ERD 等图表与一页 explainer，输出可交互的独立 HTML | `bin/`、`references/`、`schemas/`、`renderers/`、`recipes/`、`examples/`、`package.json` |
| [codex-remote-magpie](./codex-remote-magpie/) | 维护「远程 Codex + 模型/MCP 回本机 magpie + 出网域名分流」链路 | SKILL.md |
| [codex-ssh-cockpit](./codex-ssh-cockpit/) | 排查 Codex 经 SSH 用远程 CLI、Cockpit 网关、代理与手机访问 | `agents/openai.yaml`、`references/setup-and-troubleshooting.md` |
| [course-pack](./course-pack/) | 从 Word/PDF 提取主观题与答案，生成可导入题架的课程包 | `references/format.md`、`course.schema.json`、`questions.schema.json`、示例 |
| [data-claim-grading](./data-claim-grading/) | 数据结论分级：观测边界、四种「不支持」、观察/推论/假设分层 | `references/prompt-template.md` |
| [de-slop](./de-slop/) | 给界面去 AI 味：截图对清单做减法，纠正写进 `DESIGN.md` | SKILL.md |
| [edithere](./edithere/) | 让用户在截图上批注、移动和缩放组件，读结构化反馈后再改 | `references/local-installation.md` |
| [git-commit](./git-commit/) | 通用 Git 提交：先审核暂存内容与机密/大文件，再 commit 或推送 | SKILL.md |
| [good-learning](./good-learning/) | 按教材考纲制定备考计划，逐日讲解、出题、记错题并调整 | `references/`、`scripts/`、`examples/`、`requirements.txt`、`LICENSE` |
| [grill](./grill/) | 分轮追问计划或决定，直到重要未知暴露 | `agents/openai.yaml`、`LICENSE`(MIT) |
| [grill-to-agents](./grill-to-agents/) | 追问后生成可复制的 Markdown 执行清单交给其他 agent | `agents/openai.yaml`、`LICENSE`(MIT) |
| [i-have-adhd](./i-have-adhd/) | 把输出塑造成适合 ADHD 读者：动作先行、多步编号、每轮复述状态 | `agents/gemini.toml`、`agents/openai.yaml` |
| [lieflat-less-ai-tone](./lieflat-less-ai-tone/) | 按白名单改写 AI 写作痕迹，未命中的文字逐字保留 | SKILL.md |
| [markdown-task-plan](./markdown-task-plan/) | 把研究/整改/收尾工作写成给执行 agent 的自然语言任务清单 | `agents/openai.yaml`、`assets/example.md`、`references/task-guide.md` |
| [md-render](./md-render/) | 把 markdown 长文档排版成 HTML，审过后再转 A4 PDF | 4 个 `scripts/*.cjs`、`references/gotchas.md`、`references/setup.md` |
| [model-tagger](./model-tagger/) | 选 helper 前查每个模型的手写标注，按任务挑合适的模型 | `models.md` |
| [paper-analyzer](./paper-analyzer/) | 以 Figure 为主线把论文转成深度 HTML 长文，交付完全离线版 | `styles/` 5 份、`scripts/` 6 个 Python 脚本、`vendor/`、`requirements.txt`、封面 prompt 文件 |
| [r-code-requirements](./r-code-requirements/) | R 代码注释规范 + 强制把代码落盘到项目 `.R` 脚本 | SKILL.md |
| [research-method-planner](./research-method-planner/) | 检索核实文献与数据，设计湿/干实验或联合研究的方法方案 | `agents/openai.yaml`、`references/`（湿实验、干实验、数据发现） |
| [research-report](./research-report/) | 把项目研究进度总结成 markdown 报告，落在项目根 `report/` | `scripts/pdf2png.sh` |
| [seurat-qc-annotate](./seurat-qc-annotate/) | 单细胞 RNA-seq：QC 过滤 → 细胞周期 → Harmony 聚类 → 双筛 marker → 注释 | SKILL.md |
| [stc](./stc/) | 简明技术性中文：按场景写、改、审中文，规则与词表可查 | `rules/`、`dictionary/`、`tools/`、`snippets/`、`assets/`、`evals/`、`package.json` |
| [stop-that-shit](./stop-that-shit/) | 压掉猜测性防御与范围蔓延，按 Stop Ladder 实现与验证 | `agents/openai.yaml`、`LICENSE`(MIT) |
| [subagent-model](./subagent-model/) | 查看或设置子代理的底层模型与思考档位，并说明生效时机 | `scripts/subagent_model.py` |
| [task-orchestration](./task-orchestration/) | 编排、委派、整合有依赖的多步骤任务，关键结果安排独立审核 | SKILL.md |
| [typesafe-ai](./typesafe-ai/) | 用 TypeSafe 的判断模型（如 Jev）做带类型的决策集成 | `LICENSE`(MIT) |

## 安装与使用

安装位置就是 `~/.agents/skills/`，不需要再往每个 agent 的 skills 目录里分发：clone 本仓库到该路径即等于全部安装。

```bash
# 直接装到通用 skills 根（推荐）
git clone <本仓库地址> ~/.agents/skills

# 已存在时更新
cd ~/.agents/skills && git pull
```

只想要其中几个时，把它们复制或软链进 `~/.agents/skills/` 即可（`~/skill-hub` 是仓库的另一份 clone）：

```bash
# 方式一：拷贝（独立副本，改动不影响本仓库）
cp -r ~/skill-hub/agent-handoff ~/.agents/skills/

# 方式二：软链（仓库更新后直接生效，适合持续维护）
ln -s ~/skill-hub/md-render ~/.agents/skills/md-render
```

装好后按各 skill 的描述触发：既可以在对话里用自然语言（如「把这篇文章做成深度解读」），也可以直接调用带 `/` 前缀的显式命令（如 `/i-have-adhd`、`/paper-analyzer <论文链接>`）。部分 skill 有前置依赖（见下节），按需先装好本机环境。

## Skills 详情

### academic-humanizer

针对学术写作（论文各节、摘要、related work、rebuttal）与基金申请（NSF Project Summary/Description、NIH Specific Aims 等）的 AI 腔清理。做法是先审计再改写：列出每处 AI 痕迹与每个实证论断的证据状态，再在保持结构、论断与引用不变的前提下改写，并交一份改动清单。硬约束是数字、结果、引用一律不动，也不用于规避 AI 使用披露；基金申请另有单独一层，保留愿景语言、把主张对齐到可行性。附 `assets/` 里的横图与示例图、`examples/before-after.md`。

### agent-handoff

把一个项目的当前状态写成任何接手 agent 都能「零上下文继续」的 Markdown 交接文档，固定落盘到项目根目录的 `HANDOFF.md`。触发说法包括「写交接文档」「交接给下一个 agent」「更新 HANDOFF」「handoff」等，即使没说 Markdown 或文件名也会用；文档一经建立，后续完成节点、出现阻塞、关键决策变化、会话收尾时都要主动同步更新。显著特点是把「读者是零上下文的接手 agent」当硬标准：只写可核验事实、每条结论带证据位置、下一步精确到 `文件:行号` 或第一条命令。附带 `assets/HANDOFF-template.md`，新建时复制到目标项目再填；项目里只有旧版 `HANDOFF.html` 时，先核对事实再迁移到 Markdown，之后只维护 Markdown 版。

### anti-defensive-writing

论文写作、修改、压缩、rebuttal 与实验组织全流程的「反防御性写作」：把论文当学术发布会，而不是项目总结、实验日志或自我审查报告。只围绕真正领先或不可替代的价值组织叙事，不平均展示、不主动示弱、不写实验流水账、不替审稿人攻击自己；不占优的指标不设为主战场，必要时重构整个故事。遇到不理想材料按固定优先级处理：删无关内容 → 收缩主张 → 换评价维度 → 解释合理权衡 → 重组实验 → 重写故事 → 最后才做必要说明。只含 SKILL.md。

### archify

把架构、流程、时序、数据流、生命周期/状态、ERD、类图、树、时间线、瀑布图做成可探索的独立 HTML（明暗主题、动效、可导出图片/SVG/WebM），也能把结论做成一页 explainer。接受需求描述或 Mermaid；画真实代码库时先去仓库取证，示例只教形状、不提供事实。产物带校验门禁：候选文件写完后直接跑 `finalize`，通过才算交付。附 `bin/` 六个 CLI 脚本、`references/`（写作约定、仓库取证、explainer 规范）、`schemas/` 与 `renderers/`。

### codex-remote-magpie

维护「远程 Codex + 模型/MCP 回本机 magpie + 出网按域名分流」这条链路的运维 skill：SSH 反向转发与 ControlMaster 承载、服务器 mihomo 本地规则代理、模型清单/MCP hub/skills 同步，以及给新服务器从零配置。排障覆盖模型不通、出网失败、MCP 401、端口警告与转发残留；明确只开 3425（模型与 MCP）和 58922（出网）两条远端端口，并记下了哪几种做法会静默失效。只含 SKILL.md，配套脚本在 `~/Documents/DSH/codex-remote/scripts/` 与 Ferret 项目里。

### codex-ssh-cockpit

配置或排查 Codex 经 SSH 使用远程 CLI、Cockpit Tools 本机网关和本机代理，以及手机访问 SSH 对话。先分清三条链路再动手：桌面 → SSH → 远程 app-server、远程 CLI → 隧道 → 本机网关、远程 app-server → 代理 → ChatGPT → 手机；每种现象（`socket hang up`、账号同步失败、后台没继承代理、手机看不到对话）对应手册里的一节。硬约束是凭据只报告存在、类型和权限，私钥、网关 key、OAuth token、配对码不得写进 skill、日志或工作区副本。附 `references/setup-and-troubleshooting.md` 与 `agents/openai.yaml`。

### course-pack

从用户提供的已整理 Word 或 PDF 里提取主观题（简答、论述、问答、要求写出过程的计算题）、标准答案与随题内容，生成可导入题架的课程文件夹。原文有评分细则就沿用得分点与分值比例；只有标准答案时提取可独立判断的得分点，原文没给分值就用等权。缺答案、题图不可辨或题答对应不明时先列缺项清单，不猜。输出 `course.json`、`questions.json` 与图片，交付前校验 JSON、题目 ID、得分点和图片路径。附 `references/format.md`、两份 JSON Schema 与示例。

### data-claim-grading

数据分析的结论分级规范：先列出本批数据的观测边界（样本、测量层、时间、覆盖与灵敏度、能分辨的最小差异），再把「数据不支持」拆成反证、未观测、无法判定、未达阈值四类——只有反证能用来否定发现。结论分观察、推论、假设三层写，每条假设必须写明支撑它的观察和能证伪它的数据。找机制、找病因这类任务分生成、判定、汇总三段，全部在当前会话完成、不用子代理，避免停在「候选 + 自我否定」的草稿。附 `references/prompt-template.md`。

### de-slop

给做完的界面去 AI 味：先截图，再对着清单逐条做减法——删除测试、渐变与发光、图标、卡片层级、字号数量、圆角、文案、动画。颜色、字体、圆角的具体取值以项目根目录的 `DESIGN.md` 为准，没有就照用户说的，不自己定。改完重新截图再查一遍，交差时附前后对比并列出改了哪几条；用户每纠正一次审美就写回 `DESIGN.md`，同一个意见不用提第二遍。只含 SKILL.md。

### edithere

通过本地 `edithere-cli` 把截图或设计图交给用户批注、移动和缩放组件，等用户明确提交后读取结构化反馈，再完成当前任务范围内的修改；工具本身不改网页源码。执行前先定位 CLI（用户给的路径 → `references/local-installation.md` 的记录 → `EDITHERE_CLI` → PATH → 默认安装目录），并按 `--version` 判断能力：0.9.8 起支持图片与 `.edithere` 项目，视频要 0.10.0 起。在受限沙箱里要选允许访问桌面的执行入口，不靠反复重启程序猜状态。附 `references/local-installation.md`。

### git-commit

通用 Git 提交 skill，任何语言/项目类型可用：把当前项目改动提交到本地 git，需要时推送/同步到远程仓库——远程已存在则直接推送，用户要求上传且远程不存在时用 `gh` 按项目文件夹名新建私有仓库。由 upload-r-to-git 泛化而来，核心保留提交内容审核：机密凭据（`.env`、密钥、硬编码 API key）、超 100MB 大文件、原始数据、系统垃圾与依赖/构建产物一律拦截，判不准的文件单独问用户；提交前必须向用户展示待提交文件清单、得到明确确认后才 commit/push，用户只要「提交」时即使远程已存在也不推送。触发说法包括「提交一下」「commit」「推送」「上传/同步到仓库」，R 项目同样适用。依赖本机已配置好的 `gh` CLI 与 SSH 身份，并内置通用 `.gitignore` 模板。只含 SKILL.md。

### good-learning

按教材、考纲、历年题和每天可用时间制定备考计划（有明确目标分数或名次时改用目标模式），逐日讲解、出题、记错题并据反馈调整进度。知识清单与备考计划是两份独立文件；每日课程同时导出紧凑、宽松两个 PDF 版本。硬约束是所有 PDF 先生成可重编译的 `.tex`，再由 XeLaTeX 或 LuaLaTeX 实际编译，不用网页打印或办公软件导出替代。附 `references/`（检索、计划、每日学习、导图、LaTeX 导出）、`scripts/` 三个渲染脚本与 `requirements.txt`。

### grill

仅在用户明确调用（或明确要求拷打/分轮追问当前想法）时，分轮追问其计划、决定或想法，直到重要未知暴露出来。开始前先让用户选拷打强度（浅问 / 常规 / 细问 / 深挖 / 拷打五档），可随时调整；只覆盖本次指定话题，用户要求总结、停止追问或转入执行即结束，不自动影响其他对话。追问遵循固定问题格式，并区分「能自己查清的事实」与「需用户决定的取舍」。目录内附 MIT License，版权归 Matt Pocock。

### grill-to-agents

基于 grill 的同一套追问流程，追问结束后产出一份可复制的 Markdown 执行清单，交给其他 agent 执行。触发条件是用户明确调用，或明确要求「追问后生成给其他 agent 的清单」。清单写成直接的执行指令、按依赖顺序列 `- [ ]` 步骤，并专门考虑跨设备交接（尽量用项目相对路径、不写死本机绝对路径与登录状态、未同步材料标「待提供」）。目录内附 MIT License，版权归 Matt Pocock。

### i-have-adhd

把每一轮输出塑造成适合 ADHD 读者的形状：第一行给下一步动作、多步任务编号、最后一句话给一个两分钟内可做的动作、每轮复述当前状态、给具体时间估计、把已完成的工作显式可见、错误直说原因与修法，并禁掉开场白与收尾客套。用 `/i-have-adhd` 或「adhd mode」开启，说「stop adhd mode」后恢复默认风格。附带 `agents/gemini.toml` 与 `agents/openai.yaml`，可顺带装给 Gemini CLI / Codex 等其他 harness。

### lieflat-less-ai-tone

识别并改写写作中的 AI 痕迹，采用白名单式改写：只处理 SKILL.md 里明确列出的规则（如翻案腔、顿号罗列过密、相邻句同款、破折号/冒号滥用、序数词当小标题、翻译腔的几种结构等），未命中任何规则的文字必须逐字保留，也不改动文章框架。适用于写作完成后的成稿清理，每条规则都给了触发标记、改法和实测数据；若有同目录的风格文档，以风格文档为准。只含 SKILL.md。

### markdown-task-plan

按 STC 规则把研究分析、项目整改或收尾工作写成给执行 agent 的自然语言 Markdown 任务清单，接手者不依赖前序聊天即可执行。每项任务写清输入、做法、产物与可检验的完成标准，并标明前置任务和可并行关系；路径用项目相对路径，不绑定某台设备。生成清单不代表已运行任务，缺失信息要写成待核实项而不是补成事实。附 `agents/openai.yaml`、`assets/example.md` 与 `references/task-guide.md`。

### md-render

把带图、带表的 markdown 长文档（中文技术/科研报告最常见）排成可直接阅读的 HTML：屏幕端居中栏 + 两侧留白，图按原文位置插在段落间，表格列宽按实测写死（数值与文件名不被拆行），目录可点击；HTML 审查通过后再从同一份 HTML 转出 A4 PDF。触发说法包括「md 转 html」「报告做成网页/单文件 html」「排一下版」「顺便给一份 A4 pdf」。依赖 Node 环境：`marked` 必需，`playwright` + Chromium、`pdf-lib`、`pdfjs-dist` 分别用于测列宽、自检、转 PDF 与页码。`references/gotchas.md` 第 11 条记的是从 PDF 取插图的坑：出版排版里图 = 位图 + 矢量文字层，「提取嵌入图片」会把面板字母、坐标轴、图例等文字整批静默丢掉，正确做法是按整幅图区域渲染页面。附 4 个 `scripts/*.cjs` 与 `references/gotchas.md`、`references/setup.md`。

### model-tagger

创建或选择 helper（DSH 子代理 / teammate、herdr 里新开的 agent 终端、任意 CLI 的子任务）之前，先读本目录下的 `models.md`：一行一个模型，`- <模型 id> — <用户手写的一句话>`，留空即未标注。按任务匹配标注再选模型；空行按未标注处理，不能凭训练记忆补模型能力，选完要在回复里交代理由。`models.md` 一行一个模型、不分组，写的是裸名（`MiniMax-M4`、`deepseek-flash`、`Gemini 4 Neon`），SKILL.md 给出裸名到各 harness 参数的补全规则，调用时补、不写回文件。改标注就在分隔符后写，不需要重启。即使用户点名了模型，也会按该模型的标注调整给 helper 的约束（防防御性写作、限定改动面、拆机械步骤等）。SKILL.md 另含派发前打开各 harness 自动审批模式、helper 卡审批时由主 agent 读屏代批的约定。

### paper-analyzer

把一篇学术论文转成深度 HTML 长文，目标读者觉得「比我读论文还清楚」。走 6 轮强制工作流：获取全文 → 搜索并阅读开源代码仓库 → 深度分析 → 询问风格 → 写作输出 HTML → 自我审查；提供 storytelling / academic / concise 三种写作风格，各带篇幅与结构硬标准。触发方式是给论文链接、PDF 或粘贴文本。输出模板内置 KaTeX 公式渲染与 Mermaid 图表支持。要把论文原图嵌进 HTML 时有专设的 Round 1.5：不「提取嵌入图片」（那会静默丢掉图上的矢量文字层），改按整幅图区域渲染页面，`scripts/extract_figures.py` 固化了这套图区判定逻辑。交付口径是四步：先写轻量 `index.html` → 在 index 上终审 → 通过后用 `scripts/inline_images.py` 转 `index_standalone.html` → 最后用 `scripts/bake_offline.py` 烘焙成完全离线静态版（KaTeX/Mermaid 渲染结果固化为静态标记、字体 base64 内联、外链清零，断网与 Zotero 阅读器等受限 iframe 均可完整显示）。烘焙默认走 `vendor/`（skill 自带的 KaTeX css/js/字体与 mermaid.min.js，共约 3.7MB，单文件均小于 50MB），整个烘焙零网络；vendor 缺失时回退 CDN/镜像/直连并自动补种。附 `styles/` 下 5 份风格与专项规范、`scripts/` 下 5 个 Python 辅助脚本、`vendor/` 离线渲染资源、`requirements.txt` 及封面 prompt 文件。

### r-code-requirements

R 代码书写与落盘要求：注释只讲必要信息（代码自明处不写注释、禁解释性废话、禁装饰框与序号铺陈），`# 标题 ----` 短分节只留给阶段级，同组注释用冒号对齐清单，行内 `#` 说明「为什么」；并且所有 R 代码必须写入并持续更新到项目 `.R` 脚本，禁止只在对话中贴代码。触发场景是编写、修改或补全任何 R 分析代码（Seurat 单细胞、统计检验、绘图、数据整理等）。只含 SKILL.md。

### research-method-planner

科研方法规划：先明确研究问题、已有条件与研究阶段，再检索文献和数据并核实依据，设计湿实验、干实验或两者结合的方案。允许下载必要的小文件核查数据结构与可用性，但不执行实验、不跑用于回答科学问题的正式分析，也不把文献结果写成用户项目的实际结果。缺失关键信息时一次问不超过 5 个关键问题，同时继续做不依赖答案的设计；交付到研究人员或执行 agent 能据此实施的深度。附 `agents/openai.yaml` 与 `references/`（湿实验、干实验、数据发现）。

### research-report

把项目文件夹的当前研究进度总结成一份 markdown 报告，统一落在项目根目录的 `report/`（没有就新建，已有则按覆盖语义重建、旧版移入废纸篓），并附支撑结论的图与表。报告覆盖研究方向与问题、原始数据来源（带 accession）、关键方法与参数、当前进度、结果与结论、已知问题、后续方向等固定骨架，读者设定为没参与项目的人或 agent。红线是只写当前项目文件夹里、有出处的真实数据，查不到就标「未记录」，不许估算或编造，也不混入兄弟项目/其他会话/外部常识。附 `scripts/pdf2png.sh`（带多级回退链的 PDF 转 PNG 脚本）。

### seurat-qc-annotate

单细胞 RNA-seq 标准流水线，入口是已合并好的 Seurat 对象（含 sample 分组、条码已加样本前缀）。分阶段 A–E：QC 指标重算与带分位数/参考线标注的 QC 小提琴图 → 手动逐样本阈值过滤 → 细胞周期评分 → Harmony 批次矫正、肘图定 dims 与聚类 UMAP → FindAllMarkers 加 presto AUC / 供者 pseudobulk 双筛 marker → 细胞类型注释；也可只复用其中任一阶段。交付物是按数据改好并写入项目 `.R` 脚本的代码（可以不用运行），流程明确标注了每次应用前必须核对的修改点。依赖 R 环境（实测 R 4.5.3 + Seurat 5.5.1 + harmony 2.0.5，另需 ggplot2、patchwork、presto 等）。只含 SKILL.md。

### stc

STC（简明技术性中文）：按场景生成、改写或审阅中文——对话回复、文档、网页文案、给 agent 的指令各有独立规则。要求完整句子与自然语序、删掉客套和重复、同一个意思用同一个词，同时保留事实、数字、否定词、权限和真实的不确定性；任务回执固定分「做完了 / 需要你 / 知会」。规则在 `rules/`（`for-all` 加四个场景），词表在 `dictionary/`。附 `tools/`（构建、检查、测试）、`snippets/`、`assets/` 与 `evals/`。

### stop-that-shit

在完成被要求的工作的前提下，压掉猜测性防御和范围蔓延。做法是走 Stop Ladder：先弄清当前责任与已有保证 → 先用项目里现成的直接方案 → 只补具体缺口 → 按「检测到什么、拒绝或恢复改变了什么」判断防御要不要留 → 用项目自己的检查验收并收尾。触发于考虑额外加固、怀疑过度设计、反复验证死循环、或用户明确喊停；普通的校验、重试、依赖不算触发。附 `agents/openai.yaml`（Guard 钩子）与 MIT License。

### subagent-model

查看或设置「子代理用什么底层模型和思考档位」。流程是先列出本机可用模型让用户选、再问一轮思考档位，然后写进 ZCode 的子代理配置，并如实交代生效时机：Agent 工具的子代理要新会话或恢复会话才生效，workflow 子代理在本次对话内立即生效。触发说法包括「换子代理模型」「/subagent-model」，以及子代理报 `Provider unavailable` / `provider-not-found` / 缺思考档位时。附 `scripts/subagent_model.py`（只通过脚本写状态文件，不手写 JSON）。

### task-orchestration

编排并执行有依赖的多步骤任务：主 agent 负责理解目标、分配任务、整合产物与交付，按依赖、未知项和出错影响决定是自己做、拆分委派，还是先验证关键假设再编排。委派要给出目标、背景、输入及版本、改动范围、产物和验收条件，回收后核对实际产物与证据；有独立审核能力时，对关键结果安排未参与制作的审核 agent，发现影响验收的问题就修复并重跑受影响的验证。只含 SKILL.md。

### typesafe-ai

用 TypeSafe 的 System One 模型（如 Jev）做带类型的判断集成：应用把文本、图片和应用状态作为 state 传过去，拿回 Choice / Noul / Score / Box 与校准概率。核心做法是「判断给模型、决策留代码」——把决策拆成真值表式的判断，任何一点的去向都在代码里可见可测。请求语法、SDK、限制与当前模型行为以官方文档为准，不凭记忆写。附 MIT License。

## 致谢与许可

- `grill` 与 `grill-to-agents` 两个目录源自 Matt Pocock 的作品，目录内各附一份 MIT License，版权声明（Copyright (c) 2026 Matt Pocock）予以保留。
- 其余 skills 为本仓库作者本人编写。

---

这些 skills 偏向个人工作流，路径、外部服务、模型环境与软件版本都带有个人色彩（如依赖本机 Codex CLI、特定的 R/Seurat 版本或某台机器上的字体），他人使用需按自己环境调整。
