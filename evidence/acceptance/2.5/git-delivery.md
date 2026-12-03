# 故事2.5 Git交付准备

本次只准备。助手未暂存、提交、推送、写入主对象库或改变Git配置。故事2.5已明确接受并done（D-205），累计14条102点，剩6条60点；第二轮已接受4条34点，不开始2.6，不宣布史诗或冲刺结束。

## 基线、范围与统计

PowerShell工作目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。真实HEAD/提交父基线：`a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a`，分支`main`，标题`feat: end own registration and preserve original record`。当前暂存为空，索引SHA-256 `9191ffba65035cccd3b0ebbaf0ea78f62cdc401d1ba8ff6a5c33bd805b2b8b21`。本地已有`origin`及上游`origin/main`；本轮未联网验证远端，不预填推送成功。

[commit-paths.txt](commit-paths.txt)使用UTF-8无BOM、LF，每行一个精确的文件路径，不含目录或通配符。包含19项源码/测试/运行工具、9项当前规格/决策/度量/问题/冲刺文档，以及故事2.5全部开发、首评、修前失败和源码快照、R25-01修复/重测、独立复验、逐批人工反馈、接受收口及本次交付资料。清单内新增文件均逐文件列出，不用整个evidence目录暂存。

| 当前工作区原始字节统计（包含交付元数据自身） | 实际值 |
| --- | --- |
| 文件总数 | 1260 |
| 总大小 | 50693931字节（48.345 MiB） |
| 最大单文件 | `evidence/acceptance/2.5/git-delivery-checks.json`，489126字节 |
| 源码/测试/运行工具 | 19项 |
| 规格/决策/度量/问题/冲刺 | 9项 |
| 开发/修复/人工/接受/交付目录 | 757项 |
| 独立首评及复验目录 | 475项 |

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小、SHA-256、原始Git blob OID、原始空白诊断、换行影响路径、历史及版本核对、精确排除项。本JSON自身不自哈希，避免递归；统计包含它，暂存后/提交后依然逐字节比较它的blob与工作区。其余清单文件（含清单、指南及验证器）全部有摘要。完成准备时JSON的SHA-256另输出到当前聊天，可用于外部核对。修改任一文件或改变交付范围后停止，不混用旧清单。

## 版本、原件与排除项

已实际核对233源码/依赖、3本机构建、15保护文件，与独立round-02及accepted-manifest匹配；1222份去重历史文件和12份当前收口文档指纹一致。R25-01由原评审round-02独立关闭，首轮“需修改”及全部失败/修复/重测保留。首轮材料与评审聊天旧可见记录来源差异继续披露，关闭依据仍为round-02实际独立执行，不回写首轮统计归属。

完整1693行源码差异和410行修复增量仍引用`repair-01/delivery/source.patch`、`source-increment.patch`，原件不改。本次不复制旧故事材料、不生成ZIP、不递归封存；修前`repair-01/before`的6份源码/文档是复现必需原件，不是个人数据库或运行备份。早期“等待接受”材料保留展示时点，最新状态以D-205接受决定及closeout为准。

排除个人配置/凭据、数据库/备份、`.analysis`隔离副本及浏览器资料、依赖/缓存和`frontend/dist`。3项构建只本机核对，不入Git。2.5两轮评审的4份0字节`empty-npm-config/*.npmrc`是空测试配置证据，保留；不会交付个人npm配置。既有`evidence/reviews/2.4/round-01/empty-npm-config/cache/`的4份npm缓存继续本机保留排除（共3410字节，逐项见JSON），不重复询问。工具生成的`__pycache__`也被既有忽略规则排除；忽略配置、缓存、秘密目录只核对边界，不打开内容。

## 换行转换及封存原字节

当前有效`core.autocrlf=true`。已对全部清单路径实际执行Git clean/checkout过滤探针：默认clean改变611项，默认checkout过滤改变205项；单次`-c core.autocrlf=false`下clean改变0项、checkout过滤改变0项。逐路径结果在JSON；最终指南/元数据/准备历史另按最终字节补核，未使用占位稿冒称最终结果。属性检查没有交付路径启用自定义filter或working-tree-encoding。

clean使用不带`-w`的hash-object；checkout过滤只在系统临时对象目录写入探针对象，用cat-file --filters读取，不建任何索引，不执行add/checkout-index，不改主对象库，临时目录结束后清理。这不是Git原六项或独立clone/checkout验收。主索引和主对象目录前后保持；详见JSON的probe_scope。

下面暂存命令以单次配置保留原始字节，不改.gitattributes/全局或仓库配置。不要使用普通`git add .`、`git add -A`、renormalize、批量格式化或whitespace=fix。验证器用Python二进制管道读取`git cat-file --batch`原始blob：暂存后读取stage-0 OID，提交后读取HEAD树OID，逐文件与工作区原字节及保存摘要比较；不经PowerShell文本重定向转码。

将来在另一目录clone/checkout时也须在该次命令设置`-c core.autocrlf=false -c core.eol=lf`，否则工作区换行可能再次改变，即使提交blob正确。本次未clone/checkout，不承诺默认检出仍保留原始字节。

## 空白诊断的准确范围

以下是**当前整次交付相对真实基线**的检查，使用`core.autocrlf=false`、`core.whitespace=cr-at-eol`，包括跟踪修改和每份新增文件；共13组路径/类型，13个文件、504条诊断。行号为清单文件的当前行号，“a—b”含两端；JSON逐条保存未压缩的路径/行号/类型，暂存后必须完全相同，不能扩大为整个目录豁免。

| 文件 | 精确行号集合 | Git诊断类型 | 条数 |
| --- | --- | --- | --- |
| `evidence/acceptance/2.5/delivery/documents.patch` | 20, 23, 25, 1069, 1071, 1073, 1084, 1086, 1088, 1090, 1093, 1096, 1099, 1101, 1104, 1107, 1110, 1112, 1115, 1120, 1122, 1209, 1230, 1364, 1366, 1369 | trailing whitespace. | 26 |
| `evidence/acceptance/2.5/delivery/source.patch` | 27—28, 35—36, 635 | trailing whitespace. | 5 |
| `evidence/acceptance/2.5/frontend-targeted-01.log` | 58, 60, 75, 77, 92, 94, 109, 111 | trailing whitespace. | 8 |
| `evidence/acceptance/2.5/repair-01/before/README.md` | 115—459 | trailing whitespace. | 345 |
| `evidence/acceptance/2.5/repair-01/before/evidence/sprints/sprint-2/progress.md` | 1—40 | trailing whitespace. | 40 |
| `evidence/acceptance/2.5/repair-01/delivery/documents-increment.patch` | 12, 19, 34 | trailing whitespace. | 3 |
| `evidence/acceptance/2.5/repair-01/delivery/documents.patch` | 26, 37, 39, 48, 50, 52, 63, 65, 67, 69, 72, 75, 78, 80, 83, 86, 89, 91, 94, 99, 101, 207, 228, 243 | trailing whitespace. | 24 |
| `evidence/acceptance/2.5/repair-01/delivery/source.patch` | 27—28, 35—36, 657 | trailing whitespace. | 5 |
| `evidence/acceptance/2.5/repair-01/frontend-after-01.log` | 457, 465, 481, 489, 505, 513, 529, 537 | trailing whitespace. | 8 |
| `evidence/acceptance/2.5/repair-01/frontend-after-02.log` | 456, 458, 473, 475 | trailing whitespace. | 4 |
| `evidence/acceptance/2.5/repair-01/new-model-before.log` | 29, 31, 46, 48, 63, 65, 80, 82, 125, 127, 142, 144, 159, 161, 176, 178, 193, 195, 210, 212 | trailing whitespace. | 20 |
| `evidence/acceptance/2.5/repair-01/original-model-before.log` | 27, 29, 44, 46, 61, 63, 78, 80 | trailing whitespace. | 8 |
| `evidence/reviews/2.5/round-01/independent-pending-01.log` | 27, 29, 44, 46, 61, 63, 78, 80 | trailing whitespace. | 8 |

历史混合CR/CRLF、日志尾空白和patch新增文本中的空白上下文前缀均保持原样，不改失败证据消除提示。工作区跟踪差异在默认配置下另有2条诊断，默认与保留字节两组原始输出分别保存在JSON，不混计。LF将转CRLF的提醒属于转换提示，不是上述空白错误。

原开发`git-diff-check-01.log`仅记录当时`sprint-status.yaml`第39、64行两条CR相关trailing whitespace，第二次命令启用cr-at-eol后无空白诊断；它不代表当前接受收口及全部新增历史材料已零警告。当前准确范围以上表/JSON为准。diff --check预期可返回非零，不能将它表述为零警告通过；验证器最终比较精确集合，任何新增/减少均停止。

## 第一批：工作区只读预检

在项目根PowerShell窗口执行，无需应用服务、账号登录或管理员权限；以下命令供A之后使用，本次助手仅实际执行worktree模式。每一步不符就停止，反馈命令和完整报错，不提供凭据。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/2.5/commit-paths.txt' -Encoding UTF8
.venv\Scripts\python.exe evidence/acceptance/2.5/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '版本、范围或原始字节预检失败，停止。' }
```

预期passed，文件数量、大小、基线与上表一致、暂存为空；如有其他变动会停止。原Git六项仍未执行。以下两批的暂存、blob模式、提交和推送本次均**未执行**。

## 第二批：按精确清单暂存并核对blob

```powershell
git --literal-pathspecs -c core.autocrlf=false add --pathspec-from-file=evidence/acceptance/2.5/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.autocrlf=false -c core.quotepath=false diff --cached --name-only
if ($LASTEXITCODE -ne 0) { throw '读取暂存路径失败，停止。' }
git -c core.autocrlf=false diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败，停止。' }
git -c core.autocrlf=false -c core.whitespace=cr-at-eol diff --cached --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) { throw '空白检查命令异常，停止。' }
.venv\Scripts\python.exe evidence/acceptance/2.5/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存范围、blob字节或空白范围不符，禁止提交。' }
```

预期暂存路径恰好等于清单，全部blob逐字节等于封存原件，空白诊断恰好等于上表。检查命令允许原始非零码不等于忽略警告，最后验证器严格逐项比对。若误用了普通add，先停并反馈，不盲目提交或重置索引。

## 第三批：提交、验证后推送

```powershell
.venv\Scripts\python.exe evidence/acceptance/2.5/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前校验失败，停止。' }
git -c core.autocrlf=false commit -m 'feat: update own plan with required delay explanation'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
.venv\Scripts\python.exe evidence/acceptance/2.5/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交父基线、路径、blob或空白范围不符，不推送。' }
git log -1 --oneline
if ($LASTEXITCODE -ne 0) { throw '读取提交失败，停止。' }
git -c core.autocrlf=false status --short
if ($LASTEXITCODE -ne 0) { throw '读取工作区状态失败，停止。' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，保留错误，不强制推送。' }
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '读取提交号失败，停止。' }
```

预期新提交只有一个父版本且等于上述完整基线，提交路径严格等于清单，全部blob保持原始字节。之后仅可能保留已明确排除的2.4缓存未跟踪；其他额外变动会停止。远端拒绝、认证失败或分支变化时保留实际错误，不force、不自动pull；新提交完整号和推送结果只能按A实际输出记录。

## 保留义务

Git六项仍未执行；D22-01 medium/defer/open，固定0006_probe重号未修。此次过滤/交付校验不自动关闭它们。未来服务器修正、停用/启用与更新两序、管理关闭原子链、角色/E1-R4、全系统NFR及完整恢复继续对应故事。R1—R3保持in-progress。实验A继续观察至北京时间2026-12-07 19:56:03，不提前结算、不改X/Y历史。未操作个人数据库、个人凭据、真实邮件或AutoDL，不开始2.6。
