# 故事1.5 Git交付说明

故事1.5已由A明确接受，规格和原生状态done，本故事3点、累计已验收业务34点。助手本轮只准备交付材料，**没有暂存、提交或推送，不开始下一故事；1.7/2.1继续冻结。**

真实基线/当前HEAD/main为`1b308e229b64fdb455021b406a01905947ecf6f4`；该提交包含已接受1.4，1.5仍全部在未提交工作区。本地缓存的origin/main也指向该提交，origin配置为`https://github.com/YangData1/bmad-coursework.git`。本轮没有连接远端，因此该缓存不证明远端当前状态，也没有新的提交号或上传结果。

## 交付清单与大小

[commit-paths.txt](commit-paths.txt)为UTF-8、一行一个仓库相对文件路径，精确等于当前`git diff --name-only HEAD`和`git ls-files --others --exclude-standard`的并集，含本清单、本文及核对JSON。

| 项目 | 实际值 |
| --- | ---: |
| 文件总数 | 398 |
| 已跟踪修改 | 13 |
| 未跟踪新增 | 385 |
| 工作区文件总字节 | 7,918,130 |
| 总大小（MiB，按1024²） | 7.551 |
| 最大单文件字节 | 223,616 |
| 最大单文件 | `decision-log.md` |

按工作区原字节计算，不是Git压缩后上传大小；所有单文件均小于50 MiB，没有100 MiB单文件阻断。最大文件数值包含decision-log的完整文件大小，不仅是其新增行。

范围包括产品/测试/隔离工具及独立评审探针、故事规格、README、决策/冲刺/CSV、开发失败与修复重测、独立评审、本人九项检查及接受收口。目录折叠的`git status --short`不能代替逐文件清单。

[接受时manifest](accepted-manifest.json)对应原395个文件，本轮逐文件大小/摘要核对一致；本次仅新增三份Git交付文档。16份已评审源码与接受时原字节一致，[原完整源码差异](../../reviews/1.5/delivery-01/source.patch)仍有效，SHA-256为`b69b84506c61271c489da64d6363d788d50e84678fb588a83fd2d32fe01db43f`。独立评审新增的[探针](../../reviews/1.5/round-01/probe_lookup.py)单独纳入清单，不冒充原补丁的一部分。

开发失败/重测、首轮独立通过（0待修改）、本人反馈/明确接受等原件完整保留。没有复制旧故事文件，没有生成新ZIP、完整补丁或递归封存，也没有删除历史证据。原accepted-files.txt和旧manifest保留各自时点；新增这三份文件后的提交范围以本commit-paths.txt为准。

## 排除与验证边界

排除个人instance配置/数据库/备份、.analysis临时库/测试口令/派生助手/浏览器配置、.env及本机个人配置、.venv、node_modules、dist和缓存。候选路径检查与文本凭据模式扫描未发现匹配；扫描只读Git交付候选，不读取个人配置、数据库或备份。已有SQL迁移、依赖锁、AGENTS及规则主文未改，不改Git全局配置或迁移换行。

当前done/34点、冻结1.7/2.1、已接受源码及原证据保持。本轮没有重新运行产品测试、收发真实邮件或操作业务库，交付核对不是新独立评审。

[git-delivery-checks.json](git-delivery-checks.json)绑定接受时manifest与两份交付文本的SHA-256，记录数量、总字节、最大文件及排除项。JSON自身不自哈希，但在清单和总大小内；不构造递归哈希。此后任一候选变更，应重新核对，不能继续用旧摘要提交。

## 1. 稍后在PowerShell只读核对

四段PowerShell已通过语法解析，第一段只读核对已实际运行通过；其余三段未执行。 下列命令供A以后自行决定执行；助手本轮不执行后三段。先打开PowerShell运行第一段。有错误即停在当前段核对，不继续后续操作。

```powershell
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath 'D:/UserData/Documents/ChatGPT/软件工程项目'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$s15PathsFile = 'evidence/acceptance/1.5/commit-paths.txt'
$s15Proof = Get-Content -LiteralPath 'evidence/acceptance/1.5/git-delivery-checks.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$s15Paths = @(Get-Content -LiteralPath $s15PathsFile -Encoding UTF8)
if ((git rev-parse HEAD) -ne $s15Proof.baseline_commit) { throw 'HEAD已变化，请重新核对交付基线。' }
if ((git branch --show-current) -ne 'main') { throw '当前分支应为main。' }
$s15Staged = @(git diff --cached --name-only)
if ($LASTEXITCODE -ne 0 -or $s15Staged.Count -gt 0) { throw '索引应为空；已有暂存内容时请先核对。' }
$s15Changed = @(git -c core.quotePath=false diff --name-only HEAD)
if ($LASTEXITCODE -ne 0) { throw '读取跟踪差异失败。' }
$s15New = @(git -c core.quotePath=false ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0) { throw '读取新增文件失败。' }
$s15Current = @(@($s15Changed) + @($s15New) | Sort-Object -Unique)
if ($s15Paths.Count -ne $s15Proof.file_count -or $s15Current.Count -ne $s15Paths.Count) { throw '文件数量变化，请重新核对。' }
if (@(Compare-Object $s15Paths $s15Current).Count -gt 0) { throw '清单与当前修改/新增集合不一致。' }
$s15Accepted = Get-Content -LiteralPath $s15Proof.accepted_manifest.path -Raw -Encoding UTF8 | ConvertFrom-Json
$s15Entries = @($s15Accepted.files) + @($s15Accepted.derived) + @($s15Proof.accepted_manifest) + @($s15Proof.delivery_documents)
foreach ($s15Entry in $s15Entries) {
    $s15Item = Get-Item -LiteralPath $s15Entry.path
    if ($s15Item.Length -ne $s15Entry.bytes -or (Get-FileHash -LiteralPath $s15Entry.path -Algorithm SHA256).Hash -ne $s15Entry.sha256) {
        throw ('文件大小或指纹变化：' + $s15Entry.path)
    }
}
$s15TotalBytes = [long]0
foreach ($s15Path in $s15Paths) {
    $s15Item = Get-Item -LiteralPath $s15Path
    if ($s15Item.Length -ge 50MB) { throw ('单文件达到50 MiB，请核对：' + $s15Path) }
    $s15TotalBytes += $s15Item.Length
}
if ($s15TotalBytes -ne $s15Proof.total_bytes) { throw '总大小变化，请重新核对。' }
git diff --check
if ($LASTEXITCODE -ne 0) { throw '工作区差异检查未通过。' }
'只读核对通过：{0}个文件，{1}字节。' -f $s15Paths.Count, $s15TotalBytes
```

## 2. 仅按清单暂存并检查（待A自行执行）

第一段通过后，在同一个PowerShell窗口执行。只使用逐文件字面路径，不用`git add .`、`-f`或改写历史/全局配置。

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/1.5/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，请核对报错。' }
$s15StagedPaths = @(git -c core.quotePath=false diff --cached --name-only)
if ($LASTEXITCODE -ne 0) { throw '读取暂存清单失败。' }
if ($s15StagedPaths.Count -ne $s15Paths.Count -or @(Compare-Object $s15Paths $s15StagedPaths).Count -gt 0) { throw '暂存集合与清单不一致。' }
git diff --cached --stat
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw '暂存差异检查未通过。' }
git diff --exit-code
if ($LASTEXITCODE -ne 0) { throw '暂存后工作区又有修改，请重新核对。' }
$s15RemainingNew = @(git ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0 -or $s15RemainingNew.Count -gt 0) { throw '仍有未跟踪文件，请核对清单。' }
```

核对暂存统计对应本故事源码、测试、完整历史证据及接受收口。Git关于文本LF/CRLF的提示不要求修改既有迁移或执行renormalize。

## 3. 提交（待A自行执行）

确认第二段范围和检查符合后，才执行：

```powershell
git commit -m 'feat: complete and accept story 1.5 platform account lookup'
if ($LASTEXITCODE -ne 0) { throw '提交未成功，不继续推送。' }
git log -1 --format='%H %s'
git status --short
```

## 4. 核对新提交后单独推送（待A自行执行）

看到正确标题/完整提交号且工作区干净后，再单独执行。远端拒绝时保留错误核对，不自动强制推送或重写历史。

```powershell
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，请保留报错并核对，不使用强制推送。' }
git status --short --branch
git log -1 --format='%H %s'
```

上述提交/推送是待执行指导，不是已完成结果。Git交付不自动授权故事1.6或任何下一故事；1.7/2.1继续冻结。
