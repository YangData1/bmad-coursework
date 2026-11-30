# 本次准确Git提交清单与自行上传步骤

主项目：D:\UserData\Documents\ChatGPT\软件工程项目。当前分支main，远程名origin，HEAD仍7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5；助手没有暂存、提交或推送。本清单绑定此时工作区，包含4107个新增/修改文件，实际路径逐条见commit-files.txt，大小/SHA见commit-files.json。

## 提交范围

- 1.7/2.1已评审产品增量、测试及0006/0007；本机43路径采用，其中3份旧测试仅CRLF→LF，在Git中可能没有内容差异，以本清单为准。
- README、两个实验后主线故事记录、两份接受收口、原生状态及计划/准备/决策/度量记录。当前两故事done、累计68点，未结束冲刺或启动下一故事。
- 实验设计/G-A/材料与提示、原X/Y首交付/首评/修复/复验、整合/文案独立复核、68项本人记录、原失败/差异/工具错误和新主线回归证据。全部历史原件保留，观察期尚未结束。
- 本提交清单、只读校验脚本和说明自身。

数据库/备份、私有配置/密码/验证码/收件箱/浏览器目录、依赖/cache不在候选。外部应用前备份保留于D:\CourseLabs\ExperimentA\run-01\main-application-01\backup\main，不上传个人数据。文本字段检查的两个authorization键是操作者授权原话，非认证头，见audit-summary.json。

## 在PowerShell顺序执行

以下命令留给A自行执行；本说明没有触发任何Git写入。先定位：

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
.\.venv\Scripts\python.exe -X utf8 evidence/experiment-a/run-01/git-handoff-01/verify-commit-list.py
```

应显示PASS及4107个文件。若显示STOP，先停止并带回错误，别用旧清单覆盖新改动。

Windows当前存在自动换行转换设置。为保留封存SHA所对应的原字节，**仅在本次暂存命令使用-c core.autocrlf=false**；这不修改全局配置、仓库配置或.gitattributes。不要改为git add .：

```powershell
git -c core.autocrlf=false --literal-pathspecs add --pathspec-from-file=evidence/experiment-a/run-01/git-handoff-01/commit-files.txt
.\.venv\Scripts\python.exe -X utf8 evidence/experiment-a/run-01/git-handoff-01/verify-commit-list.py --staged
git diff --cached --stat
```

第二次应PASS，并显示staged_raw_bytes_verified为true：逐一确认暂存路径及Git blob字节与工作区清单一致。若失败，保留现场并带回提示，不提交。

核对暂存范围后提交，再上传已有origin/main：

```powershell
git commit -F evidence/experiment-a/run-01/git-handoff-01/commit-message.txt
git push origin main
git status --short
git log -1 --oneline
```

预期上传成功后工作区无本次未提交项；实际新提交号由Git生成，不预填。若远程有新提交导致push拒绝，先停止并带回提示，不使用强制推送。认证由A在本机完成，不把密码/授权码贴聊天。

GitHub核对README顶部68点、两份acceptance closeout和实验run-01证据入口。需要在新Windows目录复核原字节SHA时，克隆命令单次使用git -c core.autocrlf=false clone <仓库地址>，避免检出时转换换行；数据库和秘密仍重新按明确授权准备。

## 观察与剩余工作

两故事各7日代理观察窗口至2026-12-07T19:56:03+08:00，准确接受消息时刻缺测，done时刻另记；done前阶段不算done后返工，返工结果尚空。后续真实登记/角色联动/完整NFR仍待各故事执行。本次提交不意味着冲刺或实验观察全部结束，也不授权下一故事。
