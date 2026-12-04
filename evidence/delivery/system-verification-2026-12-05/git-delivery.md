# D22修复、全系统验证与O26风险说明：Git交付指南

本指南供A随后自行执行；助手本轮未暂存、提交或推送。当前为main、基线 `bb6ef6a6c1e20128467847f933f063ac08599a96` 加D22已独立评审两文件补丁，不存在可引用的新提交号。D-222已真实记录B选项：仅当前候选、本次课程交付有保留接受，O26仍open/root-cause-unknown。

精确范围见[commit-paths.txt](commit-paths.txt)，逐文件size/SHA-256/raw Git blob OID见[manifest](git-delivery-manifest.json)，只读保护核对见[audit](git-delivery-audit.json)。全部变动均列入清单，仅排除已批准的17份本地日志/缓存；其路径和保护摘要也在manifest中。D22、O26原失败、修正与重测、两批系统验证、两类独立报告及本次真实风险决定一并交付。旧“未执行/待接受”按当时时点保留，不回填历史报告。

不交付个人配置/凭据、虚构运行配置、数据库/备份、依赖目录、缓存及构建产物；独立虚构运行根目录不打包。构建虽不纳入Git，仍核对当前3份构建与候选一致。交付核对工具不会操作数据库或发信。README、KNOWN-LIMITATIONS和最终有保留验收披露影响、未知范围、核实状态/原ID/保存结果后的恢复及手动重填限制。

## 第一批：预检及精确暂存（由A执行）

以下分三批；不要整篇一次执行。每批有差异、非零或意外路径即停止，保留输出，不自动重试、改配置或重写历史。第一批预计worktree核对passed=true、319份候选源码和3份本机构建相符、暂存原字节转换模拟通过。

在项目PowerShell运行：

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
$deliveryRoot = 'evidence/delivery/system-verification-2026-12-05'
$deliveryList = "$deliveryRoot/commit-paths.txt"
$deliveryVerifier = "$deliveryRoot/verify-git-delivery.py"
$deliveryPython = '.\.venv\Scripts\python.exe'
$deliveryManifestHash = (Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash
Write-Host "先将manifest摘要与助手交付回复核对：$deliveryManifestHash"
& $deliveryPython -B $deliveryVerifier worktree
if ($LASTEXITCODE -ne 0) { throw '工作区、候选、路径或保留项预检失败；停止' }
```

核对摘要及输出后，才执行暂存：

```powershell
git --literal-pathspecs -c core.longpaths=true -c core.autocrlf=false -c core.safecrlf=true add --pathspec-from-file=$deliveryList
if ($LASTEXITCODE -ne 0) { throw '暂存失败；保留现场，不自动重试' }
```

只用准确清单，不替换为add .、add -A或commit -a。longpaths/autocrlf/safecrlf均为单次命令参数，不修改Git配置。已实际只读模拟全部交付文件的clean结果，未使用hash-object -w。原Git六项的6/6实际通过另见D22报告，指纹检查不冒充六项执行。

## 第二批：核对暂存、查看差异，再提交（由A执行）

沿用同一PowerShell会话变量；若重开窗口，重设路径并从最终回复重新核对manifest摘要，不能重新取一个变化后的摘要当作旧摘要。

```powershell
if ((Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash -ne $deliveryManifestHash) { throw '封存manifest已变化；停止' }
& $deliveryPython -B $deliveryVerifier index
if ($LASTEXITCODE -ne 0) { throw '暂存路径/blob/候选/保留项不符；停止' }
git -c core.quotePath=false diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw 'stat失败' }
git -c core.quotePath=false diff --cached --name-status
if ($LASTEXITCODE -ne 0) { throw 'name-status失败' }
git -c core.whitespace=cr-at-eol,-blank-at-eof diff --cached --check -- backend/tests README.md KNOWN-LIMITATIONS.md _bmad-output/implementation-artifacts/spec-d22-01-git-validation.md _bmad-output/implementation-artifacts/deferred-work.md decision-log.md evidence/issues.csv
if ($LASTEXITCODE -ne 0) { throw '当前代码和文档空白检查失败；停止' }
git diff --cached -- backend/tests README.md KNOWN-LIMITATIONS.md _bmad-output/implementation-artifacts/spec-d22-01-git-validation.md _bmad-output/implementation-artifacts/deferred-work.md decision-log.md evidence/issues.csv
if ($LASTEXITCODE -ne 0) { throw '差异查看失败' }
```

暂存区应恰好为清单；每个blob须与工作区原字节一致，包括manifest自身。manifest自哈希由本会话锁定，其他文件由manifest列出，避免循环指纹。未变化的候选源码也核对blob，构建在本地核对。

原始历史证据可能有CR行尾、patch上下文空格及原日志空白提示；逐路径的只读检查范围/数量见[git-delivery-whitespace.json](git-delivery-whitespace.json)。这不是额外产品失败，不批量格式化旧日志或补丁。需要查看原始规则提示时执行下列只读命令；预期可非零，应对照上述清单，不把它当全部新文件无提示：

```powershell
git -c core.quotePath=false diff --cached --check | Select-Object -First 20 -Wait
$deliveryWhitespaceExit = $LASTEXITCODE
Write-Host "原始空白检查退出码：$deliveryWhitespaceExit；仅显示前20行，按清单核对范围"
```

查看完成且核对通过后，由A决定执行：

```powershell
if ((Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash -ne $deliveryManifestHash) { throw 'manifest变化；停止' }
& $deliveryPython -B $deliveryVerifier index
if ($LASTEXITCODE -ne 0) { throw '提交前核对失败' }
git commit -m 'test: validate system delivery and document O26 risk'
if ($LASTEXITCODE -ne 0) { throw '提交失败；保留现场，不自动补交或amend' }
& $deliveryPython -B $deliveryVerifier commit --ref HEAD
if ($LASTEXITCODE -ne 0) { throw '新提交核对失败；不要推送' }
git log -1 --format=fuller
git -c core.quotePath=false status --short --untracked-files=all
```

预期新提交是bb6ef6a完整基线的单父直接后继，增量恰等于清单，提交blob含D22修复并与候选相符。只保留17份既有未跟踪排除项，其他差异停止处理。新提交哈希以真实输出为准，不预填。提交后的指纹匹配用于证明与已验证候选对应，不宣称已重新对该新提交运行整套系统测试。

## 第三批：推送并确认远端（由A执行）

本轮只读ls-remote实际观测origin/main仍为bb6ef6a完整基线；远端随后可能变化。仅普通推送，不force、不改配置、不自动rebase/reset。

```powershell
if ((Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash -ne $deliveryManifestHash) { throw 'manifest变化；停止' }
& $deliveryPython -B $deliveryVerifier commit --ref HEAD
if ($LASTEXITCODE -ne 0) { throw '推送前提交核对失败' }
git push origin HEAD:refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '推送失败；保留输出，不force或改写历史' }
$deliveryRemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '远端确认失败' }
$deliveryRemoteHead = ($deliveryRemoteLine -split '\s+')[0]
$deliveryLocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $deliveryRemoteHead -ne $deliveryLocalHead) { throw '远端main与本地HEAD不同；保留现场' }
Write-Output $deliveryRemoteLine
```

远端哈希相等才记录上传成功；本指南中的暂存/提交/推送/未来index与commit模式尚未执行。若远端前进导致拒绝，停止反馈，不自行处理为历史改写。

今后需要新目录检出时，先使用 `git -c core.longpaths=true -c core.autocrlf=false clone --no-checkout <仓库地址> <新目录>`，再在该目录用同样单次参数checkout真实新提交，按manifest检查原字节；不在本轮再造一次系统通过结论。

O26始终open/root-cause-unknown；风险接受不表示根因解决或生产适用。20条done/162点保持，不自动关闭史诗/冲刺/项目。R1—R3留第二轮回顾；实验A继续观察至2026-12-07 19:56:03北京时间，不提前结算。
