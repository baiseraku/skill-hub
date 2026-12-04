# 模型标注

用户手写。一个模型一行；`适合` / `避开` / `备注` 留空 = 还没标注，选模型时按未标注处理。
`成本` / `能力` 填 1–5（1 最便宜/最弱，5 最贵/最强），留空表示未定。

改法：直接编辑本文件，改对应格即可；不需要重启，下次读取生效。
新增模型：在对应分组下加一行；不确定 id 就先空着，别猜。

## Codex（`codex --model <id>`）

| 模型 | 成本 | 能力 | 适合 | 避开 | 备注 |
| --- | --- | --- | --- | --- | --- |
| gpt-6.2-sol | | | | | |
| gpt-6.2-astra | | | | | |
| gpt-6.1-sol | | | | | |
| gpt-6.1-terra | | | | | |
| gpt-6-astra | | | | | |
| gpt-6-sol | | | | | |
| gpt-6-luna | | | | | |
| gpt-5.6-sol | | | | | |
| gpt-5.6-terra | | | | | |
| gpt-5.6-luna | | | | | |
| gpt-reserve | | | | | |
| codex-auto-review | | | | | |

## MiniMax Code（`mcode -m <provider/model>`）

| 模型 | 成本 | 能力 | 适合 | 避开 | 备注 |
| --- | --- | --- | --- | --- | --- |
| minimax/MiniMax-M4 | | | | | |
| minimax/MiniMax-M3 | | | | | |
| minimax/MiniMax-M3.1-Flash | | | | | |

## Antigravity（`agy --model <名字>`）

| 模型 | 成本 | 能力 | 适合 | 避开 | 备注 |
| --- | --- | --- | --- | --- | --- |
| Gemini 4 Neon | | | | | 以 `agy` 设置里显示的名字为准（含档位） |

## DSH / dsh-tui（`subagent` 的 provider/model）

| 模型 | 成本 | 能力 | 适合 | 避开 | 备注 |
| --- | --- | --- | --- | --- | --- |
| deepseek-account/deepseek-flash | | | | | 本机当前唯一可用的 DSH route |

## 说明

- 同一模型在不同 harness 里 id 写法不同，所以按 harness 分组；别把一组的 id 抄到另一组。
- 清单来自本机实际可发现的内容（Codex 的 `models_cache.json`、MiniMax Code 的 `config.yaml`、`agy` 设置、`list_subagent_models`）；模型上线/下线时这张表可能滞后，选之前以对应 harness 的当前清单为准。
