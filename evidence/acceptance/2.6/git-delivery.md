# 故事2.6 Git交付准备

本次只准备，不暂存、提交或推送，不改变Git配置或主对象库/索引。故事2.6已正式接受并done（D-208）；累计15条107点，第二轮5条39点，剩5条55点，不开始2.7。

项目根目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。真实HEAD/父基线`4770e726599a96be39b43f61b5913d10b08fc8db`，分支main，标题`feat: update own plan with required delay explanation`；索引SHA-256 `b3361cb4cccc1d85ef69e632e1361efaa1d2c17a5e019ac090182f47eb99f703`，暂存为空。origin为既有GitHub远端，本轮不联网、不预填推送成功。

## 精确范围与原始字节统计

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM/LF，每行一个精确文件，不含目录/通配符。覆盖源码、测试、运行工具、首评、R26-01修前复现/修复、复验、人工验收、接受收口及相关决策/度量/冲刺记录。

| 项目 | 最终值（含本次五份Git材料自身） |
| --- | --- |
| 文件数量 | 1050 |
| 总大小 | 55260604字节（52.701 MiB） |
| 最大单文件 | `evidence/acceptance/2.6/git-delivery-checks.json`，359770字节 |
| 源码/测试/运行工具 | 20 |
| 当前规格/决策/问题/度量/冲刺文档 | 9 |
| 开发/修复/人工/接受/交付材料 | 684 |
| 独立首评/复验材料 | 337 |

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小/SHA-256/原始Git blob OID、版本与原件核对、换行转换路径和每条空白诊断。该JSON自身不自哈希，避免递归；统计包含它，暂存/提交后也逐字节核对它的blob。其余全部文件（含本指南/清单/验证器）均有指纹；JSON最终SHA-256在本聊天另外给出。修改任何内容后停止，不混用旧指纹。

## 排除边界

精确排除16份npm缓存，共14382字节：既有2.4四份，以及2.6首评四份、复验八份，路径/大小见JSON。全部本机原样保留，仅枚举元数据、不读取缓存内容。四份0字节`empty-npm-config/*.npmrc`是测试配置证据，保留，不是个人配置。

个人配置/凭据、数据库/备份、.analysis隔离副本/浏览器资料、依赖/缓存和frontend/dist构建全部不入清单。仅从当前Git可见变动及故事两个证据目录选取，逐路径拒绝敏感文件类型/目录、符号链接和范围外变动；不遍历个人数据内容，不复制旧故事或产生重复封存。

## 换行影响与保留原字节

有效core.autocrlf=true。对全部1050条清单实际做Git过滤探针：默认clean改变512项，默认checkout改变248项；单次`-c core.autocrlf=false -c core.eol=lf`下，两者均改变0项。全部路径text/eol/filter/working-tree-encoding/ident均为unspecified，无自定义过滤器。逐路径变化集合见JSON。

clean使用不带-w的hash-object；checkout过滤只在系统临时GIT_OBJECT_DIRECTORY写探针blob、cat-file --filters读回，结束后清理；不创建任何索引，不add/checkout-index，不写主对象库。最终文件再次按实际字节核对，不把占位稿当最终结果。将来另一目录clone/checkout也需在该次命令设置相同两项配置；本次未做clone/checkout，默认检出仍可能改变证据字节，上传不关闭D22-01。

## 空白提示的准确范围

下面为本次**全部交付文件相对真实基线**的实际检查：跟踪修改用git diff --check，新增文件逐文件用git diff --no-index --check；均启用core.autocrlf=false/core.eol=lf/core.whitespace=cr-at-eol。共11个文件、11组路径/类型、53条诊断。行号为当前文件行号，范围含两端，JSON保存未压缩的逐条集合。

| 文件 | 精确行号集合 | 类型 | 条数 |
| --- | --- | --- | --- |
| `evidence/acceptance/2.6/account-check-before.log` | 38, 40 | trailing whitespace. | 2 |
| `evidence/acceptance/2.6/closeout-01/documents-increment.patch` | 12, 27, 29, 37, 41, 48, 50, 58, 65, 111, 125 | trailing whitespace. | 11 |
| `evidence/acceptance/2.6/delivery/documents.patch` | 18, 20, 105, 111, 153 | trailing whitespace. | 5 |
| `evidence/acceptance/2.6/delivery/source.patch` | 46, 49, 54—55, 695, 718, 737, 768 | trailing whitespace. | 8 |
| `evidence/acceptance/2.6/manual-preflight/commands.log` | 15 | new blank line at EOF. | 1 |
| `evidence/acceptance/2.6/old-window-focus-before.log` | 37, 39 | trailing whitespace. | 2 |
| `evidence/acceptance/2.6/repair-01/delivery/documents-increment.patch` | 12, 18, 20, 30, 39, 46, 54, 79 | trailing whitespace. | 8 |
| `evidence/acceptance/2.6/repair-01/delivery/documents.patch` | 24, 26, 121, 127, 179 | trailing whitespace. | 5 |
| `evidence/acceptance/2.6/repair-01/delivery/source-increment.patch` | 67, 203 | trailing whitespace. | 2 |
| `evidence/acceptance/2.6/repair-01/delivery/source.patch` | 46, 49, 54—55, 699, 722, 743, 792 | trailing whitespace. | 8 |
| `evidence/acceptance/2.6/repair-01/manual-preflight-after/commands.log` | 15 | new blank line at EOF. | 1 |

这些是原日志/失败输出/补丁上下文中的原始空白，不做批量修复、转码或目录级豁免。暂存和提交后的诊断必须与此集合完全相同，新增/缺少均停止。默认配置的**当前跟踪修改部分**检查退出0，另存JSON；它不覆盖全部未跟踪证据。LF/CRLF转换提醒不是同一类空白错误。历史命令日志里的通过/失败只说明当时时点范围，不代表当前所有新增证据零警告。

## PowerShell：先核对工作区

以下命令供A后续执行；助手本次只执行`--worktree`。所有Git失败均停止，暂存/提交后必须通过blob核对才能继续，不强推。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/2.6/commit-paths.txt' -Encoding UTF8
.\.venv\Scripts\python.exe evidence/acceptance/2.6/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '工作区版本、范围或指纹不符，停止。' }
```

预期：passed，HEAD/分支/范围/文件数量与本指南一致，暂存为空。新增了其他文件、产品或证据字节变化、HEAD改变时，不沿用旧清单。

## PowerShell：精确暂存并校验原始blob

```powershell
git --literal-pathspecs -c core.autocrlf=false -c core.eol=lf add --pathspec-from-file=evidence/acceptance/2.6/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.quotepath=false diff --cached --name-only
if ($LASTEXITCODE -ne 0) { throw '无法检查暂存范围，停止。' }
git diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '无法检查暂存统计，停止。' }
git -c core.autocrlf=false -c core.eol=lf -c core.whitespace=cr-at-eol diff --cached --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) { throw '空白检查命令异常，停止。' }
.\.venv\Scripts\python.exe evidence/acceptance/2.6/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存路径、blob原字节或空白范围不符，禁止提交。' }
```

预期：暂存路径恰好等于commit-paths，每份stage-0 blob等于工作区封存原字节，包括JSON元数据自身。空白检查因下表原始证据可返回非零，随后验证器严格比较每个路径/行号/类型，非零码不表示可忽略其他提示。不使用普通`git add .`/`add -A`、renormalize或空白自动修复，不修改全局/仓库配置或.gitattributes。

## PowerShell：提交、提交后blob验证，再推送

```powershell
.\.venv\Scripts\python.exe evidence/acceptance/2.6/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前核对失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf commit -m 'feat: correct original server details and preserve registrations'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
.\.venv\Scripts\python.exe evidence/acceptance/2.6/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交父版本、路径、blob或空白范围不符，不推送。' }
git log -1 --oneline
if ($LASTEXITCODE -ne 0) { throw '读取提交失败，停止。' }
git status --short
if ($LASTEXITCODE -ne 0) { throw '读取状态失败，停止。' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送失败，不强推，保留错误。' }
$story26LocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '读取本地HEAD失败。' }
$story26RemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '无法核对远端，不宣称上传核对完成。' }
if (($story26RemoteLine -split '\s+')[0] -ne $story26LocalHead.Trim()) { throw '本地与远端main不一致，停止。' }
```

预期：`--commit`验证唯一父基线、精确变更路径及HEAD树中每份原始blob，提交后除明确排除的缓存外无变动；远端main最终等于本地HEAD。blob由Python二进制读取`git cat-file --batch`，不经PowerShell文本管道转码。以上暂存/提交/推送及远端核对本次全部未执行；不要把预期写成执行成功。

## 版本、证据与保留项

已核对247份源码/依赖、3本机构建和15保护文件与复验/接受版本一致，1010份去重原证据及接受收口清单保持。构建只本机核对，不入清单；accepted-manifest所指构建属于本机复现产物，不表示Git遗漏产品源码。原1848行完整源码和356行修复增量仍在repair-01原交付引用，不重新复制历史树或生成ZIP；本次五份新增Git材料另有指纹。早期review/open/等待接受都是历史时点，当前决定为D-208/done。准备工具的batch过滤长度解析失败及修正保存在git-delivery-preparation-history.json，不删除或冒称产品返工。

R26-01已由原评审round-02独立关闭，首轮“需修改”、修前复现、失败/修复/重测、人工窗口澄清和第一次无法直接输入及后来明确加载后复查均保持，首次原因未定。O26-01仍open/root-cause-unknown，间歇身份核实失败及清除草稿的可用性风险未解决，不能因上传或后来通过销项。Git六项未执行、D22-01 medium/defer/open及固定0006_probe重号未修，指纹/过滤探针不替代真实检出/旧库启动/未来迁移验证，不放行这些门禁。未来2.7停用/统一关闭、2.8启用与状态版本链、史诗3真实角色/E1-R4及全系统NFR/完整恢复仍按对应故事接续。实验A观察至北京时间2026-12-07 19:56:03，不结算。没有个人库/配置/凭据读取、真实邮件、AutoDL、下一故事或子agent操作。
