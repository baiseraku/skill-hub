---
name: model-tagger
description: 在 herdr 里要派子任务时默认起 herdr helper（`hc run` 的子终端）而不是 CLI 自带子代理；起/选 helper 前先确认自动审批，再查每个模型的特点挑模型、加边界，卡审批时由主 agent 代批。触发：要派子任务、起 helper 跑东西、给 helper 选模型、问「哪个模型适合 X」、helper 停下来等授权、比较模型的成本/能力。
---

# 模型标注（model-tagger）

用户在 `models.md` 里给每个模型手写标注：适合什么、避开什么、成本与能力。
**这张表是判断依据，不是模型目录的替代品**——表里没有的模型不等于不能用，只是还没标注。

数据文件：本 skill 目录下的 `models.md`（与 SKILL.md 同级）。

## 派发前：先确认自动模式已打开

起 helper 之前先确认它不会在第一次工具调用就停下来等审批——**helper 的审批提示不会自动转到用户那里**，停住就是白等。参数直接写进 `hc run` 的命令行：

| helper 跑的 CLI | 起法 | 备注 |
| --- | --- | --- |
| Codex | `hc run --name x codex -a never -s workspace-write "…"` | `-a never` 不再询问，`-s` 兜沙箱；要连沙箱一起跳过用 `--dangerously-bypass-approvals-and-sandbox`（默认别用）；`--approve-for-me` 是折中：审批走自动评审 |
| Antigravity | `hc run --name x agy --dangerously-skip-permissions "…"` | 或 `--mode auto`；前者自动批准所有工具权限请求 |
| MiniMax Code | 先改全局 `~/.minimax/config.yaml` 的 `permissionMode: bypassPermissions`，再 `hc run --name x mcode "…"` | 没有 CLI 开关；可选 `acceptEdits` / `bypassPermissions` / `plan` |
| DSH / dsh-tui | `hc run --name x dsh-tui --permission-mode danger-full-access "…"` | 或起后在该终端里 `Shift+Tab` 切「完全访问」；注意 DSH 的 `approval: never` 是**拒绝**，不是自动批准 |

已经跑起来、又没带自动模式的 helper：`hc kill <x>` 后按上面的命令重起，不要靠逐条代批硬撑。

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

- 要在 herdr 里起 helper 跑任务：`hc run` 起的子终端，默认挂在当前终端下（parent）。
- 要给这个 helper 挑模型、或用户点名了模型，需要按模型特点调整任务边界。
- helper 停下来等授权，需要主 agent 读屏代批。

**不适用范围**：各 CLI 自带的子代理——DSH 的 `subagent` / `subagent_fork` / teammate、Codex 或 Claude 的 Task 子代理。它们由各自 harness 的配置与参数决定，不走本 skill 的流程。

## 默认用 herdr helper

在 herdr 里干活、需要派子任务时，**默认起 herdr helper**（`hc run`），不要用各 CLI 自带的子代理（DSH 的 `subagent`、Codex/Claude 的 Task 等）。

理由很实际：helper 是独立终端，`hc ls` 看得见、`hc read` 读得到屏、卡审批能代批、可以并行铺开；CLI 内置子代理是进程内黑盒，卡住时没有屏幕可读，`hc` 也管不了它。

只有两种情况用 CLI 自带子代理：

- 用户明确要求；
- helper 做不到而内置子代理能做的事（例如必须留在当前进程上下文里的短任务、或该能力只以子代理形式暴露）。

拿不准时按默认走：起 helper。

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

## 怎么起 helper（herdr）

helper 是 herdr 的子终端：用 `hc run` 起，默认以启动它的终端为 parent，`hc ls` 里能看见嵌套关系。

```bash
hc run --name reviewer codex --model gpt-6.2-sol "审一下这个 diff"
hc read reviewer      # 看它跑到哪
hc wait reviewer      # 等它停
```

- `--name` 必给，后面 `hc read` / `send` / `wait` 都用这个名字。
- 默认 `--parent` 是当前终端；要平级或让它活过父终端，加 `--no-parent` / `--outlive-parent`。
- 模型参数按 CLI 补全，不写回 `models.md`：

| CLI | 起 helper 的命令 | 裸名怎么补 |
| --- | --- | --- |
| Codex | `hc run --name x codex --model <id> "…"` | `gpt-*` 原样传 |
| MiniMax Code | `hc run --name x mcode -m <provider/model> "…"` | 补前缀：`MiniMax-M4` → `minimax/MiniMax-M4` |
| Antigravity | `hc run --name x agy --model <name> "…"` | 先试裸名；被拒用设置里的完整名（可能带档位） |
| DSH / dsh-tui | `hc run --name x dsh-tui "…"` | 模型由 profile 决定，不能按次传 |

三条规则：

- **拿不准 provider 时先查清单**：mcode 看 `~/.minimax/config.yaml` 的 `defaultModel` 写法，agy 看 `~/.gemini/antigravity-cli/settings.json` 的 `model` 字段。
- **补全失败就报错，别悄悄换模型**：按规则补出来的 route 不存在时，告诉用户「你标的 `X` 在这个 CLI 里找不到」。
- **同一个裸名可能对应多个 CLI**：以 helper 实际跑的那个 CLI 为准。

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
- 不要在 herdr 里默认用 CLI 自带子代理：先想起 `hc run` 起 helper。
