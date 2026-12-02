# 故事2.3 Git交付准备

仅准备材料，助手未暂存、提交、推送。2.3已明确接受并done，累计12条86点；Git原六项未执行，D22-01仍medium/defer。实验A至北京时间2026-12-07T19:56:03仍在观察、未结算，不因上传关闭；不开始2.4。

## 基线与精确范围

工作目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。真实HEAD/故事基线：`dbc6d5b4e0498a600113b1c04c5bdac232155707`，分支main；索引初始暂存为空。未联网核验远端、不编造上传结果；下面由A自行向已配置origin的main推送。

[commit-paths.txt](commit-paths.txt)含本故事全部准确新增/修改路径：16项源码/测试/工具、正式实施与状态/README/决定/度量/冲刺记录、AC/NFR原始日志和结构化记录、独立评审、15项人工检查及M05/M09差异补核、接受及CSV BOM工具失败/接续、完整源码差异/新增全文和交付资料。本次没有新增迁移。失败、损坏编码首日志、修正和重测原件保留，不因空白诊断或编码损坏重写历史。

个人配置/凭据、instance数据库及运行备份、.analysis隔离库/口令/浏览器配置、缓存/依赖、frontend/dist构建产物均不入清单。没有ZIP、归档套归档或复制旧故事证据。构建3文件仅本机比指纹，不提交。

| 最终清单的工作区原字节，含交付元数据自身 | 数量 |
| --- | --- |
| 文件 | 372 |
| 总大小 | 13200500字节（12.589 MiB） |
| 最大单文件 | `decision-log.md`，304699字节 |
| 已评审/已接受版本 | 210源码、3本机构建、14保护文件均匹配；原332项历史证据保持 |

[git-delivery-checks.json](git-delivery-checks.json)记录每个文件原字节SHA-256、大小、原始Git blob OID及实际过滤结果。只有该JSON自身不自哈希以免递归；大小统计包含它，暂存后对它也逐字节比较。清单/指南/工具均有指纹，任何后改/新增/删除/基线变化会使校验停止。不要把旧delivery的文档指纹当接受后新文档指纹；源码/构建及其历史材料仍按原封存逐一核对。

## 换行与封存指纹

当前core.autocrlf=true。对全部清单文件实际使用Git clean/smudge过滤探针（包括二进制）：默认clean会改变174项、默认checkout过滤会改变72项；逐项路径见JSON。`-c core.autocrlf=false`下clean与smudge均保持全部原字节。探针仅向系统临时对象目录写对象，不建立临时/主仓库索引，不执行git add/checkout-index，不算原Git六项通过；前后主索引SHA-256不变。

因此以下暂存和字节比较均使用单条命令的`-c core.autocrlf=false`。不修改.gitattributes、仓库/全局Git配置或历史文件，不批量转LF/CRLF、不renormalize。暂存后用Python二进制管道运行`git cat-file blob :路径`逐个比对工作区原始字节和封存指纹，避免PowerShell重定向转码；错误暂存导致的换行变化会被拒绝。

## 历史空白提示的准确范围

以`core.autocrlf=false`、`core.whitespace=cr-at-eol`读取实际改动：已跟踪差异和每份新增文本均实际运行Git检查。共6个文件、39条诊断，准确范围如下；二进制图片按原字节核对，未伪装成文本检查。

| 文件 | 行号 | Git原诊断 |
| --- | --- | --- |
| `evidence/acceptance/2.3/closeout-01/documents-from-story-baseline.patch` | 31, 33, 122, 193, 197, 199, 205, 211, 213, 218, 219 | trailing whitespace. |
| `evidence/acceptance/2.3/delivery/documents.patch` | 25, 27, 110 | trailing whitespace. |
| `evidence/acceptance/2.3/delivery/source.patch` | 6, 7, 28, 29, 50, 51, 464, 536, 720, 738 | trailing whitespace. |
| `evidence/acceptance/2.3/frontend-01.log` | 356, 373 | trailing whitespace. |
| `evidence/reviews/2.3/round-01/documents.patch` | 25, 27, 110 | trailing whitespace. |
| `evidence/reviews/2.3/round-01/source.patch` | 6, 7, 28, 29, 50, 51, 464, 536, 720, 738 | trailing whitespace. |

补丁作为新增文件时，其中的空白上下文前缀也会被Git提示。日志诊断尾空白按上表原样保留。普通默认`git diff --check`另报`sprint-status.yaml`第39、62行的行尾CR，共2条；其实际输出另记JSON的default_tracked_diagnostics，不与上表重复相加。LF将转CRLF的提示是换行转换提醒，与空白诊断不同。

不要用`--whitespace=fix`、改动历史证据或全局关闭检查消除提示。暂存后验证器要求空白诊断恰好等于上表；出现额外路径/行号/类型立即停止，不扩大历史例外。

## 第一批：PowerShell只读核对

打开Windows PowerShell，无需管理员。下面每条按顺序运行；任一步失败停下，不直接继续。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/2.3/commit-paths.txt' -Encoding UTF8
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '清单/版本/原字节预检失败，停止。' }
```

预期最后输出passed，文件数/大小与上表相符。此只读工作区模式已由助手实际执行，结果保存JSON；以下暂存/提交/推送/独立检出均尚未执行，不提前记通过。

## 第二批：由A按清单暂存并校验原始blob

```powershell
git --literal-pathspecs -c core.autocrlf=false add --pathspec-from-file=evidence/acceptance/2.3/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.autocrlf=false -c core.quotepath=false diff --cached --name-only
if ($LASTEXITCODE -ne 0) { throw '读取暂存路径失败，停止。' }
git -c core.autocrlf=false diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败，停止。' }
git -c core.autocrlf=false -c core.whitespace=cr-at-eol diff --cached --check
if ($LASTEXITCODE -gt 3) { throw '空白检查命令异常，停止。' }
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存范围/原始blob字节/空白范围不符，禁止提交。' }
```

`diff --check`会对上表保留诊断返回非零；不能把它说成零警告通过。最终验证器仍严格核对所有路径、每个索引blob原始字节、工作区封存SHA-256及上表精确范围，其他错误同样停止。若误用普通add，不盲目提交或重置索引，先反馈差异。

## 第三批：由A提交、核对，再推送

```powershell
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前校验失败，停止。' }
git -c core.autocrlf=false commit -m 'feat: view shared server plans and current contacts'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交字节/父版本/路径核对失败，不推送。' }
git log -1 --oneline
git -c core.autocrlf=false status --short
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，保留原提示；不要强制推送。' }
git rev-parse HEAD
```

提交后应干净，HEAD父版本为本故事基线、当前提交路径恰等于清单、全部提交blob等于原文件。新提交完整号以上述实际输出为准。若远端拒绝、分支变化或登录问题，停下反馈；不force、不自动pull，不向聊天发送口令/token。

## 可选：上传后独立检出核对（未执行）

仅在确认上传成功后运行；目录已存在就停，不删除或覆盖。对新克隆单独指定保留换行，不修改主仓库配置。

```powershell
$s23ClonePath = 'D:\UserData\Documents\ChatGPT\软件工程项目-2.3-检出核对'
if (Test-Path -LiteralPath $s23ClonePath) { throw '检出目录已存在，停止。' }
git clone -c core.autocrlf=false -c core.eol=lf --origin origin (git remote get-url origin) $s23ClonePath
if ($LASTEXITCODE -ne 0) { throw '克隆失败，停止。' }
Set-Location -LiteralPath $s23ClonePath
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --checkout
if ($LASTEXITCODE -ne 0) { throw '独立检出字节核对失败，停止。' }
```

checkout模式不检查未入Git的3项构建、不启动应用或建立业务库。此次交付核对仍不关闭Git原六项/D22-01，不结算实验A，也不授权2.4。
