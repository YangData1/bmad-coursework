# 故事1.9 Git交付准备

本次只生成交付清单、说明和核对结果，未暂存、提交或推送。1.9已由A明确接受（D-169），规格/原生done，累计58点；1.7/2.1继续冻结，不开始其他故事或实验。以下Git写操作仅供A之后自行执行。

## 范围、版本和指纹

核对记录时间：2026-11-25T21:46:57.948512+08:00。实际HEAD与本故事真实基线均为`6b94dc1c8b49bc0a25c614372a746819417661df`，分支`main`，上游`origin/main`，项目索引无暂存。本轮未访问个人配置、凭据、业务/个人数据库，没有发信或运行应用测试。

[commit-paths.txt](commit-paths.txt)逐行列出本次全部准确路径：28份已评审源码/测试/迁移/验证工具、首轮需修改、失败及修复红绿/重测、两轮独立评审、15项本人验收与差异重做、真实QQ授权/发送/收信/用码/双入口/旧登录/重启脱敏证据、最终接受，以及README/决策/冲刺/度量记录。包含本次三个交付文件自身，不使用目录通配暂存，不复制旧故事材料。

| 统计口径：全部清单文件的工作区原字节，含三个交付文件自身 | 结果 |
| --- | --- |
| 文件总数 | 631 |
| 总大小 | 10255335字节（9.780 MiB） |
| 最大单文件 | `decision-log.md`，239218字节 |
| 接受版本指纹 | 640/640匹配；收口检查文件另计且保持原字节 |
| 最终已评审源码 / 保护文件 | 28/28、13/13匹配 |
| 历史评审材料 | 373/373保持原字节 |

[git-delivery-checks.json](git-delivery-checks.json)保存每份交付文件的路径、原字节大小和SHA-256；仅该JSON自身不自哈希，避免递归，但统计及路径清单仍包含它。原接受前manifest/汇总/收口检查全部保持，不回写成新时点状态。

完整源码差异仍为`evidence/reviews/1.9/fix-001/delivery-01/source.patch`（134121字节，SHA-256 `d83ef975b643c1098aea470d6e7f111457a74f440a5d655ca6dcedd95b9420de`）；辅助脚本增补补丁仍为`evidence/acceptance/1.9/summary-delivery-01/additional-helpers.patch`。已接受的补丁重放证据保持，本轮不重复生成补丁或ZIP。接受前最终汇总SHA-256 `9185da9ba9075688d503dee95789a699079c026602e69170ef2c22825dc7080f`保持。

## 排除项与历史保留

白名单与当前Git修改/未忽略新增文件集合一致；所有路径均为相对仓库的具体文件。个人配置、SMTP授权码、实际密码/验证码/流程能力、数据库/备份、`.analysis`、`instance`、缓存、依赖和`frontend/dist`不在清单；清单没有SQLite头、未知二进制或符号链接。148张既有PNG均匹配已接受指纹，本轮未新增截图；真实QQ目录没有图片，保留的只是脱敏发送元数据、用途/次数及本人反馈。

只扫描候选交付文本，不打开被忽略的配置或凭据来比对秘密。定向检查未发现完整数字QQ地址、私钥头或JSON密码/验证码/流程能力明文；README中SMTP_APP_PASSWORD一处匹配为本机填写提示。源码与测试中的明确虚构口令、伪造配置及测试码是测试输入，不是个人凭据；扫描不能替代任意格式的全面秘密识别，结果范围和例外见checks的privacy。

首轮S19-R1-001/P2需修改、原open、两轮失败、修前196通过/新增6失败、修后202、原评审二轮独立关闭、开发后端最初459/4及修复/重测均保留；第四批反馈与落库差异/重做、M-13安装卡点与进度澄清、最终停服澄清也保留。机器检查不改写本人结果；M-11本人具体观察起止及个人统计缺测仍空。

## 空白提示：准确路径和行号

已跟踪差异的`git diff --check`退出0。对所有未跟踪新增文本逐份执行只读`git diff --no-index --check -- /dev/null <文件>`后，以下4份历史原件共49处提示，类型均为`trailing whitespace`。新增PNG按已接受指纹核对，不当作文本检查。暂存后预计`git diff --cached --check`报告同一批提示，不能声称全交付零提示。

| 历史文件 | 准确行号 | 说明 |
| --- | --- | --- |
| `evidence/acceptance/1.9/tests/backend-full-01.log` | 609, 612, 616 | 失败时运行器/诊断输出保留的行尾空白，原件不改 |
| `evidence/reviews/1.9/delivery-01/source.patch` | 19, 35, 36, 56, 57, 96, 97, 156, 160, 161, 211, 212, 237, 241, 242, 271, 309 | 统一差异的空白上下文行：每行仅一个空格前缀，属于补丁格式，原件不改 |
| `evidence/reviews/1.9/fix-001/delivery-01/source.patch` | 19, 35, 36, 56, 57, 96, 97, 156, 160, 161, 211, 212, 237, 241, 242, 293, 331 | 统一差异的空白上下文行：每行仅一个空格前缀，属于补丁格式，原件不改 |
| `evidence/reviews/1.9/fix-001/runs/frontend-red-01.log` | 221, 223, 238, 240, 255, 257, 272, 274, 289, 291, 306, 308 | 失败时运行器/诊断输出保留的行尾空白，原件不改 |

两份补丁中的34个单空格行是统一差异格式的上下文前缀；把补丁作为新增文本检查时会报行尾空白。日志中的15处来自原失败诊断输出。本次不裁剪、格式化或用`--whitespace=fix`改写历史，也不全局关闭空白检查。下方暂存后命令逐项比对49条预期诊断，出现额外提示即停止。

本机`core.autocrlf=true`。Git另可能提示“LF will be replaced by CRLF”，这是检出换行规则提示；迁移SQL已有`.gitattributes`强制LF。本说明核对工作区原字节SHA-256，暂存后另核对Git规范化blob，两种摘要不混用。

## PowerShell：先只读检查

在PowerShell按顺序运行以下各段，保持同一窗口；如期间修改文件，请重新从本段开始。异常会停止本段。此段不写Git。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$s19StageValidated = $false
$s19CommitValidated = $false
$s19Delivery = Get-Content -LiteralPath 'evidence/acceptance/1.9/git-delivery-checks.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$s19Paths = @(Get-Content -LiteralPath 'evidence/acceptance/1.9/commit-paths.txt' -Encoding UTF8)
$s19Head = (git rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $s19Head -ne $s19Delivery.baseline_commit) { throw 'HEAD与本次交付基线不符。' }
$s19Branch = (git branch --show-current).Trim()
if ($LASTEXITCODE -ne 0 -or $s19Branch -ne 'main') { throw '当前不是main。' }
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw '索引已有暂存或检查失败，停止。' }
if ($s19Paths.Count -ne $s19Delivery.statistics.file_count -or @($s19Paths | Sort-Object -Unique).Count -ne $s19Paths.Count) { throw '路径数量不符或重复。' }
$s19ExpectedPaths = @($s19Delivery.fingerprints.path) + @($s19Delivery.self_hash_exclusion)
if (@(Compare-Object ($s19Paths | Sort-Object) ($s19ExpectedPaths | Sort-Object)).Count -ne 0) { throw '清单与指纹范围不符。' }
foreach ($s19File in $s19Delivery.fingerprints) {
    $s19Item = Get-Item -LiteralPath $s19File.path
    $s19Hash = (Get-FileHash -LiteralPath $s19File.path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($s19Item.Length -ne $s19File.bytes -or $s19Hash -ne $s19File.sha256) { throw ('文件已变化：' + $s19File.path) }
}
$s19Changed = @(git -c core.quotePath=false diff --name-only HEAD)
if ($LASTEXITCODE -ne 0) { throw '读取修改列表失败。' }
$s19Untracked = @(git -c core.quotePath=false ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0) { throw '读取新增列表失败。' }
$s19ActualPaths = @(($s19Changed + $s19Untracked) | Sort-Object -Unique)
if (@(Compare-Object ($s19Paths | Sort-Object) $s19ActualPaths).Count -ne 0) { throw '工作区范围已变化。' }
$s19Total = ($s19Paths | ForEach-Object { (Get-Item -LiteralPath $_).Length } | Measure-Object -Sum).Sum
if ($s19Total -ne $s19Delivery.statistics.total_bytes) { throw '交付总大小不符。' }
'只读核对通过，仍未暂存。'
```

## PowerShell：之后决定交付时，精确暂存并检查

本轮助手没有执行本段。不使用`git add .`、`-A`、强制加入忽略文件或修改全局配置。

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/1.9/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
$s19StagedPaths = @(git -c core.quotePath=false diff --cached --name-only)
if ($LASTEXITCODE -ne 0 -or @(Compare-Object ($s19Paths | Sort-Object) ($s19StagedPaths | Sort-Object)).Count -ne 0) { throw '暂存范围与清单不符。' }
$s19IndexHashes = @{}
foreach ($s19Path in $s19Paths) {
    $s19Entry = @(git --literal-pathspecs ls-files --stage -- $s19Path)
    if ($LASTEXITCODE -ne 0 -or $s19Entry.Count -ne 1 -or $s19Entry[0] -notmatch '^\d+ ([0-9a-f]{40,64}) 0\t') { throw ('暂存条目异常：' + $s19Path) }
    $s19IndexHash = $Matches[1]
    $s19WorktreeBlob = (git hash-object ('--path=' + $s19Path) -- $s19Path).Trim()
    if ($LASTEXITCODE -ne 0 -or $s19WorktreeBlob -ne $s19IndexHash) { throw ('暂存内容与工作区不一致：' + $s19Path) }
    $s19IndexHashes[$s19Path] = $s19IndexHash
}
$s19CheckOutput = @(git -c core.quotePath=false -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab diff --cached --check)
$s19CheckExit = $LASTEXITCODE
$s19Headers = @($s19CheckOutput | Where-Object { $_ -match '^.+:\d+: (trailing whitespace|space before tab in indent|new blank line at EOF)\.$' })
$s19ExpectedHeaders = @(
    foreach ($s19File in $s19Delivery.whitespace.files) {
        foreach ($s19Diagnostic in $s19File.diagnostics) { "$($s19File.path):$($s19Diagnostic.line): $($s19Diagnostic.reason)." }
    }
)
if ($s19CheckExit -ne 2 -or @(Compare-Object ($s19Headers | Sort-Object) ($s19ExpectedHeaders | Sort-Object)).Count -ne 0) { throw '空白提示不等于已记录的49条历史诊断，停止。' }
$s19Headers
git diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '查看暂存统计失败。' }
$s19StageValidated = $true
'暂存路径、Git规范化内容与49条历史空白提示核对通过。'
```

暂存后blob及空白分支仍待A实际执行，本轮没有写项目索引来模拟。若失败，保留输出核对原因，不自动重置索引、删历史或强行提交。

## PowerShell：提交，核对后单独推送

确认暂存统计后执行：

```powershell
if (-not $s19StageValidated) { throw '尚未完成暂存后核对。' }
git commit -m 'feat: 完成故事1.9邮箱找回和全部旧登录失效'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不执行推送。' }
$s19Parent = (git rev-parse HEAD^).Trim()
if ($LASTEXITCODE -ne 0 -or $s19Parent -ne $s19Delivery.baseline_commit) { throw '提交父基线不符。' }
$s19CommittedPaths = @(git -c core.quotePath=false diff-tree --no-commit-id --name-only -r HEAD)
if ($LASTEXITCODE -ne 0 -or @(Compare-Object ($s19Paths | Sort-Object) ($s19CommittedPaths | Sort-Object)).Count -ne 0) { throw '提交范围不符。' }
foreach ($s19Path in $s19Paths) {
    $s19CommittedBlob = (git rev-parse ('HEAD:' + $s19Path)).Trim()
    if ($LASTEXITCODE -ne 0 -or $s19CommittedBlob -ne $s19IndexHashes[$s19Path]) { throw ('提交内容不符：' + $s19Path) }
}
git show --stat --oneline HEAD
if ($LASTEXITCODE -ne 0) { throw '查看提交摘要失败。' }
$s19Remaining = @(git status --porcelain)
if ($LASTEXITCODE -ne 0 -or $s19Remaining.Count -ne 0) { throw '提交后工作区仍有变化，请先核对。' }
$s19CommitValidated = $true
'提交范围和内容核对通过；尚未推送。'
```

查看摘要后，如决定上传，再单独运行：

```powershell
if (-not $s19CommitValidated) { throw '尚未完成提交后核对。' }
git push origin HEAD:main
if ($LASTEXITCODE -ne 0) { throw '推送失败；保留本地提交，不强推、不重复提交。' }
git status --short --branch
```

本次只核对已有远端名称及上游配置，没有网络fetch/push；未来提交钩子、远端认证、分支保护或远端前进情况需实际执行后确认。不要把远端密码、SMTP授权码或验证码贴到聊天。
