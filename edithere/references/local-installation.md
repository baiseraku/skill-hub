# 本机 EditHere 配置

- CLI 完整路径：`/Applications/EditHere.app/Contents/MacOS/edithere-cli`
- 程序目录：`/Applications/EditHere.app`
- CLI 版本：实际 `--version` 输出为 `EditHere 0.12.5`
- 使用方式：macOS 应用包
- skill 来源：`Inginnng/EditHere`，分支 `codex/native`，commit `fdf6b9b89eebec058ee995d540906d8c05f54b03`
- 配置日期：2026-11-05

## 本机验证

- 使用 CLI 完整路径执行 `--version` 与 `--help`，在获准的正常本机执行环境中退出码均为 `0`。
- 本机 Codex 受限执行环境中的两条检查均退出 `-6`，Qt 报告 `Incompatible processor. This Qt build requires the following features: neon`；在本次具体命令获准使用 `sandbox_permissions: require_escalated` 后检查通过。后续调用若遇到同一错误，应使用工具允许且经过审批的本机执行方式，不更改全局安全设置。
- 未执行 `annotate`、`capture` 或 `open`，未启动 GUI，未触发屏幕录制权限申请。GUI 首次启动与实际标注会话尚未验证。
- 没有修改 PATH、开机启动、Gatekeeper、SIP 或 quarantine 属性。
- 本技能文件于本会话新装；本次提供的技能清单尚无 `edithere`，应重新加载 Codex 或开启新会话后核查发现状态。
