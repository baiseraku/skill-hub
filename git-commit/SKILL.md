---
name: git-commit
description: >-
  通用 Git 提交 skill（任何语言/项目类型）：把当前项目改动提交到本地 git，需要时推送/
  同步到 GitHub——远程仓库已存在则直接推送，不存在则按项目文件夹名新建私有仓库。
  提交前逐项审核暂存内容；发现机密凭据、超 100MB 大文件、原始数据、系统垃圾或其他
  需要用户判断的文件时才请求确认，内容正常时直接 commit/push。
  用户说「提交一下 / commit / 推送 / 上传 / 同步到仓库 / 上传到 GitHub」等提交或上传意图时
  都用，即使没提 git 两个字；任何项目类型（含 R 项目）都适用本 skill。
whenToUse: >-
  用户提出「提交 / commit / 推送 / 上传 / 同步到仓库」等意图时。
  开始操作前先读本要求；若与用户当次指定范围冲突，以用户指定为准。
  任何项目类型（含 R 项目）的提交/上传都用本 skill。
when_to_use: >-
  用户提出「提交 / commit / 推送 / 上传 / 同步到仓库」等意图时。
  开始操作前先读本要求；若与用户当次指定范围冲突，以用户指定为准。
  任何项目类型（含 R 项目）的提交/上传都用本 skill。
metadata:
  version: 1.0.0
  source: 由 upload-r-to-git v1.2.0 泛化（2026-10-12）
disable-model-invocation: false
---

# 通用 Git 提交：内容审核 → 正常时直接 commit（→ push），有疑点时确认

## 适用范围

- 任何语言、任何类型的项目（R / Python / Web / 文档 / 数据分析等）
- 只本地提交，或提交并推送/同步到远程仓库（本机远程平台以 GitHub 为准）
- 用户当次指定与本文冲突时，以用户指定为准

## 环境事实（本机已配好，不要再重新配置）

- gh 位于 `~/.local/bin/gh`，已登录 baiseraku；SSH 密钥已配（走 ssh.github.com:443）
- git 身份：baiseraku / baiseraku@gmail.com
- 推送一律走 SSH（`git@github.com:...`），不需要用户再输密码或授权

## 提交内容审核规则（本 skill 的核心，任何一步都不许跳过）

先审再提：对将提交的每个文件判断「该不该进版本库」——add 前能排除的先排除，
整体 add 后也必须逐项核对暂存清单；是否需要用户确认按第 5 步判断。

**绝不提交（发现即写进 .gitignore 或取消暂存）：**

- 机密与凭据：`.env`、密钥/证书文件、token、密码、含硬编码 API key 的配置或代码
  —— 疑似机密的文件先停下来向用户报告，绝不直接提交
- 超大文件：任何 >100MB 的文件（GitHub 硬限制），超限一律写 .gitignore，绝不 add
- 原始数据与大数据：`Rawdata/`、`*.rds`、数据库 dump、本地数据文件等，除非用户明确要求入库
- 系统与编辑器垃圾：`.DS_Store`、`Thumbs.db`、`*.swp`、`.Rhistory`、`.RData`、`.idea/`、`.vscode/`
- 依赖目录与构建产物：`node_modules/`、`__pycache__/`、`venv/`、`dist/`、`build/`、`.cache/`

**应该提交：** 源代码、脚本、配置、文档、README、以及用户点名要入库的小体积产出。

**判不准的文件：** 单独列出来问用户，不要擅自决定提交或忽略。

## 执行步骤

1. 快照：确认在项目根目录，运行 `git status` / `git remote -v`，记录当前改动
2. .gitignore：没有则按文末模板创建；有则按本次文件清单补充规则
3. README（可选）：仅当用户要求，或新建仓库且项目还没有 README 时生成——
   从代码注释与文档提炼项目简介、文件清单、运行方式，以实际内容为准，不编造；
   已有 README 时更新而非重写
4. 暂存：`git add`（整体 `git add .` 或逐项均可），然后
   `git status` + `git diff --cached --stat` 核对暂存清单，对照上方审核规则逐项检查
5. **审核暂存清单（`git status` / `git diff --cached --stat`）**：
   - 若没有机密、超大文件、原始数据、垃圾文件或其他需要用户判断的异常，直接继续提交；
   - 若发现疑似机密、原始数据、异常大文件、来源不明文件或其他不确定项，先暂停，
     向用户列出具体文件和原因；根据用户决定取消暂存、补充 `.gitignore` 或继续。
6. 提交：`git commit -m "<提交信息>"`（信息规则见下）
7. 推送（仅当用户意图包含推送/上传/同步时才执行；用户只要「提交」就到第 6 步为止，
   即使远程已存在也不推送）：
   - 远程已存在（`git remote -v` 有 origin）→ `git push`
   - 本地无 .git 但远程已存在 → `git init -b main` + `git remote add origin`，
     先 `git pull --rebase --allow-unrelated-histories` 再提交推送
   - 用户要求上传/同步且远程不存在 → `gh repo create <项目文件夹名> --private --source . --push`
     —— 默认私有（用户明确要求时才改 --public），分支 main
8. 验证：推送出现分支/对象回显才算成功；新建 GitHub 仓库用
   `gh repo view <owner/name> --json visibility` 确认为 PRIVATE；
   失败必须报告原因，不得假装成功

## 提交信息

- 中文，概括本次改动；仓库已有提交历史时遵循其现有风格（语言、格式）
- 首次提交用「初始提交：<项目/改动目标>」，后续用「更新：<新增/修改内容概要>」
- 用户指定了提交信息时，以用户的为准

## 自查清单

- 暂存清单无机密、无 >100MB 文件、无原始数据/垃圾文件
- 暂存清单已完成逐项审核；仅在发现需要判断的文件时向用户确认
- （若推送）远程仓库 visibility = PRIVATE（新建仓库时），且推送输出正常并完成验证

## .gitignore 模板（通用版，按项目增删）

```gitignore
# macOS
.DS_Store
.Rhistory
.RData
.Rproj.user/

# 编辑器
*.swp
.idea/
.vscode/

# 机密与凭据
.env
.env.*
*.pem
*.key

# 依赖与构建产物
node_modules/
__pycache__/
*.pyc
venv/
.venv/
dist/
build/
.cache/

# 大文件 / 本地数据（按项目补充，如 Rawdata/、output/*.rds）
```
