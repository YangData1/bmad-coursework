# 故事3.3 Git交付准备

故事已按D-220正式接受、原生/规格done，18/18人工检查、累计20条162点；本轮仅准备交付，尚未暂存、提交、推送。真实基线为`f67f00e97d501a09cc03d481ede99f36df998a75`，分支`main`，基线标题`feat: demote administrators while retaining member access`。本地origin/main不是远端实时确认；本轮未访问远端。

精确路径见[commit-paths.txt](commit-paths.txt)，指纹见[git-delivery-manifest.json](git-delivery-manifest.json)，已执行核对见[git-delivery-audit.json](git-delivery-audit.json)。清单含源码/测试/工具26份、当前规格/README/决策/冲刺等6份、完整3.3开发和独立评审原件、六批18项人工反馈及接受收口、度量汇总与本次准备文件。仅新增度量3.3一行，旧19行及BOM原字节保持；缺测会话/消息/PC/ADR/返工观察/个人投入等待不填0。未修改产品、规则、已评审原件或历史接受记录。

## 数量和排除

清单共 **732** 个文件，原始文件总大小 **20991099 字节**（不等于Git压缩传输量），最大文件为`evidence/reviews/3.3/round-01/backend-full-independent.utf8.log`（**385284 字节**）。其中已跟踪修改16、新增716；完整文件逐项size/SHA-256/raw blob OID在manifest。构建虽不交付，已核对本地3份构建仍匹配接受版本。

仅按路径清单暂存。个人配置/凭据、`.analysis/`虚构副本、数据库/备份、依赖、缓存及`frontend/dist/`构建不纳入；独立评审目录的1份`__pycache__/audit.cpython-314.pyc`也排除。既有17份本地原日志/缓存不删除、不交付：2.7的backend-target-01.log及2.4 round-01、2.6 round-01/02的empty-npm-config/cache。确切路径和保护哈希见audit。保留其他原始运行日志、修前截图、失败/修正/重测、原GBK日志及UTF-8转换副本，不生成ZIP或再次封存。

## 换行与空白提示

本机`core.autocrlf=true`。默认clean处理会使 **418** 份文件的blob与当前原字节不同；详见audit逐项记录。当前清单无生效的text/eol/filter/working-tree-encoding/ident属性。以下暂存命令对单次调用设置`core.autocrlf=false`和`core.safecrlf=true`，不修改全局/仓库配置、规则或.gitattributes；只在已核对属性及筛选条件仍成立时使用。已用无写入的hash-object实际验证该设置下全部清单文件得到原始blob OID。未来若改属性/工具或文件，须重做核对。

当前已跟踪增量`git -c core.autocrlf=false diff --check`实际退出0。完整加入新文件时，Git原始空白规则会报告 **421份文件、67928处提示**：其中420份是历史证据，另外1份是已评审/接受的`frontend/tests/helpers/head-transfer.js`第22行末尾空白行提示。[精确路径/行号/分类](git-delivery-whitespace.json)列出全部范围：67,875处仅CR行尾、51处patch单空格上下文标记、1处原失败日志中的其他空白和上述1处测试辅助文件末尾空白行。均保留已评审原字节。F33-04当时修改YAML行引起的提示和修正证据保留；当前已跟踪增量不再有该问题。不得将默认只检查已跟踪差异的退出0误称“所有新增文件无空白提示”。

暂存后先用原始规则显示提示，保存返回码；随后仅在当前命令临时设置`core.whitespace=cr-at-eol,-blank-at-eof`检查源码/测试/工具增量。这只让Git正确识别CR行尾并跳过历史末尾空行规则，不改字节，也不是Git原六项测试。证据原件的提示按上述逐项清单核对，不批量格式化。

## PowerShell：第一批，预检与保留原字节暂存（由A执行）

窗口：本项目PowerShell；无账号角色要求，应用无需启动。每段遇到非零/指纹/路径差异立即停止并反馈命令、返回码、差异路径，不继续提交。下列命令尚未实际执行暂存。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
$deliveryRoot = 'evidence/acceptance/3.3'
$deliveryList = "$deliveryRoot/commit-paths.txt"
$deliveryVerifier = "$deliveryRoot/verify-git-delivery.py"
$deliveryPython = '.\.venv\Scripts\python.exe'
& $deliveryPython $deliveryVerifier worktree
if ($LASTEXITCODE -ne 0) { throw '交付预检失败；停止' }
$deliveryManifestHash = (Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash
$deliveryAuditHash = (Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-audit.json" -Algorithm SHA256).Hash
git --literal-pathspecs -c core.autocrlf=false -c core.safecrlf=true add --pathspec-from-file=$deliveryList
if ($LASTEXITCODE -ne 0) { throw '暂存失败；停止并反馈，不自动重试' }
```

预期：预检passed=true、暂存返回0；只出现清单路径，排除项仍在本机。不要用`git add .`、`git add -A`或`git commit -a`替换精确清单。

## PowerShell：第二批，检查暂存与提交（由A执行）

沿用同一PowerShell变量。blob核对通过后再阅读暂存差异并决定执行commit；不省略人工查看。

```powershell
if ((Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash -ne $deliveryManifestHash) { throw 'manifest变化；停止' }
if ((Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-audit.json" -Algorithm SHA256).Hash -ne $deliveryAuditHash) { throw 'audit变化；停止' }
& $deliveryPython $deliveryVerifier index
if ($LASTEXITCODE -ne 0) { throw '暂存blob或路径不符；停止' }
git -c core.quotePath=false diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw 'stat失败' }
git -c core.quotePath=false diff --cached --name-status
if ($LASTEXITCODE -ne 0) { throw 'name-status失败' }
git -c core.quotePath=false diff --cached --check | Select-Object -First 20 -Wait
$deliveryRawWhitespaceExit = $LASTEXITCODE
Write-Host "原始空白检查退出码：$deliveryRawWhitespaceExit；窗口只展示前20行，完整范围按git-delivery-whitespace.json核对"
git -c core.whitespace=cr-at-eol,-blank-at-eof diff --cached --check -- backend frontend/src frontend/tests scripts
if ($LASTEXITCODE -ne 0) { throw '当前源码/测试/工具空白检查失败；停止' }
git diff --cached -- README.md _bmad-output/implementation-artifacts/spec-3-3-transfer-head.md _bmad-output/implementation-artifacts/sprint-status.yaml decision-log.md evidence/metrics.csv evidence/sprints/sprint-2/progress.md backend frontend/src frontend/tests scripts
if ($LASTEXITCODE -ne 0) { throw '差异查看失败' }
```

原始空白提示应只落在保存的历史范围；出现额外路径/行号、原件blob变化、排除项被暂存时停止反馈。查看完成后，A再执行：

```powershell
git commit -m 'feat: transfer sole head administrator duties to an active administrator'
if ($LASTEXITCODE -ne 0) { throw '提交失败；保留现场' }
& $deliveryPython $deliveryVerifier commit --ref HEAD
if ($LASTEXITCODE -ne 0) { throw '提交后blob/父提交/路径不符；不要推送' }
git log -1 --format=fuller
git -c core.quotePath=false status --short --untracked-files=all
```

预期：新提交是上述真实基线的单父直接后继；提交路径恰等于清单；每个暂存/提交blob均与工作区原始二进制内容相等，且manifest所列SHA-256相同；318份已接受源码（包括未改依赖）的blob也匹配。仅manifest自身无法自含哈希，由本PowerShell会话锁定其哈希，并逐字节比较它的index/commit blob。生成audit/manifest的交叉自引用已避免。提交后允许且应保留既有17份本地排除项。后续验证输出可留在当前窗口或`.analysis/`，不要反写已提交清单制造新提交。

## PowerShell：第三批，提交校验后推送（由A执行）

```powershell
& $deliveryPython $deliveryVerifier commit --ref HEAD
if ($LASTEXITCODE -ne 0) { throw '推送前blob核对失败' }
git push origin HEAD:refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '推送失败；不要force，保留原输出' }
$deliveryRemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '远端读取失败' }
Write-Output $deliveryRemoteLine
$deliveryRemoteHead = ($deliveryRemoteLine -split '\s+')[0]
$deliveryLocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $deliveryRemoteHead -ne $deliveryLocalHead) { throw '远端main与本地HEAD不同；保留现场' }
```

预期：普通快进推送成功，远端main哈希等于本地新HEAD。远端已前进时正常拒绝；不得自动force/重置/重写历史。本轮没有执行网络验证或推送。远端哈希确认不等于完整Git检出测试；以后干净检出需在新目录使用`git clone --config core.autocrlf=false`后再按manifest核对，运行/迁移门禁仍沿D22-01，不在本轮代执行。

## 证据口径及剩余事项

开发后端390实际通过、1099仅收集；独立评审后端1099实际通过（包含开发390子集及另外709），不相加、不改旧报告。独立后端pytest退出0，外层读取GBK日志解码失败退出1；原GBK、UTF-8副本、JUnit、元数据及后续结论一并交付。18项人工与精确并发/晚响应/回滚技术证据分别保留。

Git原六项未执行；本次hash-object/cat-file/路径检查不充当它们。D22-01 medium/defer/open，O26-01 open/root-cause-unknown、R1—R3 in-progress、全系统FR/NFR/最新head完整备份恢复/干净复现、现实参与及教师门禁继续待验。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。故事全部接受不代表全系统通过，不自动关闭史诗、冲刺或项目。
