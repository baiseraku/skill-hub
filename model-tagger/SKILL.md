---
name: model-tagger
description: 创建或选择 helper（DSH 子代理 / teammate、herdr 里新开的 agent 终端、任意 CLI 的子任务）之前，先确认自动审批模式已打开，再查每个模型的特点并按任务挑合适的模型；helper 卡在审批时由主 agent 代批，不打扰用户。触发：派发子任务或开新终端跑 agent、给 helper 选模型、问「哪个模型适合 X」「用哪个模型做 Y」、helper 停下来等授权、比较模型的成本/能力/适用场景。
---

# 模型标注（model-tagger）

用户在 `models.md` 里给每个模型手写标注：适合什么、避开什么、成本与能力。
**这张表是判断依据，不是模型目录的替代品**——表里没有的模型不等于不能用，只是还没标注。

数据文件：本 skill 目录下的 `models.md`（与 SKILL.md 同级）。

## 派发前：先确认自动模式已打开

派 helper 之前先确认它不会在第一次工具调用就停下来等审批——**helper 的审批提示不会自动转到用户那里**，停住就是白等。按 harness 给启动参数：

| harness | 打开方式 | 备注 |
| --- | --- | --- |
| Codex | `codex -a never -s workspace-write …` | `-a never` 不再询问，`-s` 兜沙箱；要连沙箱一起跳过用 `--dangerously-bypass-approvals-and-sandbox`（默认别用）；`--approve-for-me` 是折中：审批走自动评审 |
| Antigravity | `agy --dangerously-skip-permissions`，或 `--mode auto` | 前者自动批准所有工具权限请求 |
| MiniMax Code | 全局 `~/.minimax/config.yaml` 写 `permissionMode: bypassPermissions` | 没有 CLI 开关；可选 `acceptEdits` / `bypassPermissions` / `plan` |
| DSH / dsh-tui | 启动带 `--permission-mode danger-full-access` 或 `DSH_PERMISSION_MODE=danger-full-access`；会话内 `Shift+Tab` 切到「完全访问」 | DSH 的 `approval: never` 是**拒绝**，不是自动批准；子代理随主会话的权限面 |
| herdr 起的终端 | `hc run "<上面那条完整命令>"` | 起 helper 时把参数一起带上，别起完再补救 |

已经跑起来、又没带自动模式的 helper：`hc kill <t>` 后按上面的命令重起，不要靠逐条代批硬撑。

## helper 卡在审批：主代理自己批

helper 报 `blocked` / 等待授权时，**由主代理代批，不转给用户**（本 skill 的约定）。

1. `hc ls --table` 或 `hc wait <t>` 发现它停了；先 `hc read <t>` 读屏，看清它要执行什么。
2. 命中下面「可代批」范围的，直接批：`hc send <t> y`，或 `hc keys <t> enter`（按屏上提示的键位）。
3. 命中「必须先问用户」的，停下来问，不代批。
4. 批完再 `hc read <t>` 或 `hc wait <t>` 确认它回到 working。

**可代批**：工作区内读写、跑测试/lint、看日志与 git 状态、`git add` / `git commit`（不 push）、装项目内依赖。

**必须先问用户**：删工作区外的文件、`git push` / `--force`、改全局配置或装全局包、外发数据或调用付费/外部写接口、涉及密钥与凭据的操作。

三条红线：

- 不读屏就按 `y` 等于盲批，禁止。
- 同一个 helper 连续 3 次卡审批，停下来报告，并建议重起成自动模式，不要无限代批。
- 代批只针对 helper；主会话自己的审批策略不因此放宽。

## 什么时候用

- 要派 helper：DSH 的 `subagent` / `subagent_fork` / teammate，或 herdr 里新开一个 agent 终端。
- 要在多个 CLI（codex / mcode / agy / dsh-tui）之间选一个来跑某个任务。
- 用户问某模型适合做什么、或让你比较两个模型。

## 怎么读

1. 直接读 `models.md`（一次读完，别只读一半）。一行一个模型：`- <裸名> - <标注>`。
2. **不要凭训练记忆补充模型能力**：分隔符后面空着的，就是「未标注」。
3. 用户改过以后，以文件当前内容为准，不沿用对话里的旧结论。

## 怎么选

**优先在 `models.md` 里挑**：这份清单是用户标注过的候选集，也是默认选择范围；清单外的模型可以用，但不是首选。

按顺序过五道：

0. **先看清单**：把 `models.md` 里的模型当首选候选，别一上来就从记忆里找模型。
1. **任务归类**：把任务拆成一两条关键需求（如「难 bug 定位」「批量改文件」「长文写作」「多轮工具调用」）。
2. **看标注命中了什么**：写了擅长、适合这类需求的，优先。
3. **避开写着别做的**：标注说别拿它做 X 的，别派 X。
4. **同档再比开销**：都能做时选便宜快的；只有少数能扛难题时才上头牌。

清单里确实没有能胜任的模型时，可以用清单外的，但要交代清楚：

- 说明为什么清单里没有合适的，以及你选了谁；
- 在回复里标一句「不在你的标注清单里」；
- 顺手建议用户补一行（给出建议的裸名），下次就有依据。

两个约束：

- 该行**只有模型名、分隔符后空着**就算未标注：可以按经验粗选，但要说明「这行还没标注」，并建议用户补一句。
- 选完在回复里交代理由，格式：「用 <模型>，因为标注说它 <理由>」。

## 按模型调整任务边界（用户点名模型时也要做）

用户指定模型，只决定"用哪个模型"，不决定"任务怎么给"。派发前读该模型的标注，**自己判断**它的特点在本次任务里会怎么出问题，再据此写约束——不要套模板，也不要照抄标注原文。

判断时自己走一遍（结论留在脑子里，不用写进 prompt）：

1. 这条标注说的弱点，在本次任务里最可能在哪一步暴露？
2. 暴露出来会怎么毁掉交付——跑偏、越界、写废话、代码跑不起来、还是过度自我审查？
3. 针对这一点，写一条能验收的边界：允许的范围、必须交出的东西、明确不许碰的部分。

四条原则：

- **范围由任务定，约束由模型定**：不因为指定了强模型就省掉验收，也不因为模型弱就缩小任务。
- **模型越强越要写清「不许做」**：它有能力做更多，也更容易越界。
- **不同任务对同一模型可能要不同的约束**：标注是模型画像，不是万能 prompt。
- **派发时说明**：一句话交代加了什么约束、因为哪条标注。

标注里没写这个模型的特点时，按默认来：范围、交付物、验收标准，别省这三样。

## 怎么落地到具体 harness

`models.md` 里写的是**裸名**（`MiniMax-M4`、`deepseek-flash`、`Gemini 4 Neon`），落到具体 harness 时按下表补全。
补全只发生在调用那一刻；**不要改写 `models.md` 里的写法**，也不要拿补全后的字符串去改用户的行。

| harness | 怎么指定模型 | 裸名怎么补 |
| --- | --- | --- |
| Codex | `codex --model <id>`（或用 profile） | `gpt-*` 原样传 |
| MiniMax Code | `mcode -m <provider/model>` | 补供应商前缀：`MiniMax-M4` → `minimax/MiniMax-M4` |
| DSH / dsh-tui | `subagent` 的 `provider` + `model`（+ `reasoning_effort`），或 `spawn_teammate_model` | `deepseek-flash` → `provider: "deepseek-account"` + `model: "deepseek-flash"`；provider 不确定时先用 `list_subagent_models` 找唯一匹配 |
| Antigravity | `agy --model <name>` | 先用裸名试（`Gemini 4 Neon`）；被拒就用设置里的完整名（可能带档位，如 `Gemini 4 Neon (High)`） |
| herdr 终端 | `hc run "<上面的完整命令>"` | 先按上表补全，再把命令行整条交给 `hc run` |

三条规则：

- **拿不准 provider 时先查清单**：DSH 用 `list_subagent_models`，mcode 看 `~/.minimax/config.yaml` 的 `defaultModel` 写法，agy 看 `~/.gemini/antigravity-cli/settings.json` 的 `model` 字段。
- **补全失败就报错，别悄悄换模型**：如果按规则补出来的 route 不存在，告诉用户「你标的 `X` 在这个 harness 里找不到」，而不是改用别的模型。
- **同一个裸名可能对应多个 harness**（如 `MiniMax-M4` 也能在别的 CLI 里跑）：以任务所在 harness 的补全规则为准。

## 怎么改标注

- 用户要改时，直接编辑 `models.md`：改分隔符（`-`）后面那一段就行，不用管格式；写「擅长 / 别用 / 成本」或叙事都随你。
- 用户口述「把 X 的标注改成……」时，agent 可以代改，但**只写用户原话**，不要顺手扩写。
- 新增模型：加一行 `- <裸名> - `；不确定名字就先空着，别猜。
- 改完不需要重启，下次读取即生效。

## 不要做

- 不要编造模型能力、上下文窗口、价格；这些要么写在标注里，要么去查对应 harness 的模型清单。
- 不要把标注里「别用它做 X」当成硬禁止：它是用户的倾向，遇到确实合适的任务可以提出，但要先说明。
- 不要为了用某个模型而修改用户没让你动的标注。
- 不要把优先级弄反：先看清单，清单外是「有理由的例外」，不是默认路径。
- 不要因为用户点名了模型就跳过约束调整：模型决定能力上限，约束决定它别跑偏。
