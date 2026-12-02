# 故事2.4 Git交付准备

仅准备材料，助手没有暂存、提交或推送。2.4已由A明确接受并done（D-203），累计13条94点；接受后的完整使用闭环及R1—R3效果检查已完成。R1更清楚、R2减轻准备/重复检查负担、R3“差不多，能够接受”，不记为切换负担减少；三条持续行动保持in-progress，第二轮回顾再次检查。

## 基线与清单

工作目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。真实HEAD/基线为`4c299d5c5f1a3f4710e2971e3ed19a4945df6ece`，main，标题`feat: view shared server plans and current contacts`。索引暂存为空，原SHA256为`2442bc5ef7c3a982409d37590c73a82e92ddbfe24d63b6133ea3fd0ecdfc092c`。未联网核验远端；实际提交/推送由A执行，不预填成功。

[commit-paths.txt](commit-paths.txt)逐行列出精确路径，含15项产品源码/测试/运行工具，故事规格及D22-01跟踪，README、决策、度量/问题和冲刺记录；2.4原开发日志/差异、首评需修改、修前复现/源码快照、修复/重测、原评审独立复验、本人逐批验收/终端原文、正式接受收口、完整闭环与R1—R3真实反馈，以及本次交付工具/指南/指纹。

| 最终清单工作区原始字节（含交付元数据自身） | 数量 |
| --- | --- |
| 文件 | 865 |
| 总大小 | 34354505字节（32.763 MiB） |
| 最大单文件 | `evidence/acceptance/2.4/git-delivery-checks.json`，1207484字节 |
| 分组 | 源码/测试/工具15项；范围文档/状态/度量及故事规格见JSON分类；其余原始证据和交付资料逐文件列明 |
| 版本核对 | 219源码/依赖、3项本机构建、15保护均与独立复验及接受版本匹配 |

[git-delivery-checks.json](git-delivery-checks.json)保存每个文件大小、SHA256及原始Git blob OID、完整空白诊断、换行转换路径和核对结果；只有该JSON自身不自哈希，避免递归。统计包含它，暂存后仍将它逐字节与工作区比较。修改任何清单文件、增加/删除其他范围文件、改变基线都会使校验停止。

个人配置、凭据、数据库、运行备份、`.analysis`隔离副本/浏览器配置、依赖/缓存及`frontend/dist`不提交；3项构建仅本机比指纹。特定排除项是`evidence/reviews/2.4/round-01/empty-npm-config/cache/`下4个npm缓存文件（3份调试缓存日志及1个0字节更新检查标记），准确路径/大小见JSON的excluded。本机原件保留，提交后它们可能仍显示为未跟踪，不能据此误称工作区完全干净。两个0字节`empty-npm-config/*.npmrc`是独立首评使用的空白测试配置证据，不是个人npm配置，予以保留。`repair-01/before`六份修前源码/文档是复现基准证据，予以保留，不是个人数据库或运行备份。没有新ZIP或递归封存。

## 版本及历史证据

接受manifest的219源码/依赖及3构建列表与修复交付完全相同，原评审round-02对应检查均匹配；本次重新比对原字节。822份收口前历史证据本机全部匹配，其中上述4份npm缓存不提交，其余818份保留；开发/评审原始运行日志、失败结果及截图都保留。接受后的当前文档按closeout→反馈01→反馈02实际先后叠加核对，旧manifest保留当时快照，不因旧文档摘要与后续更新不同而伪报源码漂移或回改封存。

R24-01由原评审独立复验关闭，首轮“需修改”、修前失败和所有修复/重测/工具失误记录保持。本次仅交付核对，没有重跑产品测试套件，不冒充新增独立评审。新交付清单本身的只读工作区验证结果见JSON。

## 换行转换与封存字节

当前core.autocrlf=true。对全部清单文件实际运行Git过滤探针：默认clean会改变410项，默认checkout过滤会改变157项；`-c core.autocrlf=false`下clean改变0项、checkout改变0项。准确路径见JSON的line_endings；二进制图片也逐个经过探针。

探针只在系统临时对象目录写入临时Git对象；未建立索引，不执行git add/checkout-index，不写主对象库，不修改仓库/全局配置或.gitattributes。主索引前后摘要一致。该探针不等同Git原六项或真实独立检出测试。

以下命令用单次`-c core.autocrlf=false`保留全部封存原字节。不要批量转换历史文件、renormalize或使用whitespace=fix。暂存后验证器通过Python二进制管道读取每个`git cat-file blob :路径`，逐字节比较工作区及已保存SHA256；不使用PowerShell重定向保存blob，避免转码。提交后同样比较`HEAD:路径`。

## 历史空白提示的准确范围

本表使用`core.autocrlf=false`、`core.whitespace=cr-at-eol`，已实际检查跟踪差异及每份新增文件。共14个文件、1303条诊断；行号为当前交付文件中的行号，“a—b”包含两端。JSON保存未压缩的每条路径/行号/类型，仅允许这份精确范围。

| 文件 | 行号（准确集合） | Git原诊断 | 条数 |
| --- | --- | --- | --- |
| `README.md` | 101—445 | trailing whitespace. | 345 |
| `evidence/acceptance/2.4/closeout-01/documents-increment.patch` | 12, 14, 16, 18—363, 1060—1121, 1184, 1186, 1202—1212, 1230—1293, 1364, 1381, 1401, 1412—1432, 1458, 1460—1677, 1902 | trailing whitespace. | 732 |
| `evidence/acceptance/2.4/delivery/documents.patch` | 19, 21, 104 | trailing whitespace. | 3 |
| `evidence/acceptance/2.4/delivery/source.patch` | 39—40, 48, 456 | trailing whitespace. | 4 |
| `evidence/acceptance/2.4/frontend-01.log` | 371, 373, 388, 390, 405, 407, 422, 424, 439, 441, 456, 458 | trailing whitespace. | 12 |
| `evidence/acceptance/2.4/repair-01/corrected-tests-before.log` | 41, 43, 58, 60, 75, 77, 92, 94, 109, 111, 126, 128, 143, 145, 160, 162, 177, 179, 194, 196, 211, 213, 228, 230 | trailing whitespace. | 24 |
| `evidence/acceptance/2.4/repair-01/delivery/documents-increment.patch` | 15, 17, 22, 24, 33, 40, 48 | trailing whitespace. | 7 |
| `evidence/acceptance/2.4/repair-01/delivery/documents.patch` | 27, 29, 135 | trailing whitespace. | 3 |
| `evidence/acceptance/2.4/repair-01/delivery/source.patch` | 39—40, 48, 456 | trailing whitespace. | 4 |
| `evidence/acceptance/2.4/repair-01/frontend-before.log` | 41, 43, 58, 60, 75, 77, 106, 108, 123, 125, 140, 142, 157, 159, 174, 176, 191, 193, 222, 224, 239, 241, 256, 258 | trailing whitespace. | 24 |
| `evidence/sprints/sprint-2/progress.md` | 1—40 | trailing whitespace. | 40 |
| `evidence/sprints/sprint-2/usage-loop-2.4-feedback-01/documents-increment.patch` | 4—24, 88—104, 158—197 | trailing whitespace. | 78 |
| `evidence/sprints/sprint-2/usage-loop-2.4-feedback-02/documents-increment.patch` | 87, 89, 92, 113, 125, 128, 130, 135, 149, 157, 163 | trailing whitespace. | 11 |
| `evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.md` | 7—22 | trailing whitespace. | 16 |

历史patch作为新增文本时，补丁空白上下文前缀也会触发提示；日志原尾空白、历史额外空行或CR字节均保留，不改失败证据来消除诊断。默认Git配置的跟踪差异另有2279条诊断，原始输出和准确范围也存于JSON，不能与本表混计。LF将转CRLF的提醒属于转换提示，不是同一类空白诊断。

## 第一批：PowerShell工作区预检

当前窗口为Windows PowerShell，目录为项目根；无需管理员、应用运行或账号登录。每一步失败就停止，反馈命令/完整错误文字，不发口令或token。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/2.4/commit-paths.txt' -Encoding UTF8
uv run --frozen python evidence/acceptance/2.4/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '范围、版本或原字节预检失败，停止。' }
```

预期输出passed，文件数/字节数与上表一致。此worktree模式已由助手实际执行；下面暂存、提交、推送和checkout模式尚未执行。

## 第二批：由A按清单暂存并检查blob

```powershell
git --literal-pathspecs -c core.autocrlf=false add --pathspec-from-file=evidence/acceptance/2.4/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.autocrlf=false -c core.quotepath=false diff --cached --name-only
if ($LASTEXITCODE -ne 0) { throw '读取暂存路径失败，停止。' }
git -c core.autocrlf=false diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败，停止。' }
git -c core.autocrlf=false -c core.whitespace=cr-at-eol diff --cached --check
if ($LASTEXITCODE -gt 3) { throw '空白检查命令异常，停止。' }
uv run --frozen python evidence/acceptance/2.4/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '范围、原始blob或空白范围不符，禁止提交。' }
```

预期暂存路径恰好等于清单，全部索引blob等于原字节。diff --check对本表保留诊断会返回非零，不称零警告通过；最终验证器要求诊断逐条恰好相同，新增或减少的路径/行号/类型都会停止。误用普通add时先反馈差异，不盲目提交或重置索引。

## 第三批：由A提交、检查后推送

```powershell
uv run --frozen python evidence/acceptance/2.4/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前检查失败，停止。' }
git -c core.autocrlf=false commit -m 'feat: end own registration and preserve original record'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
uv run --frozen python evidence/acceptance/2.4/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交父版本、路径或blob不符，不推送。' }
git log -1 --oneline
git -c core.autocrlf=false status --short
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，保留错误，不强制推送。' }
git rev-parse HEAD
```

预期提交父版本为上述真实基线、提交路径等于清单、全部提交blob匹配原字节。主目录只可能保留已明确排除的4份npm缓存；其他额外变动均停止。远端拒绝/分支变化/登录失败时反馈原提示，不force、不自动pull，不把推送授权扩展成新故事。新提交完整号及上传结果只以实际输出为准。

可选独立克隆核对需另选不存在的目录，克隆时明确`-c core.autocrlf=false -c core.eol=lf`，在新目录运行同一工具的`--checkout`；该模式跳过未提交的3项构建和缓存标记，不启动业务。当前未克隆或执行checkout，不把过滤探针说成独立检出通过。

## 保留义务

Git原六项仍未执行，D22-01仍medium/defer，固定0006_probe重号尚未适配；本次交付探针及未来暂存blob验证不自动关闭它们。后续需在明确授权下适配并实测原模块。未来真实更新/结束两序、服务器修正/停用启用/完整恢复及角色联动继续各故事接续，不提前通过或开发。实验A至北京时间2026-12-07 19:56:03仍观察，未结算最终返工次数。当前不开始2.5，不操作个人库、个人凭据、真实邮件或AutoDL。
