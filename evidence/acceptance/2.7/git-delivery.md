# 故事2.7 Git交付准备

故事2.7已由A明确接受并done（D-210）；累计16条120点，第二轮6条52点，剩4条42点。本轮只准备Git材料，未暂存、提交、推送，未修改Git配置、索引、源码、既有证据或已接受文档，不开始2.8。

项目根目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。真实HEAD/父基线`80c13074600b38b2690c4da6ff2bd328489bafb0`，分支main，标题`feat: correct original server details and preserve registrations`。故事2.7源码仍是基线上的未提交工作区；不能把该HEAD当作已经包含2.7。准备前索引SHA-256：`41b8c14924f07d885e23b874f8c3b9cadd426bdfda6ed1f7c53c9b4ad9cfbfe4`，暂存为空。以下操作由A后续执行，本轮无网络操作。

## 精确文件范围与统计

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM/LF，每行一个精确文件，不使用目录、通配符或整个工作区暂存。范围包括21份源码/测试/运行工具、7份当前规格/决策/度量/冲刺记录，以及开发失败/修正/针对性复验、首轮独立全量验证、人工反馈/澄清/重启和接受收口材料。

| 项目 | 最终值（包括本轮Git材料自身） |
| --- | --- |
| 文件数量 | 547 |
| 原始字节总大小 | 23533738字节（22.444 MiB） |
| 最大单文件 | `evidence/acceptance/2.7/closeout-01/documents-increment.patch` |
| 最大单文件大小 | 897043字节 |
| 当前规格/决策/度量/冲刺文档 | 7 |
| 源码/测试/运行工具 | 21 |
| 开发/人工/接受/交付材料 | 431 |
| 独立评审材料 | 88 |

[git-delivery-checks.json](git-delivery-checks.json)逐文件记录大小、SHA-256和原始Git blob OID，并保存已接受版本核对、换行探针、排除项及70条空白诊断。该JSON自身不自哈希，避免递归；统计和暂存/提交后的逐字节blob核对仍包括它。最终JSON的SHA-256另在交付回复提供。本指南和清单及验证器都在其余指纹内，修改后不能沿用旧指纹。

7份当前文档为README、故事规格、epic-2-context、sprint-status、decision-log、metrics.csv和第二轮progress。已存在HEAD内的issues.csv、sprint-plan及旧故事材料未发生变动，不重复暂存；D22-01/O26-01的原始追踪继续由原记录和当前接受材料链接承接。收口补丁最大（897043字节）源于当时文档差异与换行呈现，属于已封存历史原件，保留原字节，不重做或复制大封存。

## 排除项与失败日志脱敏

个人配置/凭据、数据库/备份、.analysis隔离库及浏览器资料、依赖/缓存和frontend/dist构建不入清单。三处既有npm缓存继续本机保留：2.4 round-01、2.6 round-01及round-02下的empty-npm-config/cache。本次Git可见缓存16份、14382字节，仅记录路径、大小及SHA-256，不交付缓存内容。另有独立评审目录1份Python解释器缓存，由既有ignore排除。两份0字节empty-npm-config/*.npmrc为隔离测试证据，非个人配置，保留交付。

原`backend-target-01.log`为95198字节，包含52处虚构测试账号的密码散列。本次将该原件排除于Git，但本机原件、原SHA-256和原开发/评审/接受清单完全不变。[脱敏副本](backend-target-01.redacted.log)仅把这52处散列替换为`[REDACTED_TEST_PASSWORD_HASH]`，其余字节、失败断言、栈和时间保持。[对应记录](git-delivery-redactions.json)保存原件/副本大小与指纹、精确规则和替换数。脱敏不是修复原失败，也不将原凭据散列上传。Git内原始manifest指向的这一个本地原件在仓库中有意缺席，远端读者应使用脱敏副本及映射；不能声称远端含全部原始日志字节。提交后该本地原件仍显示未跟踪，属于明确允许的排除项，勿随后add。其他已接受证据逐份保持，不生成ZIP或递归封存。

## 换行转换和保留原字节

当前有效core.autocrlf=true；core.eol/core.safecrlf未显式配置。对清单547条实际执行不带-w的`git hash-object --stdin-paths`并与原始blob OID比较：默认clean改变260份，命令级`-c core.autocrlf=false -c core.eol=lf`改变0份。默认变化的准确路径集合见JSON。text/eol/filter/working-tree-encoding/ident共2735项有效属性全部unspecified，无自定义内容过滤。验证器再次核对有效属性，属性变化立即停止。

本轮探针不写Git对象库或索引，未运行checkout/checkout-index/clone，不能算Git原六项通过。普通git add可能把CRLF或混合换行证据转为LF，破坏已评审指纹；以下暂存、比较和提交命令均单次关闭转换，不改全局/仓库配置或.gitattributes。未来另一目录clone/checkout也应明确保留原字节（例如该次命令设置core.autocrlf=false/core.eol=lf），仍需重新核对；本轮没有实测检出。Blob核对经Python二进制读取cat-file，不经PowerShell文本管道或Out-File转码。

## 历史空白提示的准确范围

保留原字节条件下，本次**全部交付变更相对真实父基线**共6个文件、70条诊断，行号为当前交付文件行号，连续范围含两端。来源是历史失败日志/补丁上下文，不修改历史原件，不进行目录级豁免。

| 文件 | 精确行号集合 | 类型 | 条数 |
| --- | --- | --- | --- |
| `evidence/acceptance/2.7/backend-target-01.redacted.log` | 234 | trailing whitespace. | 1 |
| `evidence/acceptance/2.7/closeout-01/documents-increment.patch` | 4, 6, 1242—1243, 1247, 1259, 1261, 1264, 1266, 1268, 1270, 1273, 1275, 1278, 1300, 1575, 1579, 5286, 5288, 5433, 5435, 5438 | trailing whitespace. | 22 |
| `evidence/acceptance/2.7/delivery/documents.patch` | 5, 7, 23, 25, 28, 30, 32, 34, 37, 39, 41, 43, 46, 48, 50, 52, 55—56, 140, 155, 184 | trailing whitespace. | 21 |
| `evidence/acceptance/2.7/delivery/source.patch` | 38—39, 64, 487—488, 502—503, 717, 768, 839, 1113 | trailing whitespace. | 11 |
| `evidence/acceptance/2.7/frontend-01.log` | 356, 358, 360, 362, 364, 366, 368, 370, 372, 374, 376, 378, 528, 530 | trailing whitespace. | 14 |
| `evidence/acceptance/2.7/manual-preflight-01/commands.log` | 15 | new blank line at EOF. | 1 |

源码、当前状态和新写交付指南/验证器没有空白诊断。默认配置的`git diff --check`只覆盖跟踪修改：当前返回2，仅sprint-status.yaml第66行1条trailing whitespace（该行原字节以CRLF结束，默认空白检查未启用cr-at-eol，将CR显示为行尾空白）；不是实际行尾空格，也不覆盖未跟踪证据。保留字节并使用cr-at-eol后，跟踪修改部分返回0，但全部新增证据仍有上表70条。LF将转CRLF的stderr提醒与空白错误是不同类别。原命令/报告中的零警告仅代表当时命令和范围，不据此把当前全部交付称为零警告。

暂存后/提交后检查必须恰好匹配这70条的路径、行号及类型；新增或缺少均停止。仅接受既有集合，不把所有非零退出码当作可忽略。

## PowerShell第一步：进入目录并核对

窗口：普通PowerShell终端；身份：当前本机仓库使用者，无需登录应用或读取个人配置。以下每段按顺序执行；失败保留完整命令、退出码及输出，不继续提交或推送。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/2.7/commit-paths.txt' -Encoding UTF8
.\.venv\Scripts\python.exe evidence/acceptance/2.7/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '版本、范围、指纹或历史空白集合不符，停止。' }
```

预期：result=passed，547份、23533738字节，已接受源码257/本地构建3一致；暂存为空，真实HEAD/main及索引与本指南一致。原失败日志仍在本机，脱敏仅52处替换。工作区出现清单外新变动、HEAD改变或字节漂移时，先说明并重核清单。

## PowerShell第二步：精确暂存并校验blob

```powershell
git --literal-pathspecs -c core.autocrlf=false -c core.eol=lf add --pathspec-from-file=evidence/acceptance/2.7/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.quotepath=false -c core.autocrlf=false -c core.eol=lf diff --cached --no-renames --name-only
if ($LASTEXITCODE -ne 0) { throw '读取暂存范围失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf -c core.whitespace=cr-at-eol diff --cached --no-renames --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) { throw '空白检查命令异常，停止。' }
.\.venv\Scripts\python.exe evidence/acceptance/2.7/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存路径、原始blob字节或历史空白集合不符，禁止提交。' }
```

预期：暂存文件恰好等于清单，全部为普通文件stage-0；每份blob与工作区已封存原字节逐字节相等，包括自哈希排除的JSON。空白命令可能因上表70条非零，随后验证器严格比对完整集合。不用git add ./add -A/renormalize，不自动修复空白或把本地散列原件、缓存、构建补入。

## PowerShell第三步：提交、提交后校验、推送

```powershell
.\.venv\Scripts\python.exe evidence/acceptance/2.7/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前核对失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf commit -m 'feat: disable server and atomically close open registrations'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
.\.venv\Scripts\python.exe evidence/acceptance/2.7/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交父版本、范围、blob或空白集合不符，不推送。' }
git log -1 --oneline
if ($LASTEXITCODE -ne 0) { throw '读取提交失败，停止。' }
git status --short
if ($LASTEXITCODE -ne 0) { throw '读取工作区失败，停止。' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送失败，不强推，保留错误。' }
$story27LocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '读取本地HEAD失败，停止。' }
$story27RemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '无法核对远端，不宣称上传核对完成。' }
if (($story27RemoteLine -split '\s+')[0] -ne $story27LocalHead.Trim()) { throw '远端main与本地HEAD不一致，停止。' }
```

预期：唯一提交父版本为本指南基线，变更路径恰好等于清单，HEAD树所有blob与本机封存逐字节一致；提交后只允许16份缓存及未上传散列原日志留在工作区，暂存为空。推送后远端main等于本地HEAD。--staged/--commit为供后续执行的只读验证入口，本轮均未执行；暂存、提交、推送和远端核对也未执行，不预填成功。验证器在本机原验收目录运行，需要仍保留本地构建和原失败日志来核对原指纹；它不是新clone缺少这些本地排除项时的安装/验收脚本。

## 版本证据与未关闭事项

本轮核对：257份源码/配置、3份本机构建、15份规则/依赖/迁移保护文件与已评审/接受版本相同，原21份源码改动字节保持。原395份开发证据中394份原样上传，1份散列原日志以受控脱敏副本交付；87份独立评审manifest条目、20份人工会话条目及接受收口引用逐份保持。原完整source.patch为21源码文件（12新增）、1648行，直接引用原件，不复制旧故事或生成重复ZIP。[正式接受](acceptance-decision.json)、[收口](closeout.md)、[独立评审](../../reviews/2.7/round-01/report.md)中的历史时点不回填。

开发全套838项中837通过、1项旧“未实现应404”预期失败，修正为普通成员403；随后针对性52项通过、额外撤销联系两序2项通过及最终收集839项的历史保持，不改称当时重新全套通过。独立评审后来实际全量839/839、前端489/489、两模式Edge/重启/各8晚响应、NFR-2三类30轮及额外真正锁等待2/2均保留，Git六项排除且不计分母。本次只准备Git交付，没有重跑业务测试。交付准备阶段的一次换行解释假设失败及指南指纹不同步被验证器拒绝，已记录在[准备过程历史](git-delivery-preparation-history.json)，不计为产品缺陷或故事done后返工。

Git六项仍未执行，D22-01 medium/defer/open、固定0006_probe迁移重号未修；hash-object、指纹和blob检查不替代真实检出/启动/未来迁移门禁。O26-01 open/root-cause-unknown：原development身份核实失败/清草稿风险未解决，人工最初焦点现象另存；本轮通过或上传均不关闭。M04自动刷新、M07后来版本3、M08忘记换地址澄清及M10设备预览缩放未给出均按原反馈保留。

未来2.8启用/跨周期旧请求/完整业务备份恢复、史诗3真实角色/E1-R4、全系统FR/NFR/外部价值/教师验收仍待；不提前开发。R1—R3继续in-progress。实验A继续观察至**2026年12月7日19:56:03（北京时间）**，不因上传结算。未操作个人库/个人凭据、真实邮件或AutoDL，系统不宣称已释放真实资源。
