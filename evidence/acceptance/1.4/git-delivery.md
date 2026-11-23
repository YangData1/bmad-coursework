# 故事1.4 Git交付说明

故事1.4已正式接受并done，计8点，累计已验收业务31点。本次只准备Git输入及命令；助手没有暂存、提交或推送，不开始1.5。

真实HEAD/main及本地origin/main为`289a9a443a31e95a308a2eacaad70b3f2e02b939`；此提交不包含1.4实现。origin已配置为GitHub，本轮未连接远端核对；不编造本次新提交号或上传结果。

最终提交入口为[commit-paths.txt](commit-paths.txt)：**1184个文件，总计27,281,202字节（26.017 MiB）**，含20个已跟踪修改及1164个未跟踪新增。按工作区原字节统计，不是Git打包/压缩后的传输大小。最大单文件为`evidence/reviews/1.4/round-03/input-audit.json`，552,308字节；所有文件低于50 MiB，没有100 MiB单文件阻断。

清单精确等于当前`git diff --name-only HEAD`与`git ls-files --others --exclude-standard`的并集，包含本清单、本文和[git-delivery-checks.json](git-delivery-checks.json)。其中有源码、测试/隔离运行工具、故事规格、README、决策、冲刺、过程CSV、开发/评审/修复/失败/重测/本人检查/接受证据及已有当期派生差异。目录折叠的`git status --short`不能代替逐文件清单。

[接受时完整manifest](../../reviews/1.4/accepted-delivery-01/manifest.json)的1180个输入/派生文件及manifest自身均逐字节复核；本次只新增上述三份Git交付文件。第三轮复验的28个核心文件（backend/frontend/scripts）和接受交付的58个完整源码文件集合保持一致，[完整源码差异](../../reviews/1.4/accepted-delivery-01/source.patch)仍有效，399,963字节且已实际重放。本轮没有修改产品或重跑产品测试，不称为新独立评审。

[首轮需修改](../../reviews/1.4/round-01/report.md)、[第二轮需修改](../../reviews/1.4/round-02/report.md)、[第三轮通过](../../reviews/1.4/round-03/report.md)、原始失败和全部修复/重测保留原字节。原accepted-delivery-01/files.txt是接受时1181文件快照；新增Git交付说明后应以本次commit-paths.txt为准。历史提交材料引用上述基线及原路径，没有复制旧ZIP、重新递归封存、生成新完整补丁或删除原证据。

排除个人instance配置/数据库/备份、.analysis临时库/随机口令/派生助手/浏览器配置、.env、本机凭据、.venv、node_modules、dist、缓存；既有SQL和锁文件未修改。本轮只扫描Git候选路径及内容特征，未读取个人配置、数据库或备份，未发送邮件。模拟测试标识和输入不冒称现实账号。

最终核对见[git-delivery-checks.json](git-delivery-checks.json)：绑定接受manifest与本清单/本文SHA-256，记录数量、总字节、最大文件和排除项。checks自身不自哈希，但在commit-paths中；不构造递归自引用。若此后任何输入变化，应重新核对并另存新轮检查，不沿用旧指纹。

## 1. 在PowerShell只读核对

四个PowerShell代码块已通过语法解析，第一段只读核对已实际运行通过；暂存、提交、推送三段未执行。最初路径错误及修正重测保存在git-delivery-checks.json。

以下命令供A稍后自行执行。本轮未执行任何Git写操作。先打开PowerShell，从第一段开始；有错误时停在该段核对，不继续提交。

```powershell
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath 'D:/UserData/Documents/ChatGPT/软件工程项目'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$OutputEncoding = [Console]::OutputEncoding
$pathsFile = 'evidence/acceptance/1.4/commit-paths.txt'
$proof = Get-Content -LiteralPath 'evidence/acceptance/1.4/git-delivery-checks.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$paths = @(Get-Content -LiteralPath $pathsFile -Encoding UTF8)
if ((git rev-parse HEAD) -ne $proof.baseline_commit) { throw 'HEAD已改变，请重新核对交付基线。' }
if ((git branch --show-current) -ne 'main') { throw '当前分支应为main。' }
$alreadyStaged = @(git diff --cached --name-only)
if ($LASTEXITCODE -ne 0 -or $alreadyStaged.Count -gt 0) { throw '索引应为空；请先核对已有暂存，不要直接继续。' }
$changed = @(git -c core.quotePath=false diff --name-only HEAD)
if ($LASTEXITCODE -ne 0) { throw '读取跟踪差异失败。' }
$newFiles = @(git -c core.quotePath=false ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0) { throw '读取新增文件失败。' }
$currentPaths = @(@($changed) + @($newFiles) | Sort-Object -Unique)
if ($paths.Count -ne $proof.file_count -or $currentPaths.Count -ne $paths.Count) { throw '文件数量变化，请重新核对。' }
if (@(Compare-Object $paths $currentPaths).Count -gt 0) { throw '清单与当前修改/新增集合不一致。' }
$manifestPath = $proof.accepted_manifest.path
if ((Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash -ne $proof.accepted_manifest.sha256) { throw '接受时manifest指纹变化。' }
$acceptedManifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$entries = @($acceptedManifest.files) + @($acceptedManifest.derived) + @($proof.delivery_documents)
foreach ($entry in $entries) {
    $item = Get-Item -LiteralPath $entry.path
    if ($item.Length -ne $entry.bytes -or (Get-FileHash -LiteralPath $entry.path -Algorithm SHA256).Hash -ne $entry.sha256) {
        throw ('文件大小或指纹变化：' + $entry.path)
    }
}
$totalBytes = [long]0
foreach ($path in $paths) {
    $item = Get-Item -LiteralPath $path
    if ($item.Length -ge 50MB) { throw ('单文件达到50 MiB，请核对：' + $path) }
    $totalBytes += $item.Length
}
if ($totalBytes -ne $proof.total_bytes) { throw '总大小已变化，请重新核对。' }
git diff --check
if ($LASTEXITCODE -ne 0) { throw '工作区差异检查未通过。' }
'只读核对通过：{0}个文件，{1}字节。' -f $paths.Count, $totalBytes
```

## 2. 仅按清单暂存并检查

确认第一段通过后，在同一个PowerShell窗口执行。使用逐文件字面路径，不使用`git add .`、`-f`或改写换行/历史的命令。

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/1.4/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，请先核对报错。' }
$stagedPaths = @(git -c core.quotePath=false diff --cached --name-only)
if ($LASTEXITCODE -ne 0) { throw '读取暂存清单失败。' }
if ($stagedPaths.Count -ne $paths.Count) { throw '暂存数量与清单不一致。' }
if (@(Compare-Object $paths $stagedPaths).Count -gt 0) { throw '暂存集合与清单不一致。' }
git diff --cached --stat
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw '暂存差异检查未通过。' }
git diff --exit-code
if ($LASTEXITCODE -ne 0) { throw '暂存后工作区又有修改，请重新核对。' }
$remainingNew = @(git ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0 -or $remainingNew.Count -gt 0) { throw '暂存后仍有新增文件，请核对清单。' }
```

查看统计及暂存集合，确认对应本故事全部源码、测试、历史证据和接受记录。原SQL迁移不在本次改动中；Git提示已有文本LF会规范化为CRLF不等于应修改迁移或Git配置。

## 3. 自行提交，再单独推送

A确认第二段检查和统计符合后才执行提交：

```powershell
git commit -m 'feat: 完成故事1.4管理员申请审核与反馈'
if ($LASTEXITCODE -ne 0) { throw '提交未成功，不继续推送。' }
git log -1 --format='%H %s'
git status --short
```

核对新提交标题及完整提交号后，单独执行推送；不用强制推送：

```powershell
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，请保留报错并核对。' }
git status --short --branch
git log -1 --format='%H %s'
```

本说明中的提交/推送是待执行命令，不是已完成结果。故事done和人工接受继续保持；不因准备或执行Git交付自动开始1.5。
