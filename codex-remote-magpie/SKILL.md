---
name: codex-remote-magpie
description: "维护「Codex 远程工作区 + 模型/MCP 走回本机 magpie、出网按域名分流」这套链路：SSH 反向转发与 ControlMaster 承载、服务器 mihomo 本地规则代理（只让 OpenAI 走隧道，其余服务器直连）、模型清单/MCP hub/skills 同步，以及给新服务器从零配置、排查模型不通/出网失败/MCP 401/端口警告/转发残留等问题。用户提到远程 codex 用不了、模型请求要回本机、下载别再走代理、同步 magpie 配置到服务器、给新机器配同一套、MCP 工具缺失时使用。"
---

# Codex 远程工作区 + 本机 magpie 链路

先定位到「转发 / 本机服务 / 服务器配置」三段里的哪一段，再动手。面向用户用中文，命令和报错保留原文。

## 拓扑（默认 A）

```
服务器 codex  ──127.0.0.1:3425/v1────────────▶ [反向转发] ──▶ Mac magpie 3425 ──▶ 上游
服务器 MCP    ──127.0.0.1:3425/mcp/magpie/hub▶ [同上]      ──▶ Mac magpie 的 MCP 路由
服务器进程 ──HTTP_PROXY=127.0.0.1:7890──▶ mihomo(本地规则) ─┬─ OpenAI 域名 ─▶ 58922 转发 ─▶ Mac Clash ─▶ 上游
                                                        └─ 其余 ──────▶ 服务器直连
```

**只开两条远端端口**：`3425`（模型 `/v1` 与 MCP `/mcp` 共用，magpie 同一个监听）和 `58922`（出网代理）。

**当前架构（2026-11-03 起）**：两条 `RemoteForward` 由 **launchd 常驻 ssh 进程**持有（`Host shpc-tunnel`），
桌面端用的 `Host shpc-key` 保持干净（无 RemoteForward），所以 proxy 连接不再抢端口、没有 255。
管理方式：`scripts/resident.sh install|start|stop|status`，或图形界面 `/Applications/Ferret.app`（源码 `~/Documents/DSH/ferret/app`）。

备选拓扑 B（服务器自己跑 magpie、只有出口回 Mac）：账号要另登、配置双端同步、多一份凭据，且 3425 被服务器 magpie 占用，和 MCP 转发冲突。没有明确要求就用 A。

## 承载方式（关键）

- 常驻隧道进程（launchd `local.ferret.tunnel`）用 `ssh -N -o ExitOnForwardFailure=yes` 持有两条转发；launchd `KeepAlive` 在断开后自动重连，脚本里每 10 秒重试（端口被服务器残留会话占着时）。
- **绝不设 `ExitOnForwardFailure`**：桌面端一次会话会开多条 ssh，重复请求同一组远端端口只会打
  `Warning: remote port forwarding failed for listen port …`，连接继续；设成 yes 会 255 直接连不上（桌面端日志 `proxy_command_failed code=255`）。
- Mac 睡眠/断网 → master 退出、转发消失 → 服务器模型/MCP/出网全断。恢复靠下一次连到该 Host（打开远程工作区/终端，或 `tunnel.sh start`），不会自己回来。
- 转发上的流量**不算**“活动”，纯靠流量保不住 master；只有 mux 会话才算。
- 桌面端的 `app-server proxy` 连接自带 `-o ControlMaster=no -o ExitOnForwardFailure=yes`，它会重复请求 Host 上的两条转发 → 每次重连的**第一次**会因端口被 master 占用而 255，桌面端随即自动重试（不带 MCP）并连上。这是"看起来闪一下 reconnecting"的来源，属可容忍现象。
- **不要用 `Match exec` 想只给"普通连接"加转发**：OpenSSH 的 `Match` 块不接受 `RemoteForward`，写了会被静默忽略（实测转发直接不建）。要么接受上面那次重试，要么改回"独立 Host + 常驻 ssh/launchd"的方案。


## 组件与文件（本机）

| 组件 | 位置 | 说明 |
| --- | --- | --- |
| SSH Host（现有 `shpc-key`） | `~/.ssh/config` | 两条 `RemoteForward`：`3425→3425`、`58922→7897`；`ControlMaster auto` + `ControlPersist yes`；无 `ExitOnForwardFailure` |
| 运维脚本 | `~/Documents/DSH/codex-remote/scripts/tunnel.sh` | `status` / `start` / `stop` / `restart` |
| 同步脚本 | 同目录 `scripts/sync-to-server.sh` | 一条命令同步模型目录 / MCP / skills 到服务器并验收 |
| 验证脚本 | 同目录 `scripts/verify.sh` | 端到端：模型 + MCP + 出网 |
| 项目文档 | `~/Documents/DSH/codex-remote/README.md` | 架构与回滚 |
| 本机常驻 | magpie（3425）+ Clash Verge（7897） | 两者必须开着；服务器端不装 magpie |
| 隧道管理脚本 | `~/Documents/DSH/ferret/scripts/resident.sh` | 安装/启停/状态（launchd `local.ferret.tunnel`） |
| 隧道图形界面 | `/Applications/Ferret.app` | 源码 `~/Documents/DSH/ferret/app`；状态、启停、配置、日志、修复连接 |
| 服务器常驻 | mihomo（7890，systemd --user） | 按域名分流；服务端唯一常驻进程 |

## 服务器侧配置（每台一份）

| 文件 | 内容 |
| --- | --- |
| `~/.codex/config.toml` 顶部 | `model_provider = "magpie"`、`model = "codex/gpt-6.1-sol"`、`model_catalog_json = "/home/<user>/.codex/magpie-models.json"` |
| 同文件 `[model_providers.magpie]` | `base_url = "http://127.0.0.1:3425/v1"`、`wire_api = "responses"`、`experimental_bearer_token = "magpie"`、`http_headers = { "x-openai-actor-authorization" = "magpie" }`、`requires_openai_auth = false` |
| 同文件 `[mcp_servers.magpie]` | 仅一条：`url = "http://127.0.0.1:3425/mcp/magpie/hub"`（不要逐条同步 Mac 的 MCP，hub 会自动跟随） |
| `~/.codex/magpie-models.json` | 从 Mac 的 `~/.codex/magpie-models.json` 拷贝 |
| `~/.codex/skills/` | 从 Mac 的 `~/.config/magpie/library/skills` 拷贝（保留服务器已有 `.system`） |
| `~/.codex/network.env` | `export HTTP_PROXY=http://127.0.0.1:7890` 等（指向服务器本地 mihomo），并在 `~/.profile` 里 source |
| `~/.local/bin/mihomo` | 本地规则代理（v1.19.33，单文件）；`~/.config/mihomo/config.yaml` 决定哪个域名走隧道 |
| `~/.config/systemd/user/mihomo.service` | `systemctl --user enable --now mihomo`；开机随 linger 自启 |

服务器一次性命令必须用 `ssh <alias> 'bash -lc "…"'`，否则拿不到 `~/.profile` 里的 PATH/代理变量。

## 出网分流（只让 OpenAI 走隧道）

服务器上跑一个本地 **mihomo**（`127.0.0.1:7890`），所有进程的 `HTTP_PROXY` 指向它；它按**域名**决定去向：

```
服务器进程 → 127.0.0.1:7890 → mihomo ┬ OpenAI/chatgpt 等域名 → 58922 转发 → Mac Clash → 上游
                                      └ 其余（github/pypi/下载…）→ 服务器直连出口
```

按域名而不是按进程分流的好处：**隧道断了只影响 OpenAI 流量，下载和普通上网不受影响**。

### 安装（一次性）

服务器直连 GitHub release 会 `SSL routines::unexpected eof`，所以在 Mac 上下载完再传：

```bash
# Mac（经 Clash）
curl -fsSL -x http://127.0.0.1:7897 -o /tmp/mihomo.gz \
  https://github.com/MetaCubeX/mihomo/releases/download/v1.19.33/mihomo-linux-amd64-v1.19.33.gz
shasum -a 256 /tmp/mihomo.gz     # 期望 132f6f3edf9a65e62f04853aed3358472e0b2b7666daa8419edfa2ddf5bb6323

# 传到服务器并安装
scp /tmp/mihomo.gz <alias>:/tmp/
ssh <alias> 'gzip -dc /tmp/mihomo.gz > ~/.local/bin/mihomo && chmod +x ~/.local/bin/mihomo \
  && rm -f /tmp/mihomo.gz && ~/.local/bin/mihomo -v'
```

### 配置 `~/.config/mihomo/config.yaml`

```yaml
mixed-port: 7890
allow-lan: false
mode: rule
log-level: warning
ipv6: false

proxies:
  - name: MAC
    type: http
    server: 127.0.0.1
    port: 58922

proxy-groups:
  - name: PROXY
    type: select
    proxies: [MAC]

rules:
  - DOMAIN-SUFFIX,openai.com,PROXY
  - DOMAIN-SUFFIX,chatgpt.com,PROXY
  - DOMAIN-SUFFIX,chatgpt.site,PROXY
  - DOMAIN-SUFFIX,oaistatic.com,PROXY
  - DOMAIN-SUFFIX,oaiusercontent.com,PROXY
  - DOMAIN-SUFFIX,sora.com,PROXY
  - MATCH,DIRECT
```

加/改“走代理”的域名 = 在 `rules` 里加一条，然后 `systemctl --user restart mihomo`。

### systemd 用户服务

`~/.config/systemd/user/mihomo.service`：

```ini
[Unit]
Description=mihomo local rule proxy (openai via SSH tunnel, everything else direct)
After=network-online.target

[Service]
ExecStart=%h/.local/bin/mihomo -d %h/.config/mihomo
Restart=always
RestartSec=3
LimitNOFILE=65535

[Install]
WantedBy=default.target
```

```bash
ssh <alias> 'systemctl --user daemon-reload && systemctl --user enable --now mihomo \
  && systemctl --user is-active mihomo && ss -lnt | grep :7890'
# 需要用户级服务开机自启时：loginctl enable-linger "$USER"（本机已开）
```

### 验收

| 命令（服务器上，`bash -lc`） | 期望 |
| --- | --- |
| `curl -s -o /dev/null -w '%{http_code}' https://api.openai.com/v1/models` | `401`（经隧道到达 OpenAI） |
| `curl -s https://chatgpt.com/cdn-cgi/trace \| grep ^ip=` | Mac 的代理出口 IP（如东京节点） |
| `curl -s https://www.cloudflare.com/cdn-cgi/trace \| grep ^ip=` | 服务器自己的出口 IP（如 `221.213.116.80`） |
| `curl -s -o /dev/null -w '%{http_code}' https://github.com` | `200`（直连） |
| `curl -s -o /dev/null -w '%{http_code}' --noproxy '*' http://127.0.0.1:3425/v1/models` | `200`（本地网关不经代理） |

### 回滚

```bash
ssh <alias> 'cp -p ~/.codex/network.env.bak-before-mihomo ~/.codex/network.env   # 指回 58922
             systemctl --user disable --now mihomo'
```

**不要**用 `[shell_environment_policy] exclude` 去剥代理变量：那是按进程分，会让 agent 里的 OpenAI 请求也直连。分流交给 mihomo 按域名做。

## 接入一台新服务器（从零）

**0. 前置**：能用 SSH 密钥登进新机器；本机 magpie 与 Clash 在跑；新机器上能装/已有 `codex` CLI（版本与桌面端兼容）。

**1. 本机加 Host（模板）**

```sshconfig
Host <alias>
  HostName <host>
  Port <port>
  User <user>
  IdentityFile ~/.ssh/id_ed25519
  IdentitiesOnly yes
  PubkeyAuthentication yes
  PreferredAuthentications publickey,password
  RemoteForward 127.0.0.1:3425 127.0.0.1:3425
  RemoteForward 127.0.0.1:58922 127.0.0.1:7897
  ControlMaster auto
  ControlPath ~/.ssh/cockpit-<alias>.sock
  ControlPersist yes
  ServerAliveInterval 30
  ServerAliveCountMax 3
```

`ControlPath` 必须每台不同；**不要**写 `ExitOnForwardFailure`。

**2. 建 master 并确认远端端口**

```bash
ssh <alias> 'echo ok'                 # 第一条连接成为 master
ssh -O check <alias>
ssh -o ClearAllForwardings=yes -o ControlMaster=no -o ControlPath=none <alias> \
  'ss -lnt | grep -E ":(3425|58922)\b"'
```

两个端口都应在 `127.0.0.1` 上监听，且**不能**和该机器上已有服务冲突（尤其 3425：新机器若装过 magpie 要先停掉）。

**3. 检查新机器先决条件**

```bash
ssh <alias> 'bash -lc "command -v codex && codex --version; echo \$SHELL; uname -m"'
```

没有 `codex` 就先装；确认登录 shell 能找到它（通常在 `~/.local/bin`，靠 `~/.profile` 加 PATH）。

**4. 服务器 codex 配置**（先备份 `cp -p ~/.codex/config.toml ~/.codex/config.toml.bak-<用途>`）

> 配置可以直接用 `scripts/sync-to-server.sh --all --host <alias>` 完成（它会写 provider、传清单、加成 hub、同步 skills 并验收）；下面是手工等价步骤。

```bash
scp ~/.codex/magpie-models.json <alias>:.codex/magpie-models.json
```

`~/.codex/config.toml`：顶层三行改成 `magpie` 那套，并追加两个表（顶层键必须写在所有 `[table]` 之前；不要重复定义 `[mcp_servers.*]`）：

```toml
model_provider = "magpie"
model_catalog_json = "/home/<user>/.codex/magpie-models.json"
model = "codex/gpt-6.1-sol"

[model_providers.magpie]
name = "magpie"
base_url = "http://127.0.0.1:3425/v1"
wire_api = "responses"
experimental_bearer_token = "magpie"
http_headers = { "x-openai-actor-authorization" = "magpie" }
requires_openai_auth = false

[mcp_servers.magpie]
url = "http://127.0.0.1:3425/mcp/magpie/hub"
```

如果新机器上已经有逐条的 `[mcp_servers.GitHub]` 之类，删掉，避免和 hub 重复。

**5. 同步 skills**

```bash
tar czf - -C ~/.config/magpie/library/skills --exclude .DS_Store . \
  | ssh <alias> 'tar xzf - -C ~/.codex/skills'
```

**6. 出网代理（新机器必做）**

先按「出网分流」一节装好 mihomo（二进制 + config + systemd），再建 `~/.codex/network.env`（权限 600，指向本地 mihomo），内容：

```sh
export HTTP_PROXY=http://127.0.0.1:7890
export HTTPS_PROXY=$HTTP_PROXY
export ALL_PROXY=$HTTP_PROXY
export http_proxy=$HTTP_PROXY
export https_proxy=$HTTP_PROXY
export all_proxy=$HTTP_PROXY
export NO_PROXY=localhost,127.0.0.1,::1
export no_proxy=$NO_PROXY
```

并在 `~/.profile` 里 source 它（`[ -r "$HOME/.codex/network.env" ] && . "$HOME/.codex/network.env"`）。

**7. 验收**

```bash
ssh <alias> 'bash -lc "
  curl -s -o /dev/null -w \"models=%{http_code}\n\" http://127.0.0.1:3425/v1/models
  curl -s -o /dev/null -w \"egress=%{http_code}\n\" https://api.openai.com/v1/models
  cd /tmp && codex exec --skip-git-repo-check \"reply with exactly OK\"
"'
```

期望：`models=200`、`egress=401`（到达 OpenAI）、CLI 输出 `OK`。MCP hub 用一条 POST `initialize` 验：

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:3425/mcp/magpie/hub \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"p","version":"0"}}}'
```

**8. 桌面端**：Codex → 选该 Host → 打开远程项目；桌面端连接本身就会带着两条转发，不需要额外进程。

## 常规操作

```bash
cd ~/Documents/DSH/codex-remote
scripts/tunnel.sh status
~/Documents/DSH/ferret/scripts/resident.sh status   # 常驻隧道（launchd）状态
scripts/resident.sh start    # 启动常驻隧道
scripts/tunnel.sh start      # 旧方式（桌面 master 携带转发）已不推荐
scripts/verify.sh
ssh -O check <alias>         # master 是否在
ssh -O exit  <alias>         # 关掉 master（转发消失）
ssh <alias> 'systemctl --user status mihomo --no-pager | head -3'   # 分流代理
ssh <alias> 'bash -lc "curl -s https://www.cloudflare.com/cdn-cgi/trace | grep ^ip="'  # 直连出口
ssh <alias> 'bash -lc "curl -s https://chatgpt.com/cdn-cgi/trace | grep ^ip="'         # 代理出口
```

## 同步：模型目录 / MCP / skills

一条命令，幂等，改服务器配置前会自动备份 `config.toml.bak-sync`：

```bash
~/Documents/DSH/codex-remote/scripts/sync-to-server.sh --all
# 分项：--models / --mcp / --skills / --host <别名>
```

| 参数 | 做什么 | 什么时候跑 |
| --- | --- | --- |
| `--models` | 上传 Mac 的 `~/.codex/magpie-models.json`（**模型显示名/供应商后缀也在里面**：magpie 设置「Provider in model names」改完，清单会重写，同步后服务器显示一致）；确保服务器 `config.toml` 是 `model_provider="magpie"`、`model_catalog_json` 指向该文件、`base_url=http://127.0.0.1:3425/v1`、`requires_openai_auth=false` | magpie 的 Agents 页改过模型/供应商后 |
| `--mcp` | 确保服务器只有一条 `[mcp_servers.magpie] url=…/mcp/magpie/hub`；发现其它逐条 MCP 会提示（hub 模式下应删） | 首次接入或修复；**日常改 MCP 只需在 Mac magpie 的 Library 里改，服务器不用动** |
| `--skills` | 把 `~/.config/magpie/library/skills` 打包同步到服务器 `~/.codex/skills`（保留服务器自己的 `.system`） | magpie 库里 skill 增删/更新后 |

脚本最后自动验收，期望输出：

```
models:  200
hub:     200
skills:  25
base_url: base_url = "http://127.0.0.1:3425/v1"
完成
```

手动等价命令（脚本不可用时）：

```bash
scp ~/.codex/magpie-models.json <alias>:.codex/magpie-models.json
tar czf - -C ~/.config/magpie/library/skills --exclude .DS_Store . | ssh <alias> 'tar xzf - -C ~/.codex/skills'
# MCP：只改 Mac 端 magpie 的 Library，hub 自动跟随
```

注意：服务器的 app-server **只在启动时读清单**，所以 `--models` 之后要让它重启一次才生效——杀掉服务器上的 `codex … app-server --listen unix://`，桌面端重连时会自动起新的（或按“reconnecting 急救”里的方法处理）。

规则：模型目录是 **magpie 在 Mac 上生成的产物**，不要手改；服务器 `base_url` 永远是 `3425`；供应商/账号/密钥留在 Mac；服务器不装 magpie。

## 排查

| 症状 | 定位 | 处理 |
| --- | --- | --- |
| 服务器模型超时/连接失败 | `scripts/tunnel.sh status`；`ssh -O check <alias>` | master 不在：`tunnel.sh start`；或打开桌面端重连 |
| `Warning: remote port forwarding failed for listen port …` | 正常现象（重复转发/睡眠后残留） | 不用处理；等 1–2 分钟再 `tunnel.sh restart` |
| 桌面端报 `255` / `proxy_command_failed code=255` | Host 里是否误加了 `ExitOnForwardFailure yes` | 删掉 |
| 桌面端一直 `reconnecting` / `socket hang up` | 服务器上旧 `codex app-server` daemon 占着 control socket：`~/.codex/app-server-control/app-server.log` 里会有 `Error: app-server control socket is already in use` | 见下方“reconnecting 急救” |
| 桌面端报 `remote-codex-not-found` | 远端 shell 找不到 codex | 装 CLI 或修 `~/.profile` 的 PATH；命令要用 `bash -lc` |
| 服务器 `rmcp ... 401 token_expired` / `codex_login ... Failed to refresh` | 服务器 `~/.codex/auth.json` 过期 | 与 MCP 无关；`codex login` 或忽略（模型走 magpie 不受影响） |
| MCP 全挂 / hub 404 | Mac magpie 的「MCP 路由」开关关了或 magpie 没跑 | 打开开关；curl initialize 应 200 |
| 模型列表和 Mac 不一致 | `magpie-models.json` 没刷新 | 重跑 scp |
| 服务器直连 OpenAI 000 | 设计如此（只有 mihomo 规则内的域名走隧道） | `bash -lc 'echo $HTTP_PROXY'` 应为 `http://127.0.0.1:7890`；只影响 OpenAI，下载仍直连 |
| 转发端口被“幽灵”占用（`nc` 能连、流量却 000、`fuser`/`lsof` 又看不到进程） | 旧 ssh 会话残留：远端 `ss -lnt` 仍显示两个端口在监听，但本地 `python3` 绑不上 | 杀对应的 `sshd: shijiaolong@notty` 会话（`ps -eo pid,lstart,cmd` 找时间对得上的），再重建 master |
| 新机器 3425 被占用 | 该机器上跑过 magpie 或别的服务 | 停掉它（拓扑 A 下服务器不跑 magpie），再重建 master |
| 多台服务器 A 的转发影响到 B | `ControlPath` 复用了同一个 socket | 每台一个 `ControlPath` |

### reconnecting 急救（服务器侧）

症状：桌面端连远程工作区一直转圈/`reconnecting`，本机子代理正常；桌面日志出现 `proxy_command_failed code=255`、`socket hang up`。

原因：服务器上有一个**旧的 app-server daemon 占着控制 socket**（常见于很久以前启动、PPID 为 1 的 `codex ... app-server --listen unix://`）。桌面端启动自己的 app-server 时报
`Error: app-server control socket is already in use` 后退出，桌面端就无限重连；它自带的清理只杀匹配 `desktop-ssh-websocket-v0.sock` 的进程，匹配不到这个旧 daemon。

```bash
# 1) 找旧 daemon 和孤儿 proxy
ssh <alias> 'ps -eo pid,ppid,lstart,cmd | grep "codex" | grep -v grep'
#    典型：<pid> 1  Oct 27 ... codex -c features.code_mode_host=true app-server --listen unix://
# 2) 确认 socket 归属
ssh <alias> 'ss -lxp | grep codex'
# 3) 杀掉旧 daemon 和残留 proxy（进程号换成上面查到的）
ssh <alias> 'kill -TERM <daemon_pid>; sleep 2; pkill -f "codex app-server proxy"'
# 4) 等 20–30 秒，桌面端会自行重连并启动新 daemon
ssh <alias> 'pgrep -fa "codex.*app-server"; ls -la ~/.codex/app-server-control/'
```

成功标志：远端出现新的 `codex ... app-server --listen unix://` 和 `codex app-server proxy`，`app-server-control.sock` 指向新的 `/tmp/codex-daemon-*/...`；桌面日志 `nextState=connected`。

注意：日志里持续出现的 `rmcp ... HTTP 401 token_expired` 是 Codex 自身登录过期（`~/.codex/auth.json`）导致的 MCP 连接失败，**不是**重连原因，也不影响模型；需要的话 `codex login` 一次。

## “已连接但对话超时” = 转发端口被残留会话占着

症状：桌面端显示已连接、远端 `ss -lnt` 能看到 3425/58922 在监听，但服务器发给模型的请求一直超时；`curl 127.0.0.1:3425/v1/models` 拿不到 200。

原因：Mac 网络切换/睡眠后旧 SSH 会话在服务器上残留（sshd 默认没有 ClientAliveInterval，死连接可以挂很久），它仍占着两条转发的监听端口。新连接绑定失败（配置没有 `ExitOnForwardFailure`，只打 warning），于是“端口在、界面连上、流量进死 socket”。

> 本机现状（2026-11-03）：服务器 sshd 已设 `ClientAliveInterval 15` / `ClientAliveCountMax 3` 并 reload 生效（`sudo sshd -T | grep -i clientalive` 返回 15/3）；客户端自愈守护**未安装**（用户选择只用 sshd 方案），`~/Documents/DSH/ferret/scripts/heal.sh` 仅作手动急救。

### 三层解法

1. **根治（服务器 sshd，需 root 一次）**——死连接 45 秒内被回收，端口自动释放：

```bash
sudo sed -i 's/^#*\s*ClientAliveInterval.*/ClientAliveInterval 15/' /etc/ssh/sshd_config
grep -q '^ClientAliveCountMax' /etc/ssh/sshd_config || echo 'ClientAliveCountMax 3' | sudo tee -a /etc/ssh/sshd_config
sudo systemctl reload sshd   # 或 sudo systemctl reload ssh
```

2. **客户端自愈守护（可选，当前未安装；用户选择只依赖 sshd 方案）**：`~/Documents/DSH/ferret/scripts/heal.sh`

```bash
scripts/heal.sh check       # 0=健康
scripts/heal.sh status      # master / 远端端口 / 端到端
~/Documents/DSH/ferret/scripts/heal.sh heal        # 异常时：清理旧 @notty 会话 → 释放端口 → 重建 master → 探测
scripts/heal.sh install     # launchd 守护，每 60 秒跑一次 heal（日志 log/heal.log）
scripts/heal.sh uninstall
```

实现要点：只杀 `sshd: <user>@notty` 的旧会话（pty 交互终端不动，desktop 的 proxy 会话会被断开后自动重连）；从服务器内部探测 `3425/v1/models`，200 才算健康。

3. **手动急救**：`ssh -O exit <alias>`、杀掉服务器上旧的 `sshd: <user>@notty` 会话、再 `scripts/tunnel.sh restart`。

## 能不能做成 magpie 插件？（结论：不能）

2026-11-03 实测：`magpie plugin add ./x.middleware.js` 能装上，但加载即失败：

```
middleware ./x.middleware.js didn't load: cannot resolve module "node:child_process":
"node:child_process" a middleware imports only files beside it; bundle packages into it
```

magpie 的网关插件（gateway hook/middleware）跑在受限模块沙箱里：**只能 import 同目录文件，没有 node 内置模块**（child_process/fs 等），所以无法启动/监督 ssh 进程。它适合做请求/响应改写、provider/auth 插件，不适合做常驻隧道。

因此常驻隧道继续用 launchd（系统原生、天然 KeepAlive），图形界面用 `/Applications/Ferret.app` 做控制面板。

## 约束

- Host 上可以、也应该有这两条转发；但**不要**加 `ExitOnForwardFailure`，也不要另起并发 alias。
- 服务器 codex 的 `base_url` 不能写成服务器自己的 3425 以外的地址；不要额外再开 16006 之类端口。
- DSH 远程工作区（`machines.json` `useSshConfig: false`）不走 `~/.ssh/config`，拿不到转发。
- 服务器上不要用 `magpie uninstall`（会改 `~/.codex/config.toml`）；手工删二进制和 `~/.config/magpie`。
- 读取凭据只报告存在/类型；token、口令不写进日志或工作区。
