# 评审工具诊断与历史保留

本文件只记录本评审聊天的工具诊断；开发原失败继续保存在 `evidence/acceptance/3.2/failure-history.json` 及对应原日志，未覆盖或删除。

1. 首次根规则读取命令最后误把 `C:/Users/A/.codex/skills` 目录交给 `Get-Content`，该命令退出1；此前根 `AGENTS.md`、规则主文已完整输出。随后使用本仓库已安装 `.agents/skills/bmad-code-review/SKILL.md`，成功读取技能和评审请求。此诊断不计测试成功。
2. 追踪身份生命周期时读取了不存在的 `frontend/src/identity-lifecycle.js`，PowerShell报告路径不存在。随后读取实际 `App.vue`、`router.js`、`api.js` 及 `action-focus.js`，没有补造或创建该产品文件。
3. 一次 `rg` 把 PowerShell未展开的 `frontend/tests/login-view*`、`frontend/tests/*view*` 当作具体路径，退出1，Windows报告语法错误。改用目录加 `-g '*view*.js'`，并按 `acknowledge`、`notices/ack`、`noticeSnapshot` 搜索全部前端测试和脚本，成功完成引用核对。

较长读出曾被显示预算截断，随后按文件/段落重新读取；未把截断的读出当成完整差异评审。实际验证的命令、退出码及运行前源码指纹由本目录 `run_check.py` 写入各自新标签的 `*-command.json` 和日志；复现探针退出0表示成功观察到所描述的错误行为，不能计为产品契约通过。
