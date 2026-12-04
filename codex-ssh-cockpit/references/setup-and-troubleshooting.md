# 配置与排障手册

## 目录

- SSH 与 CLI
- 模型网关
- 代理与后台环境
- 控制 socket 与旧后台
- Cockpit 账号同步
- 手机控制
- 验收与停止条件

## SSH 与 CLI

### 密钥登录保留密码入口

确认实际主机、端口、用户名、现有 `IdentityFile` 和可用密码入口。已有合适密钥就复用；新建密钥不得覆盖已有私钥。只将公钥添加到远端 `~/.ssh/authorized_keys`，先备份并避免重复；通常目录权限 `0700`、文件权限 `0600`。

优先新增具体 Host 别名，保留原密码别名。先用 `ssh -G <alias>` 检查最终生效参数，再以禁用密码交互的连接验证密钥确实成功。不要将“允许密码回退”当成“密钥已验证”。

TCP 超时先检查主机、端口、实例状态和现有 SSH master。一次超时不能证明封禁；工具沙箱无法访问 control socket 或 DNS，也不能证明服务器故障。需要时按工具权限机制重试网络操作。

### 远程 Codex 能被桌面找到

在桌面实际使用的远程登录 shell 中验证 `command -v codex`、`codex --version` 和 `codex app-server --help`。交互终端能找到 CLI，不代表桌面启动环境能找到。

如需安装，使用官方发行包，匹配架构、运行库和安装方式；优先用户目录，避免覆盖系统包或复用来源不明的二进制。检查 `~/.local/bin/codex` 的目标和登录 shell 的 PATH。

`CODEX_HOME` 若已设置，优先使用其实际值；默认才是远程 `~/.codex`。本机和远端是两个独立目录，不能混用。

## 模型网关

先确认本机 Cockpit 网关实际监听地址、端口、Provider 和模型目录。以下是成功案例的端口安排，应按现有环境调整：

| 用途 | 服务器回环端口 | Mac 目标 |
| --- | --- | --- |
| Cockpit 模型网关 | `16006` | `127.0.0.1:60006` |
| HTTP/Mixed 出网代理（仅示例；先动态发现） | `58922` | `127.0.0.1:58922` |

在已确认的 Host 块中按需添加，不重复生成 Host 或覆盖其他配置：

```sshconfig
Host remote-codex
    HostName server.example.com
    User your-user
    IdentityFile ~/.ssh/id_ed25519
    RemoteForward 127.0.0.1:16006 127.0.0.1:60006
    RemoteForward 127.0.0.1:58922 127.0.0.1:58922
    ControlMaster auto
    ControlPath ~/.ssh/codex-%C
    ControlPersist 10m
    ExitOnForwardFailure yes
    ServerAliveInterval 30
    ServerAliveCountMax 3
```

这些转发只在相应服务需要时添加。`ControlPath` 应按目标隔离，不能把不同服务器强制复用一个 socket。先检查远端端口空闲，转发建立后用 `ss -lnt` 确认仅绑定回环。

`ssh -O forward -R ... <alias>` 可以给当前 master 加临时转发，但它不会修改配置，master 退出后即消失。配置里的 `RemoteForward` 则会在后续连接重新建立。保活不保证断网自动恢复。

定向操作 master 的转发时，注意 `-O forward` / `-O cancel` 仍可能合并 Host 配置里的全部转发，不能以为只影响命令行新增的一条。先从 `ssh -G` 核对目标 `ControlPath`；需要仅取消旧转发时，用 `ssh -F /dev/null -S <verified-control-path> -O cancel -R <old-forward> <alias>` 隔离配置转发列表，再检查模型网关和新代理监听均仍存在。临时审查转发同理，清理后必须重新验证保留通道。

桌面有些子连接可能绕过 master。若新增转发导致 `remote port forwarding failed`、退出码 255，先核对端口归属和重复建连；必要时把网关/代理隧道移到专用 Host 或受管理的连接中。不要为猜测中的冲突调整已经正常的连接，更不要关闭全部转发失败检查来掩盖问题。

### Provider 与鉴权

保留现有配置；只调整本次需要的键。示例：

```toml
# 放在 TOML 顶层，不能追加到别的表下面。
model_provider = "codex_local_access"
# 仅当已提供且该版本支持此目录时设置：
# model_catalog_json = "cockpit-model-catalog.json"

[model_providers.codex_local_access]
name = "Cockpit via SSH"
base_url = "http://127.0.0.1:16006/v1"
wire_api = "responses"
env_key = "COCKPIT_API_KEY"
requires_openai_auth = false
supports_websockets = false
```

模型名和思考档位沿用用户选择。`supports_websockets=false` 是本例网关的选择，不是所有 Provider 的通用要求。不要复制本机全部 `http_headers`，尤其不要复制 actor/OAuth 凭据。

将用户授权的网关 key 通过加密连接的 stdin 或其他受保护通道写入远程权限 `0600` 的环境文件；目录通常 `0700`，Provider 通过 `env_key` 读取。不要让 key 出现在命令参数、日志或项目文件中。可用时优先使用专用网关 key；没有创建专用 key 就不能宣称已隔离账号权限。

在实际 app-server 登录 shell 的启动路径加载该文件。普通 `bash -lc` 会优先读 `.bash_profile`、`.bash_login` 或 `.profile` 中第一个存在的文件；还要检查桌面实际用的 shell，不能只盲目追加 `.bashrc`。

## 代理与后台环境

### 分清代理与模型网关

`60006` 是模型 API 网关，不是通用出网代理。模型调用成功，不代表远端可以访问 ChatGPT 登录、工作区路由或手机控制服务。

`RemoteForward` 也不会自动捕获所有网络请求。应用必须明确使用代理，或具备其他已配置的路由机制。SSH 隧道可以转发 HTTP 或 SOCKS TCP 流量，但环境变量中的协议必须与本机代理一致；SOCKS 端口不能冒充 HTTP 代理。Mixed/HTTP 端口可用 `http://`。

### 动态发现并同步本机代理

本节后面的 `58922` 只是一次已验证配置的示例，不是默认端口。每次执行此技能时先发现当前入口，再生成 SSH 转发、远端环境与验证命令；“自动调整”指本次授权工作中自动发现并同步，不表示额外安装常驻监控。

- **确定真实入口。** 对比本机 Codex 主进程、`app-server`、`exec-server` 的代理环境与实际 TCP 连接。Cockpit 的全局代理地址、代理管理页、`codex-proxy-desktop-ports.json` 中 API 服务对应端口可用于交叉核对；配置字段或文件可能随版本变化，不依赖单一字段推断。确认监听进程确属 Cockpit，并按实际协议做一次不带账号令牌的连通测试。不得把模型 API 网关端口当网络代理。
- **处理覆盖来源。** 即使进程启动环境已指向新端口，实际连接仍可能使用旧地址。检查实际 `CODEX_HOME` 下的 `.env`、`network.env` 及登录 shell 的加载顺序，只输出代理相关字段。用户希望统一由 Cockpit 管理时，备份后移除已确认冲突的本机固定代理覆盖；不要删除含有其他配置或凭据的整个文件，也不要改其他应用的启动服务。
- **选择远端入口。** 用户明确要求两端端口一致时，先检查远端同号端口的监听归属，再配置 `RemoteForward 127.0.0.1:<REMOTE_PORT> 127.0.0.1:<LOCAL_PORT>`，两者均取当前已验证本机端口。未要求同号时可保留已有远端端口，仅更新本机目标以减少中断。端口被占用时先辨认是否为有效隧道，不盲目覆盖或结束进程。
- **先建新路，再持久化。** 复用现有 SSH master 新增转发，验证仅监听回环且新代理可响应后，备份并更新对应 Host 的持久配置与远端实际启动入口。上、下大小写代理变量应一致，保留并合并 `NO_PROXY` 的已有规则。`network.env` 必须确由启动脚本加载；新登录 shell 与最终 app-server 都要验证。
- **过渡与切换。** 配置文件变化不会更新现有 master 的转发或运行中的后台环境。核对活动对话和子任务，空闲后通过已有受支持方式重新启动；需要中断运行任务时先获得授权。过渡旧隧道只有在其本机目标仍实际监听、并通过端到端检查时才算可用，不能因远端监听或 established 状态就认定它健康。确认旧端口不再被使用后取消过渡转发，保留模型网关和无关连接。若必须暂留旧端口，明确其实际去向与尚未完成的切换，不能宣称已经全部统一。
- **验收实际行为。** 至少确认 SSH 持久转发、远端监听、远端新登录环境、所有实际出网进程（包括主 app-server、app-server proxy、exec-server 等）的环境及其真实连接都与发现的入口一致；在用户要求脱离旧代理时检查没有继续连向旧出口。代理可达或地区查询不能代替登录、手机控制等业务鉴权；仅在请求涉及这些功能时验证对应业务。

### 先验证隧道，再验证后台

对同一个官方端点比较直连与代理。探测不发送任何用户令牌：

```bash
curl --noproxy '*' --max-time 12 -I https://chatgpt.com/
curl --proxy http://127.0.0.1:58922 --max-time 15 -I https://chatgpt.com/
```

若直连超时、代理收到 HTTP 响应，只能确认代理路径上有服务作出了响应。响应可能来自本机代理、策略中间层或目标服务，需结合响应来源和真实客户端请求判断完整链路。403、451、`no_biscuit_no_service` 不能证明账号无效、IP 被封或鉴权成功；后续仍需真实客户端验证。

一种已验证的配置是在远端 `~/.codex/network.env` 保存：

```sh
export HTTP_PROXY=http://127.0.0.1:58922
export HTTPS_PROXY=http://127.0.0.1:58922
export ALL_PROXY=http://127.0.0.1:58922
export http_proxy="$HTTP_PROXY"
export https_proxy="$HTTPS_PROXY"
export all_proxy="$ALL_PROXY"
export NO_PROXY=localhost,127.0.0.1,::1
export no_proxy="$NO_PROXY"
```

`network.env` 不是 Codex 会自动读取的特殊文件；必须在实际启动路径显式加载：

```sh
if [ -r "$HOME/.codex/network.env" ]; then
    . "$HOME/.codex/network.env"
fi
```

按实际 `CODEX_HOME` 调整路径；文件权限 `0600`。若只需 Codex 走代理，可在已有 Codex 启动入口或服务环境加载，避免无意改变所有 shell 工具的网络行为。若使用登录 profile 加载，说明它也会影响该登录 shell 的子进程。已有 `NO_PROXY` 内容应合并保留，补充回环地址。

已运行的 app-server 不会随 profile 修改而更新。重启前确认任务空闲；重启后检查最终进程 `/proc/<PID>/environ` 中允许的代理字段，仅输出代理是否匹配和脱敏值，不输出整个环境。

用户只要求“登录走代理”时，仅给登录进程配置环境；用户还要求修复手机控制时，app-server 本身也需要可用的出网路径。

## 控制 socket 与旧后台

桌面 `socket hang up` 时，先读桌面日志中具体 `hostId` 的 proxy 错误，再读远端：

```text
<CODEX_HOME>/app-server-control/app-server.log
<CODEX_HOME>/app-server-control/app-server-control.sock
```

桌面 bootstrap 使用后台启动时，外层 `code=0` 只说明启动命令已提交，不能证明服务就绪。若 proxy 报标准 socket 不存在，而服务日志报 `control socket is already in use`，检查旧进程和真实 socket。

只读核实：进程 UID、命令行、`/proc/<PID>/exe`、启动时间、cgroup、socket 所有者、客户端连接与子任务。曾遇到旧进程仍运行已删除的旧版本二进制，占住 `/tmp/codex-daemon-<uid>/...`；这个路径可能是合法的短 socket 路径，不能直接当垃圾删除。

`codex app-server proxy` 可能作为独立 PID 存在，由 SSH 会话启动；它是连接现有后台的传输代理，不是第二个主 app-server。先核对完整角色再决定重启对象，同时检查各实际出网进程的环境和连接。

Unix 控制 socket 的实际协议按当前版本官方文档确认：有些版本承载 WebSocket HTTP Upgrade，`app-server proxy` 只转接原始字节，不能把它当成 JSONL 客户端直接写入初始化消息。使用已安装的成熟 WebSocket 客户端；初始化或只读活动状态查询失败时，不凭 CPU 低或日志暂未更新就断言没有运行 turn。

`ss -xap` 中同一 PID 的内部 socketpair 不等于有外部客户端；也不能仅凭一次 HTTP GET 失败认定进程已死。已加载对话列表、最近对话状态和子进程应一起检查。

确认为过期且无活动工作后，针对精确 PID 发 `TERM`，等待退出，再由已有桌面连接或受支持的管理方式拉起。若未退出或 supervisor 拉回旧版本，先查原因，不直接升级成批量强杀。

`codex app-server daemon ...` 不一定能管理桌面直接启动的后台。出现 `app server is running but is not managed by codex app-server daemon` 时，使用桌面支持的操作或当前版本受支持的 app-server RPC；不要启动第二份后台抢同一 socket。

## Cockpit 账号同步

`codex_bundle_failed: no current Codex account` 优先检查本机 Cockpit 当前账号选择。只读检查 `~/.cockpit_tools/codex_accounts.json` 的账号数量和 `current_account_id` 是否为空、是否对应已有条目；不输出账号详情或令牌。

本机 `~/.codex/auth.json` 有登录态，不代表 Cockpit 已选中当前账号。若列表有账号但当前项为空，在 Cockpit 账号页选择需要同步的账号，再重试。该错误可能在本地打包阶段发生，不能直接归因于 SSH 目录或服务器网络。

同步前核对 SSH 目标和实际 `codex_home`，保留远端配置备份。同步后重新检查 Provider、模型目录和账号类型。曾观察到同步清除了自定义 Provider，但不能假定所有版本都如此。用户仍要求模型经原网关时，保留新账号与其他设置，仅恢复需要的 Provider 项。

不要在未核对目标账号和用户授权时执行同步。手机通常还要求相同 ChatGPT 账号和工作区；网关使用的账号池不自动等于手机登录账号。

## 手机控制

先问清是手机连 Mac 失败，还是 Mac 可用但 SSH 对话不可见。对后者分别检查：

1. 桌面对应 SSH host 为 connected，CLI/app-server 版本可用。
2. 远端 `codex login status` 为 ChatGPT 登录；不要只检查本机登录或网关 key。
3. 实际 app-server 能访问登录、工作区路由和控制服务，代理环境在最终进程中生效。
4. 当前 SSH 环境的 remote-control 真正处于 connected。
5. 按当前应用流程完成设备授权或配对；让手机刷新并实际打开对话。

本例 CLI 的错误明确为 `remote control requires ChatGPT authentication; API key auth is not supported`。出现该错误时，走官方 ChatGPT 登录，不能拿 API key 或 `requires_openai_auth=false` 绕过。

以当前 CLI 的 `--help` 和官方文档选择浏览器或设备码登录。设备码请求 403 时可换官方浏览器流程，不能反复复用过期 code。远程浏览器登录若回调 `127.0.0.1:1455`，本机需有回调正向转发：

```bash
ssh -N -L 127.0.0.1:1455:127.0.0.1:1455 remote-codex
```

先检查端口冲突；这和出网代理的反向转发是两条不同转发。用户自行完成网页登录、MFA 或工作区确认，不复制其他账号 token。登录遗留进程只在确认为本次未完成流程后精确处理。

有用户授权时，通过应用设置、受支持的 daemon 命令或当前版本 RPC 启用目标环境。RPC 参考字段：

```text
remoteControl/enable
remoteControl/status/read
remoteControl/pairing/start
remoteControl/client/list
```

若使用 RPC，先检查该版本的协议/schema，完成 initialize；优先成熟客户端或官方工具，不手写未经验证的 WebSocket 帧处理。`enable` 返回成功可能仍是 connecting，应等待或读 status。配对能力、参数和界面随版本而变，不把命令名称当成可直接执行的固定配方。

日志必须按 `hostId` 区分。本例 `durable` 的独立 WebSocket 错误没有阻止 SSH host 连接；不能把所有 WebSocket 错误都归到 SSH 或手机控制，也不能仅凭 renderer 名称断定手机已成功使用。

## 验收与停止条件

| 请求范围 | 最少验证 |
| --- | --- |
| 密钥登录 | 密钥专用连接成功；原密码入口配置保留 |
| 桌面 SSH | 登录 shell 找到 CLI，标准 socket 可用，目标 host 初始化为 connected |
| 模型网关 | `/v1/models` 认证成功；一次临时无工具 CLI 请求成功并完成 turn |
| 代理 | 回环转发存在；上游可达；最终后台继承代理；真实控制请求成功 |
| 手机控制 | 远端 status=connected；账号/工作区正确；用户在手机看到并打开对话 |

网关 CLI 验证可用当前版本支持的 `exec --ephemeral --skip-git-repo-check --sandbox read-only`，提示只回复固定短文本且不调用工具。不得为测试遍历用户文件；只报告退出码、预期回复是否匹配和 turn 是否完成。

修复后如果用户手机还不能使用，继续核对账号、配对和具体日志，不重复请求无关模型。需要用户 MFA、选择账号、批准设备或处理管理员策略时，完成不依赖该动作的检查后，说明剩余步骤并等待，不能替用户声称完成。

原件保留在用户可恢复位置；报告改动与备份位置。Mac 关机/睡眠、本机代理停止或 SSH 断开会使本例依赖的网关和代理中断。只承诺配置会在后续正常连接时重新生效。

官方资料（使用时检查当前内容）：

- [Remote connections](https://learn.chatgpt.com/docs/remote-connections)
- [CLI reference](https://learn.chatgpt.com/docs/cli/reference)
- [App-server protocol](https://learn.chatgpt.com/docs/app-server)
- [Configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
