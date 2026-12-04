---
name: model-tagger
description: 创建或选择 helper（DSH 子代理 / teammate、herdr 里新开的 agent 终端、任意 CLI 的子任务）之前，查每个模型的特点并按任务挑合适的模型。触发：给 helper 选模型、问「哪个模型适合 X」「用哪个模型做 Y」、派发子任务或开新终端跑 agent、比较模型的成本/能力/适用场景、需要看用户对某个模型的标注。
---

# 模型标注（model-tagger）

用户在 `models.md` 里给每个模型手写标注：适合什么、避开什么、成本与能力。
**这张表是判断依据，不是模型目录的替代品**——表里没有的模型不等于不能用，只是还没标注。

数据文件：本 skill 目录下的 `models.md`（与 SKILL.md 同级）。

## 什么时候用

- 要派 helper：DSH 的 `subagent` / `subagent_fork` / teammate，或 herdr 里新开一个 agent 终端。
- 要在多个 CLI（codex / mcode / agy / dsh-tui）之间选一个来跑某个任务。
- 用户问某模型适合做什么、或让你比较两个模型。

## 怎么读

1. 直接读 `models.md`（一次读完，别只读一半）。
2. **不要凭训练记忆补充模型能力**：表里没写的，就是「未标注」。
3. 用户改过表以后，以文件当前内容为准，不沿用对话里的旧结论。

## 怎么选

按顺序过四道：

1. **任务归类**：先把任务拆成一两条关键需求（如「难 bug 定位」「批量改文件」「长文写作」「多轮工具调用」）。
2. **命中「适合」**：找标注里明确覆盖这类需求的模型。
3. **排除「避开」**：标注说别做 X 的，别派 X。
4. **同档再比成本**：都能做时选成本低的；只有一类能扛难题时才上高成本模型。

两个约束：

- 目标表格行**空着**就当作未标注：可以按成本/能力档位粗选，但要在回复里说明「这行还没标注」，并建议用户补一句话。
- 选完在回复里交代一句理由，格式：「用 <模型>，因为标注说它 <理由>」。

## 怎么落地到具体 harness

| harness | 怎么指定模型 | 说明 |
| --- | --- | --- |
| DSH / dsh-tui | `subagent` 的 `provider` + `model`（+ `reasoning_effort`），或 `spawn_teammate_model` | 先用 `list_subagent_models` 确认当前可用 route；表里的 id 必须能在清单里找到 |
| Codex | `codex --model <id>`（或用 profile） | id 形如 `gpt-6.1-sol` |
| MiniMax Code | `mcode -m <provider/model>` | 如 `minimax/MiniMax-M4` |
| Antigravity | `agy --model <name>` | 以 `agy --help` 或设置里显示的名字为准 |
| herdr 终端 | `hc run "<上面的命令行>"` | 起 helper 终端时把 `--model` 一起带上 |

**注意**：同一个模型在不同 harness 里的 id 写法可能不同（`codex/gpt-6.1-sol` vs `gpt-6.1-sol`）。
`models.md` 里按 harness 分组，就是为了避免照抄错 id。选模型前先确认目标 harness 的当前可用清单。

## 怎么改标注

- 用户要改时，可以直接编辑 `models.md`：一个模型一行，改「适合 / 避开 / 备注」三列即可，成本/能力填 1–5。
- 用户口述「把 X 的标注改成……」时，agent 可以代改，但**只写用户原话**，不要顺手扩写。
- 新增模型：在对应 harness 分组下加一行；不确定 id 就先留空，别猜。
- 改完不需要重启，下次读取即生效。

## 不要做

- 不要编造模型能力、上下文窗口、价格；这些要么在表里，要么去查对应 harness 的模型清单。
- 不要把「避开」列当成硬禁止：它是用户的倾向，遇到确实合适的任务可以提出，但要先说明。
- 不要为了用某个模型而修改用户没让你动的标注。
