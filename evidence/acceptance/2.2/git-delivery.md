# 故事2.2 Git交付准备

本次仅准备材料；助手没有暂存、提交或推送。故事2.2已由A正式接受并done，累计11条81点。Git原六项仍未执行、D22-01仍medium/defer，不因上传关闭。实验A观察至2026-12-07T19:56:03+08:00，尚未结算；不开始2.3。

## 清单、版本和原字节

项目：`D:\UserData\Documents\ChatGPT\软件工程项目`。真实基线/HEAD：`cd620e756c4252d56ad210e646dbf7bedfcd3fec`，分支main，远程origin为`https://github.com/YangData1/bmad-coursework.git`。核对观测：2026-12-01T23:50:07+08:00，非工时。工作区未提交，索引初始为空。

[commit-paths.txt](commit-paths.txt)逐行列出所有准确文件，包含源码/测试/0008迁移、NFR并发原始证据、首评需修改/失败/修复/二轮复验、本人检查/差异/补做/明确接受、决策/度量/冲刺记录及本交付材料。只按清单暂存，不用`git add .`或`git add -A`。个人配置/凭据、库/运行备份、缓存/依赖及frontend/dist构建产物不入清单。repair-01/before为必要的修前源码/文本证据，保留以核对原失败及修复差异，不是运行库备份。不复制旧故事材料或制作ZIP。

| 全部清单文件的工作区原字节，包含交付元数据自身 | 结果 |
| --- | --- |
| 文件数 | 823 |
| 总大小 | 23165350字节（22.092 MiB） |
| 最大单文件 | `evidence/acceptance/2.2/git-delivery-checks.json`，489111字节 |
| 已评审/已接受源码及本机构建 | 196项源码、3项本机构建全部匹配；构建0项入Git |
| 封存人工及第二轮评审 | 155项逐文件匹配；首轮需修改报告指纹保持 |

[git-delivery-checks.json](git-delivery-checks.json)保存清单文件大小/SHA-256、真实过滤探针、空白诊断和排除/未执行项。仅该JSON自身不自哈希，避免递归；统计包含它自身。其他全部清单文件（包括清单、指南、校验脚本）均有指纹。最终核对命令遇到新增/修改/基线变化即停止，不沿用旧结果。

## 换行转换：保留封存指纹

本机默认core.autocrlf=true。实测821项：默认clean将改变371项原字节，默认checkout过滤将改变133项；路径逐项见JSON的fingerprints。实际Git clean和smudge使用新临时对象目录，未建索引、未执行原checkout-index六项，不把机制探针当原测试通过。

本次暂存使用**仅本条命令生效**的`-c core.autocrlf=false`，实测所有探针原字节保持；迁移原有text/eol=lf规则也保持。原件不转码、不统一换行、不修剪历史空白，不修改.gitattributes或全局/本地Git配置。下面涉及比较工作区的命令也使用相同配置。暂存后逐个比较blob与原文件字节，若误用了普通add发生转换，校验会失败；先停止反馈，不执行提交。

## 历史空白提示的准确范围

已跟踪差异及所有新增文本逐份实际只读检查，按`core.whitespace=cr-at-eol`认可CRLF行尾。共14个文件、63条诊断；新增二进制图片按指纹核对，不伪报为文本检查。报告中列出每条path/line/message，暂存后必须恰好同一范围，有额外提示就停止。

| 文件 | 准确行号 | 类型 |
| --- | --- | --- |
| `evidence/acceptance/2.2/backend-regression-01.log` | 25, 439 | trailing whitespace. |
| `evidence/acceptance/2.2/build-04.log` | 23 | new blank line at EOF. |
| `evidence/acceptance/2.2/closeout-01/status-documents.patch` | 14, 16, 21, 29, 58, 60, 69, 73, 75, 83, 89, 95, 97, 103, 108, 110, 114, 115 | trailing whitespace. |
| `evidence/acceptance/2.2/delivery/documents.patch` | 18, 151, 159, 188 | trailing whitespace. |
| `evidence/acceptance/2.2/delivery/source.patch` | 18, 71, 72, 282, 283, 295, 337, 361, 922 | trailing whitespace. |
| `evidence/acceptance/2.2/frontend-01.log` | 332, 335 | trailing whitespace. |
| `evidence/acceptance/2.2/frontend-02.log` | 332, 335 | trailing whitespace. |
| `evidence/acceptance/2.2/frontend-03.log` | 332, 335 | trailing whitespace. |
| `evidence/acceptance/2.2/repair-01/delivery/documents.patch` | 26, 168, 176, 205 | trailing whitespace. |
| `evidence/acceptance/2.2/repair-01/delivery/repair.patch` | 213, 215, 241, 243, 245, 253 | trailing whitespace. |
| `evidence/acceptance/2.2/repair-01/delivery/source.patch` | 18, 71, 72, 282, 283, 295, 337, 361, 922 | trailing whitespace. |
| `evidence/acceptance/2.2/repair-01/git_filter_supplement.py` | 123 | new blank line at EOF. |
| `evidence/acceptance/2.2/repair-01/r22-01-model-before.log` | 16, 18 | trailing whitespace. |
| `evidence/reviews/2.2/round-01/session-02/git_filter_probe.py` | 123 | new blank line at EOF. |

补丁作为新增文本时，空白上下文行中的单空格前缀会被提示；失败日志的诊断输出也可能含尾空白。另有两份历史无索引补验脚本（repair-01/git_filter_supplement.py及round-01/session-02/git_filter_probe.py）各在第123行提示new blank line at EOF；它们同属保留原字节的历史证据，不把这两条误称为日志或补丁提示。它们保留原件，不用`--whitespace=fix`、批量格式化或全局关闭空白检查。以下校验脚本只接受上表准确范围，不能将新增代码空白问题混进历史例外。CRLF行尾转换提示与这些普通空白诊断分别核对。

## 第一批：在PowerShell只读核对

从Windows开始菜单打开PowerShell，无需管理员。按行执行，任一非零退出即停；不要贴个人凭据。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
git -c core.autocrlf=false status --short
Get-Content -LiteralPath 'evidence/acceptance/2.2/commit-paths.txt' -Encoding UTF8
uv run --frozen python evidence/acceptance/2.2/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '工作区/范围/指纹核对失败，停止。' }
```

预期最后显示passed，文件数/字节与上表一致；原Git六项仍false、D22-01仍defer。只读校验不访问业务库、不发邮件、不运行应用。下面写操作由A自行执行，助手未执行。

## 第二批：按清单暂存并检查

```powershell
git --literal-pathspecs -c core.autocrlf=false add --pathspec-from-file=evidence/acceptance/2.2/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.autocrlf=false -c core.quotepath=false diff --cached --name-only
git -c core.autocrlf=false diff --cached --stat
git -c core.autocrlf=false -c core.whitespace=cr-at-eol diff --cached --check
```

最后一条允许报告上表原样历史诊断，不能当成全交付零提示；随后运行准确范围及全部blob字节核对：

```powershell
uv run --frozen python evidence/acceptance/2.2/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存路径/字节/历史空白范围不符，禁止提交。' }
```

预期passed：暂存路径恰好清单、每个blob和工作区原字节相同、空白诊断恰好上表。没有个人库/配置/构建文件。若检查期间又改文件，重新核对，不直接继续。

## 第三批：自行提交、核对，再推送

```powershell
uv run --frozen python evidence/acceptance/2.2/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存核对失败，停止。' }
git -c core.autocrlf=false commit -m 'feat: create and verify own server usage registrations'
if ($LASTEXITCODE -ne 0) { throw '提交失败，停止，不推送。' }
uv run --frozen python evidence/acceptance/2.2/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交路径/字节/父版本不符，停止，不推送。' }
git log -1 --oneline
git -c core.autocrlf=false status --short
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送未成功，保留原提示，不强制推送。' }
git rev-parse HEAD
```

提交后预期干净；实际新提交完整号以命令输出为准，不编造。推送若要求登录，由你在Git正常界面处理，不把口令/token发聊天；若远程拒绝或分支变化，停下反馈，不force push、不盲目pull或改写历史。可以将最终完整HEAD和执行结果回报当前聊天。

## 上传后的独立检出可选核对

以下尚未执行；仅在上传成功后、目标目录确实不存在时自行运行。为这个新克隆单独设定保留换行的配置，不改原仓库设置，不用默认autocrlf=true覆盖封存字节。

```powershell
$s22ClonePath = 'D:\UserData\Documents\ChatGPT\软件工程项目-2.2-检出核对'
if (Test-Path -LiteralPath $s22ClonePath) { throw '核对目录已存在，停止，不覆盖。' }
git clone -c core.autocrlf=false -c core.eol=lf https://github.com/YangData1/bmad-coursework.git $s22ClonePath
if ($LASTEXITCODE -ne 0) { throw '克隆失败，停止。' }
Set-Location -LiteralPath $s22ClonePath
uv run --frozen python evidence/acceptance/2.2/verify_git_delivery.py --checkout
if ($LASTEXITCODE -ne 0) { throw '独立检出字节不符，停止。' }
```

checkout模式校验源码和全部交付文件/提交字节，明确不检查未入Git的3项构建，不启动服务、不创建业务库。原Git六项和D22-01仍不因这次交付核对而自动关闭。任何未实际运行的暂存/提交/推送/独立检出结果均保持待执行。
