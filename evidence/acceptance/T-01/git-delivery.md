# T-01准确Git提交范围与命令

T-01已由A明确接受，记录时间2026-11-22 21:04:04 +08:00；当前没有暂存、提交或推送。基线/当前HEAD为`45a61b4e83479b87593f5ac55a09a184e71625b2`，分支main。

## 准确路径

[commit-paths.txt](commit-paths.txt)逐行列出本次应提交的**完整仓库相对文件路径**，UTF-8无BOM，供Git直接读取；不含通配符。源码、运行工具和回归测试、pyproject/uv.lock、frontend/package.json/package-lock.json、.python-version、.gitattributes、脱敏示例、README、规则主文、准备跟踪/当前计划/规格/两份规则提案历史、两轮评审/fix-001、验收/最终接受/交付、decision-log和过程CSV均在清单中。accepted-delivery-manifest.json附逐文件指纹，便于对照；保留所有先前真实失败/修复/复审输入，不覆盖历史。

不额外暂存未改动的AGENTS.md、epics.md、sprint-status.yaml和批准v1基线，它们已在既有Git基线中；所有未实施故事状态保持。若清单生成后又改动文件，先检查新增变化并更新清单/指纹，再提交，不把旧快照当最新。

## 排除范围

个人`instance/`配置、数据库和备份、`.env`及个人环境文件、`.venv/`、`node_modules/`、`frontend/dist/`、Python/pytest缓存、`.analysis/`及BMAD本机个人配置按.gitignore排除。根目录误生成日志` finalize UX design and related PRD amendments`保留原样，不在清单。清单内验证/评审的`.log`文件是已有脱敏真实证据，属于交付范围。

## 由A执行的命令

在PowerShell逐行运行；以下命令尚未由助手执行。使用精确清单暂存：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/T-01/commit-paths.txt
git diff --cached --check
git diff --cached --stat
git status --short
```

检查没有错误，并确认暂存文件和commit-paths.txt一致；个人配置/数据库/缓存/误生成日志不应被暂存，误生成日志继续显示`??`是正确的。然后创建本地提交：

```powershell
git commit -m "feat: establish and accept T-01 application foundation"
git rev-parse HEAD
git status --short
```

最后一项应只剩未跟踪误生成日志（本轮已核对的其他交付文件均包含于精确清单时）。真实新SHA以该次git rev-parse输出为准。本轮没有提供/执行push，也没有因本地提交进入1.1。
