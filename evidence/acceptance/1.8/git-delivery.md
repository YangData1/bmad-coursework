# 故事1.8 Git交付准备

本次只准备交付，未执行暂存、提交或推送。故事1.8保持done，累计验收50点；1.7/2.1继续冻结，不开始其他故事。以下写操作命令供A之后在本机决定执行，不表示本轮已执行。

## 已核对的范围与指纹

核对时间：2026-11-24T23:00:53+08:00。实际HEAD、接受基线均为`823de9ab3ca313d9bbb418d137f168154676326a`，分支`main`，上游`origin/main`，Git索引为空。

[commit-paths.txt](commit-paths.txt)逐行列出本次准确路径，包含23份源码/测试/验证辅助、测试隔离修复、两轮独立评审、失败及受保护重跑、修复红绿/重测、Mock本人检查、真实QQ脱敏发送与收信闭环、最终接受、README/决策/度量/冲刺记录；另含本次交付清单、说明和[核对结果](git-delivery-checks.json)。不复制旧故事、不另造ZIP或补丁。

| 交付统计（工作区原字节，不是Git压缩体积） | 结果 |
| --- | --- |
| 文件总数（含交付元数据自身） | 359 |
| 总大小 | 5974165字节（5.697 MiB） |
| 最大单文件 | `decision-log.md`，233804字节 |
| 已接受文件原指纹 | 355/355匹配，接受manifest自身另外计入交付 |
| 最终已评审源码 / 保护文件 | 23/23、12/12匹配 |
| 原独立评审材料 | 89/89保持原字节 |

完整源码补丁仍为`evidence/reviews/1.8/fix-001/delivery-01/source.patch`，122932字节，SHA-256 `fe12d350966152af38021100984c72f7f57af2c851c8a7d9a5c2b14a56a344c9`；原接受前汇总SHA-256 `937e798a4b6e7fce91d325bc4c374e659eac39916435c51d1e80a7d162d59991`保持。全部交付文件大小/摘要保存在checks的fingerprints中，只有checks自身不自哈希，以避免递归；统计仍包含它。旧manifest不覆盖，本次新增交付文件不冒称属于旧接受时点。

## 排除与历史保留

清单采用已接受文件集合加本次三个交付文件的白名单；它与当前Git修改/新增集合一致。个人配置、SMTP授权码、实际密码/验证码/flow能力、数据库/备份、`.analysis`、`instance`、缓存、依赖目录和`frontend/dist`均不在清单。只核对路径及候选交付文本，不打开个人配置、库或凭据；不启停服务、不发信、不重跑应用测试。

真实QQ证据只保留脱敏邮箱、授权用途/次数、发送状态及本人反馈；未附真实收件箱截图、真实码或凭据。源码/隔离回归中的明确虚构密码、验证码与伪造配置是必要测试输入，不是个人凭据。定向文本检查未发现完整QQ地址、私钥、SMTP认证载荷或真实验证目录内的敏感值；一个`code: OK`接口结果误匹配已人工确认是状态枚举。72张既有隔离浏览器截图与接受指纹一致，真实收信目录没有图片。

首轮S18-REVIEW-001隔离事件、有保留结论、原open/defer、受保护387项重跑、虚构红灯/修复/后续390项及第二轮关闭、M09差异与补查均保持原件。没有回写首轮为无保留通过；本次只做文件核对，不把既有测试结果说成本轮重测。

## 空白提示的准确范围

已跟踪源码差异的`git diff --check`退出0。另对全部新增文本以只读`git diff --no-index --check -- /dev/null <路径>`检查（PNG不作为文本检查），发现以下10份历史原始日志/补丁共59处提示；完整行号和类型见checks的whitespace.files。实际暂存后预计`git diff --cached --check`也会报告这些原件提示，不能说全交付零提示。

| 原始文件 | 提示行号 | 说明 |
| --- | --- | --- |
| `evidence/acceptance/1.8/runs/frontend-01.log` | 198, 200, 215, 217, 232, 234 | 运行器/诊断行尾空白；原件不改 |
| `evidence/acceptance/1.8/runs/frontend-02.log` | 198, 200, 215, 217, 232, 234 | 运行器/诊断行尾空白；原件不改 |
| `evidence/acceptance/1.8/runs/frontend-04.log` | 198, 200, 215, 217, 233, 247 | 运行器/诊断行尾空白；原件不改 |
| `evidence/reviews/1.8/delivery-01/source.patch` | 19, 40, 48, 74, 75, 78, 79, 84, 85, 137, 138 | 补丁上下文/原始空白；原件不改 |
| `evidence/reviews/1.8/fix-001/delivery-01/source.patch` | 19, 40, 48, 74, 75, 78, 79, 84, 85, 137, 138, 178, 257, 258 | 补丁上下文/原始空白；原件不改 |
| `evidence/reviews/1.8/fix-001/fix-only-attempt-01.patch` | 16, 95, 96 | 补丁上下文/原始空白；原件不改 |
| `evidence/reviews/1.8/fix-001/fix-only.patch` | 16, 95, 96 | 补丁上下文/原始空白；原件不改 |
| `evidence/reviews/1.8/fix-001/runs/backend-all-01.log` | 5 | 末尾新增空行；原件不改 |
| `evidence/reviews/1.8/fix-001/runs/red-01.log` | 90, 92, 99, 104, 186, 188, 195, 200 | 运行器/诊断行尾空白；原件不改 |
| `evidence/reviews/1.8/fix-001/runs/red-fictional-correct-root-02.log` | 21 | 末尾新增空行；原件不改 |

前端日志/红灯日志保留测试运行器或诊断输出的行尾空白；两份后端日志保留末尾空行。补丁中的单个空格上下文行是统一差异格式的一部分，作为“新增的补丁文本文件”检查时会被提示；不能为消提示删除上下文前缀或重写已评审补丁。首份失败补丁也保留失败时字节。以下命令会逐项比对59处预期提示，出现额外提示即停止；不使用`--whitespace=fix`、不批量格式化历史、不全局关闭检查。

本机`core.autocrlf=true`，Git可能另显示“LF will be replaced by CRLF”提示，这是未来检出换行规则的提示，不代表已经改写源码或新增产品问题。原字节指纹与暂存后Git规范化blob分别核对，不把二者混为同一个摘要。

## PowerShell：先检查（不写Git）

打开PowerShell，整段复制运行。后续各段应在同一窗口执行；如中途修改文件，重新从核对开始。脚本中的异常会停止本段。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$stageValidated = $false
$commitValidated = $false
$delivery = Get-Content -LiteralPath 'evidence/acceptance/1.8/git-delivery-checks.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$paths = @(Get-Content -LiteralPath 'evidence/acceptance/1.8/commit-paths.txt' -Encoding UTF8)
$head = (git rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $head -ne $delivery.baseline_commit) { throw 'HEAD与交付基线不符，停止。' }
$branch = (git branch --show-current).Trim()
if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw '当前不是main，停止。' }
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw '索引已有暂存或检查失败，停止。' }
if ($paths.Count -ne $delivery.statistics.file_count -or ($paths | Sort-Object -Unique).Count -ne $paths.Count) { throw '路径数量不符或重复。' }
$expectedPaths = @($delivery.fingerprints.path) + @($delivery.self_hash_exclusion)
if (@(Compare-Object ($paths | Sort-Object) ($expectedPaths | Sort-Object)).Count -ne 0) { throw '路径清单与指纹范围不符。' }
foreach ($file in $delivery.fingerprints) {
    $item = Get-Item -LiteralPath $file.path
    $hash = (Get-FileHash -LiteralPath $file.path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($item.Length -ne $file.bytes -or $hash -ne $file.sha256) { throw ('文件已变化：' + $file.path) }
}
$changed = @(git -c core.quotePath=false diff --name-only HEAD)
if ($LASTEXITCODE -ne 0) { throw '读取修改列表失败。' }
$untracked = @(git -c core.quotePath=false ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0) { throw '读取新增列表失败。' }
$actualPaths = @(($changed + $untracked) | Sort-Object -Unique)
if (@(Compare-Object ($paths | Sort-Object) $actualPaths).Count -ne 0) { throw '工作区范围已变化，停止。' }
$totalBytes = ($paths | ForEach-Object { (Get-Item -LiteralPath $_).Length } | Measure-Object -Sum).Sum
if ($totalBytes -ne $delivery.statistics.total_bytes) { throw '交付总大小不符。' }
'核对通过；当前仍未暂存。'
```

## PowerShell：之后需要交付时，精确暂存并检查

本轮助手未执行此段。它只按清单暂存，不使用`git add .`、`-A`或强制加入忽略文件。

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/1.8/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
$stagedPaths = @(git -c core.quotePath=false diff --cached --name-only)
if ($LASTEXITCODE -ne 0 -or @(Compare-Object ($paths | Sort-Object) ($stagedPaths | Sort-Object)).Count -ne 0) { throw '暂存路径与清单不一致。' }
foreach ($path in $paths) {
    $entry = @(git --literal-pathspecs ls-files --stage -- $path)
    if ($LASTEXITCODE -ne 0 -or $entry.Count -ne 1 -or $entry[0] -notmatch '^\d+ ([0-9a-f]{40,64}) 0\t') { throw ('暂存条目异常：' + $path) }
    $indexHash = $Matches[1]
    $worktreeBlob = (git hash-object ('--path=' + $path) -- $path).Trim()
    if ($LASTEXITCODE -ne 0 -or $worktreeBlob -ne $indexHash) { throw ('暂存内容与工作区不一致：' + $path) }
}
$checkOutput = @(git -c core.quotePath=false -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab diff --cached --check)
$checkExit = $LASTEXITCODE
$headers = @($checkOutput | Where-Object { $_ -match '^.+:\d+: (trailing whitespace|space before tab in indent|new blank line at EOF)\.$' })
$expectedHeaders = @(
    foreach ($file in $delivery.whitespace.files) {
        foreach ($diagnostic in $file.diagnostics) { "$($file.path):$($diagnostic.line): $($diagnostic.reason)." }
    }
)
if ($checkExit -notin @(0,2) -or @(Compare-Object ($headers | Sort-Object) ($expectedHeaders | Sort-Object)).Count -ne 0) { throw '空白检查与已保存的历史提示不一致，停止。' }
$headers
git diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '查看暂存统计失败。' }
$stageValidated = $true
'暂存路径、规范化内容及59处预期历史提示核对通过。'
```

暂存后的规范化blob和空白分支尚待A实际执行；本次只读文件检查未冒称验证过项目索引写入。若有失败，先保留输出并核对原因，不自动删除历史、重置索引或强行提交。

## PowerShell：确认暂存统计后再提交，最后单独推送

```powershell
if (-not $stageValidated) { throw '尚未完成暂存后核对。' }
git commit -m 'feat: 完成故事1.8邮箱换绑及隔离验证'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不执行推送。' }
$parent = (git rev-parse HEAD^).Trim()
if ($LASTEXITCODE -ne 0 -or $parent -ne $delivery.baseline_commit) { throw '提交父基线不符，不执行推送。' }
$committedPaths = @(git -c core.quotePath=false diff-tree --no-commit-id --name-only -r HEAD)
if ($LASTEXITCODE -ne 0 -or @(Compare-Object ($paths | Sort-Object) ($committedPaths | Sort-Object)).Count -ne 0) { throw '提交范围不符，不执行推送。' }
git show --stat --oneline HEAD
git status --short
$commitValidated = $true
```

查看提交摘要、范围与状态后，如决定上传，再单独运行：

```powershell
if (-not $commitValidated) { throw '尚未完成提交后核对。' }
git push origin HEAD:main
if ($LASTEXITCODE -ne 0) { throw '推送未成功；保留本地提交，不强推、不重复提交。' }
git status --short --branch
```

本次仅核实已有远端名称和上游配置，没有网络fetch/push，没有验证未来提交钩子、远端认证或分支保护结果；不在聊天输入远端密码、SMTP授权码或验证码。
