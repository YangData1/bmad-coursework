# 故事1.6 Git交付说明

故事1.6已由A明确接受，规格及原生状态done，本故事8点、累计已验收业务42点。本轮仅准备Git交付，**没有暂存、提交或推送，不开始其他故事；1.7/2.1继续冻结。**

真实基线及当前HEAD/main为`76cf4af5427a282fb740bb420bf9099ba765e293`。当前本地缓存的origin/main也指向此提交，main跟踪origin/main；本轮未连接远端，缓存不证明远端此刻状态。1.6全部为未提交工作区，没有新提交号或上传结果。

## 清单、大小和范围

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM，一行一个仓库相对文件路径，准确等于当前已跟踪差异和未跟踪新增文件的并集，包含本文、清单及核对JSON。清单逐文件列出，不用目录折叠的git status推算数量。

| 项目 | 核对结果 |
| --- | ---: |
| 文件总数 | 438 |
| 已跟踪修改 | 18 |
| 未跟踪新增 | 420 |
| 工作区文件总字节 | 8,911,119 |
| 总大小（MiB，按1024²） | 8.498 |
| 最大单文件字节 | 228,926 |
| 最大单文件 | `decision-log.md` |

按工作区文件原字节计算，包含完整文件而非仅新增行；不是Git对象压缩后或网络传输大小。所有单文件小于50 MiB。详细结果保存在[git-delivery-checks.json](git-delivery-checks.json)。

包含23份已评审源码/测试/运行工具，以及README、执行规格、决策D-157—D-159、冲刺/准备跟踪、CSV、全部本故事开发失败/修复/重测、独立评审探针及证据、14项本人反馈和接受收口。本轮只新增三份Git交付文件；原接受manifest的434份输入及manifest自身均保持原字节，共435份原有候选文件。

23份送审源码同时与已评审及已接受指纹一致；9份规则/锁/迁移保护文件保持。完整含新增源码差异继续引用[原source.patch](../../reviews/1.6/delivery-01/source.patch)及[manifest](../../reviews/1.6/delivery-01/manifest.json)。补丁87634字节，SHA-256为`393b8c0ec0cccb54daec9223ed77a249e0e6fcb229583e355868a8bbb62c919d`。本轮不重跑产品测试、不生成重复补丁/ZIP/大归档、不复制旧故事材料，不改原失败或评审结论。

## 排除和指纹边界

候选路径排除.analysis、个人instance、.env及个人配置、口令/凭据文件、数据库/备份、浏览器配置、依赖、缓存和frontend/dist构建产物。只扫描候选文本的凭据模式，不读取个人数据库、配置或凭据；未发现匹配值。测试脚本中生成/读取本轮虚构口令的代码属于源码，实际口令文件和隔离库不在清单内。候选截图来自已留证的虚构环境，不新增个人截图。

核对JSON绑定[接受时manifest](accepted-manifest.json)、清单及本文的SHA-256。原accepted-files.txt/accepted-manifest.json和各历史manifest保留其当时范围，当前提交范围以commit-paths.txt为准。核对JSON自身不自哈希，但计入文件数量和总大小，不构造递归哈希。后续任一候选文件改变，都须重新核对清单/摘要，不能套用旧核对结果。

新文件空白检查已在无暂存的情况下按Git规则核对。以下3份原始证据有已确认的行尾空白，接受时指纹一致，保留原件；后面的空白检查仅排除这3个精确路径，其他文件继续检查：

- `evidence/acceptance/1.6/backend-revocation-01.log`：第93行，失败堆栈原始输出。
- `evidence/acceptance/1.6/frontend-02.log`：第177、180行，原始测试输出。
- `evidence/reviews/1.6/delivery-01/source.patch`：第19、36行，补丁上下文原始空白。

仅剩Git文本LF/CRLF提示时无需改迁移、全局配置或执行renormalize。原始证据空白例外有明确范围，不代表忽略源码错误。

## 1. 在PowerShell执行只读核对

以下四块命令供A以后自行决定执行。助手本轮仅运行第一块；其余块只做语法解析。请复制代码块直接粘贴到PowerShell，不需要运行.ps1文件或修改执行策略。四块在同一窗口按顺序执行；任一报错先保留报错，停止后续操作。

```powershell
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath 'D:/UserData/Documents/ChatGPT/软件工程项目'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$s16Proof = Get-Content -LiteralPath 'evidence/acceptance/1.6/git-delivery-checks.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$s16Paths = @(Get-Content -LiteralPath 'evidence/acceptance/1.6/commit-paths.txt' -Encoding UTF8)
if ((git rev-parse HEAD) -ne $s16Proof.baseline_commit) { throw 'HEAD已变化，请重新核对交付基线。' }
if ($LASTEXITCODE -ne 0) { throw '读取HEAD失败。' }
if ((git branch --show-current) -ne 'main') { throw '当前分支应为main。' }
$s16Staged = @(git diff --cached --name-only)
if ($LASTEXITCODE -ne 0 -or $s16Staged.Count -gt 0) { throw '索引应为空；已有暂存内容时请先核对。' }
$s16Changed = @(git -c core.quotePath=false diff --name-only HEAD)
if ($LASTEXITCODE -ne 0) { throw '读取已跟踪差异失败。' }
$s16New = @(git -c core.quotePath=false ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0) { throw '读取新增文件失败。' }
$s16Current = @(@($s16Changed) + @($s16New) | Sort-Object -Unique)
if ($s16Paths.Count -ne $s16Proof.file_count -or $s16Current.Count -ne $s16Paths.Count) { throw '文件数量变化，请重新核对。' }
if (@(Compare-Object $s16Paths $s16Current).Count -gt 0) { throw '当前修改/新增集合与交付清单不一致。' }
$s16Accepted = Get-Content -LiteralPath $s16Proof.accepted_manifest.path -Raw -Encoding UTF8 | ConvertFrom-Json
$s16Entries = @($s16Accepted.files) + @($s16Proof.accepted_manifest) + @($s16Proof.delivery_documents) + @($s16Accepted.protected_files)
foreach ($s16Entry in $s16Entries) {
    $s16Item = Get-Item -LiteralPath $s16Entry.path
    if ($s16Item.Length -ne $s16Entry.bytes -or (Get-FileHash -LiteralPath $s16Entry.path -Algorithm SHA256).Hash -ne $s16Entry.sha256) {
        throw ('文件大小或指纹变化：' + $s16Entry.path)
    }
}
$s16TotalBytes = [long]0
foreach ($s16Path in $s16Paths) {
    $s16Item = Get-Item -LiteralPath $s16Path
    if ($s16Item.PSIsContainer -or $s16Item.Length -ge 50MB) { throw ('不是普通文件或大小达到50 MiB：' + $s16Path) }
    $s16TotalBytes += $s16Item.Length
}
if ($s16TotalBytes -ne $s16Proof.total_bytes) { throw '文件总大小变化，请重新核对。' }
git diff --check
if ($LASTEXITCODE -ne 0) { throw '已跟踪工作区差异检查未通过。' }
'只读核对通过：{0}个文件，{1}字节。' -f $s16Paths.Count, $s16TotalBytes
```

## 2. 只按清单暂存，并检查（待A自行执行）

第一块通过后，在同一窗口执行。使用逐文件字面路径，不用git add .或强制加入被忽略文件。下面的暂存命令不会选择个人目录。

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/1.6/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存未成功，请核对报错。' }
$s16StagedPaths = @(git -c core.quotePath=false diff --cached --name-only)
if ($LASTEXITCODE -ne 0) { throw '读取暂存清单失败。' }
if ($s16StagedPaths.Count -ne $s16Paths.Count -or @(Compare-Object $s16Paths $s16StagedPaths).Count -gt 0) { throw '暂存集合与交付清单不一致。' }
git diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败。' }
git diff --cached --check -- . ':(exclude)evidence/acceptance/1.6/backend-revocation-01.log' ':(exclude)evidence/acceptance/1.6/frontend-02.log' ':(exclude)evidence/reviews/1.6/delivery-01/source.patch'
if ($LASTEXITCODE -ne 0) { throw '暂存空白检查未通过；只允许文中列明的三份原始证据例外。' }
git diff --exit-code
if ($LASTEXITCODE -ne 0) { throw '暂存后工作区又有修改，请重新核对。' }
$s16RemainingNew = @(git ls-files --others --exclude-standard)
if ($LASTEXITCODE -ne 0 -or $s16RemainingNew.Count -gt 0) { throw '仍有未跟踪文件，请核对清单。' }
```

核对暂存统计对应源码、测试、开发/评审历史及14项本人验收和接受收口。有需要时用git diff --cached查看具体差异；文件范围或源码与核对结果不同就先停下。

## 3. 提交（待A自行执行）

确认上一块检查和暂存范围符合后，才执行：

```powershell
git commit -m 'feat: complete and accept story 1.6 membership revocation'
if ($LASTEXITCODE -ne 0) { throw '提交未成功，不继续推送。' }
if ((git rev-parse 'HEAD^') -ne $s16Proof.baseline_commit) { throw '新提交的父提交与交付基线不一致，请核对。' }
$s16CommittedPaths = @(git -c core.quotePath=false diff-tree --no-commit-id --name-only -r HEAD)
if ($LASTEXITCODE -ne 0 -or $s16CommittedPaths.Count -ne $s16Paths.Count -or @(Compare-Object $s16Paths $s16CommittedPaths).Count -gt 0) { throw '新提交文件集合与交付清单不一致。' }
$s16AfterCommit = @(git status --porcelain)
if ($LASTEXITCODE -ne 0 -or $s16AfterCommit.Count -gt 0) { throw '提交后工作区不干净，请核对后再推送。' }
git log -1 --format='%H %s'
```

## 4. 核对远端后单独推送（待A自行执行）

确认显示正确提交标题、完整提交号和干净工作区后，再单独执行。此处fetch才访问远端；认证由Git本机正常处理，不把口令/令牌粘贴到聊天。远端前进或推送被拒绝时保留报错核对，不自动合并、变基或强制推送。

```powershell
if ((git branch --show-current) -ne 'main') { throw '当前分支不是main。' }
git fetch origin
if ($LASTEXITCODE -ne 0) { throw '读取远端失败，不继续推送。' }
if ((git rev-parse refs/remotes/origin/main) -ne $s16Proof.baseline_commit) { throw '远端main已变化，请核对后再决定处理方式。' }
if ((git rev-parse 'HEAD^') -ne $s16Proof.baseline_commit) { throw '本地新提交父节点已变化，请核对。' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，请保留报错核对，不使用强制推送。' }
git status --short --branch
git log -1 --format='%H %s'
```

上述暂存、提交、推送都是待执行指导。本轮仅准备材料并核对；故事仍done/累计42点，1.7/2.1继续冻结。登记/找回/真实角色联动和完整NFR矩阵继续按对应故事验证，不因Git交付开始下一故事。
