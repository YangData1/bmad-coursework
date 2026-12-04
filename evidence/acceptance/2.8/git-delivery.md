# 故事2.8 Git交付准备

故事2.8由A明确接受并done（D-212）：累计17条128点，第二轮7条60点，剩3条34点。本轮准备精确路径、指纹与操作指南，实际未暂存、提交或推送。已接受产品源码/测试/工具和本机构建、原失败/修复/差异/重测、独立评审及人工验收历史均保持原字节。仅另在metrics.csv补记缺少的2.8事实行，原16行和BOM原字节保留；不刷新原接受manifest。

项目根目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。分支main，真实HEAD/提交父基线为`f0019481dfc9ce5ebce3a5e920138982357058c4`，标题`feat: disable server and atomically close open registrations`。本故事功能仍在该基线上的未提交工作区，不能把该HEAD当成已含启用功能。索引SHA-256为`48b772761b3c92201805965b98381b3f73da27ca213cb3af1263630a5b9dc8b3`，暂存为空，未联网核对远端。

## 清单、规模与指纹

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM/LF，每行一个精确文件，排序去重，无目录或通配符。包括源码、测试、运行工具、开发失败与修复重测、脱敏完整业务备份/另路径恢复证据、独立评审、人工操作/原差异/补查/恢复、接受收口、决策和冲刺/度量记录。

| 项目（包含本轮Git材料自身） | 值 |
| --- | --- |
| 文件数量 | 633 |
| 原始字节总大小 | 34655098字节（33.050 MiB） |
| 最大单文件 | `evidence/acceptance/2.8/runtime-02/development/edge/head/restored-enabled.png` |
| 最大单文件字节 | 507939 |
| 源码/测试/运行工具 | 20 |
| 当前规格/决策/度量/冲刺文档 | 7 |
| 开发/人工/接受/交付材料 | 501 |
| 独立评审材料 | 105 |

7份当前文档为README、2.8规格、epic-2-context、sprint-status、decision-log、metrics.csv和第二轮progress。issues.csv、原冲刺计划及已上传旧故事文件未变，不为重复交付而复制。指向旧证据的路径继续引用已上传原件。原完整差异[delivery/source.patch](delivery/source.patch)保留1840行、20个源码/测试/脚本文件（11新增全文）；原送审documents.patch和接受收口documents-increment.patch均为历史原件，不重做或归一化。最大文件来自原证据，不新增封存或ZIP。

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小、SHA-256、原始Git blob OID、已接受版本核对结果、换行转换路径全集、空白诊断全集、排除范围和度量追加前指纹。为避免递归，它自身不自哈希，但计入文件统计，且暂存/提交后仍逐字节核对其blob。本指南、清单、验证器及准备过程历史均有指纹；修改任一文件需重新核对并更新指纹。最终JSON的SHA-256见本次交付回复。

## 已接受版本和历史保留

只读核对268份源码/配置、3份本机构建、15份规则/迁移/锁等保护文件，以及全部451份原开发证据、142份评审/人工历史摘要（其中105份独立评审）、31份人工session清单、495份接受证据及6份已接受文档，全部原字节一致。原20份源码改动与送审manifest逐份一致。新度量行不在原接受manifest，作为本轮文档增量记录，不改原接受时间或决定。真实接受时刻口径沿原记录：2026-12-04T09:48:50+08:00为用户明确接受后工具观测代理，非准确消息时间或工时。起始观测同理，缺测会话/消息/PC/ADR计数、投入/等待/返工观察字段仍空。

独立首评通过、有保留项、新增待修产品缺陷0；实际后端890/890、前端517/517、两模式Edge/重启/完整业务另路径恢复证据保留。开发原888全量加2项补查、四项失败/修复/重测，不回改为开发当时全跑890。精确并发、悬挂晚响应及焦点引用技术证据，普通人工点击不冒充。人工M01—M20及M11/M12补查通过；首次已停用version6/没有新登记、启用反馈记不清及未知具体经过，均保留；后续启用v7、新登记ID9、修正v8另有证据。M06精确CSS/缩放值未提供保持未测。本轮只准备Git材料，未重跑同字节业务测试。

机器恢复和A亲自backup/restore、登录查看的证据分开。只交付脱敏状态/完整性核对、命令和人工反馈；虚构隔离原库、备份、恢复数据库及秘密留在已忽略.analysis目录，原8028/恢复8038已停止。不复制数据库实体，不操作个人库、个人凭据、真实邮件或AutoDL；系统仅维护清单/人工登记，不宣称真实资源已恢复、释放或空闲。

## 排除范围

既有`evidence/acceptance/2.7/backend-target-01.log`本机保留、继续排除（原脱敏副本已上传），本轮未读取其正文。三处既有npm缓存也保留并排除：

- `evidence/reviews/2.4/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-02/empty-npm-config/cache/`

当前Git可见排除项为原日志1份和缓存16份，准确路径见JSON。个人配置/凭据、数据库及备份实体、.analysis、instance、依赖、浏览器资料、缓存、Python字节码和frontend/dist不入清单。2份0字节empty-npm-config/*.npmrc是隔离测试证据，非个人配置。对交付文本做scrypt散列/私钥块/JWT特征扫描，未命中；该扫描不代表所有秘密类型的识别保证，PNG仅核对字节指纹。脚本内明确虚构的隔离测试账号/密码常量是测试设施，不是个人凭据。原证据已有脱敏，本轮无需替换或重写日志。准备过程三次工具错误和度量同步前的预期拒绝另存[过程历史](git-delivery-preparation-history.json)，不算产品缺陷或done后产品返工。

## 换行转换影响

当前core.autocrlf=true（系统Git配置），未修改全局/仓库配置或.gitattributes。对全部633路径实际执行不带-w的hash-object --stdin-paths，与原始blob OID比较：默认clean改变340份；单次命令设置core.autocrlf=false、core.eol=lf后改变0份。默认变化的逐路径全集在JSON。清单text/eol/filter/working-tree-encoding/ident有效属性全部unspecified，验证器每次重新核对；迁移SQL的LF属性仍在原.gitattributes，迁移无变更不交付。

证据含历史CRLF/混合换行，普通git add可能归一化并破坏指纹；下方命令仅在单次调用关闭转换，不修改配置，不做renormalize。原字节blob由Python二进制cat-file读取比较，避免PowerShell文本管道转码。未来其他路径检出也应显式关闭转换再核对；本轮没有clone/checkout/checkout-index实测，hash探针和交付验证不计原Git六项通过。

## 历史空白提示的准确范围

保留原字节并设置core.whitespace=cr-at-eol时，本次全部交付变更相对父基线，共7个文件、423条诊断。跟踪部分用diff --check，新增证据逐个no-index --check；不以仅跟踪修改的零警告代表全部交付。下表行号为本次交付文件行号，范围含两端，每条完整路径/行号/类型均存JSON。历史日志及补丁原字节保留，无目录级豁免。

| 文件 | 精确行号集合 | 类型 | 条数 |
| --- | --- | --- | --- |
| `evidence/acceptance/2.8/backend-target-01.log` | 100 | trailing whitespace. | 1 |
| `evidence/acceptance/2.8/closeout-01/before-documents/README.md` | 162—372, 374—506 | trailing whitespace. | 344 |
| `evidence/acceptance/2.8/closeout-01/before-documents/evidence/sprints/sprint-2/progress.md` | 1—40 | trailing whitespace. | 40 |
| `evidence/acceptance/2.8/closeout-01/documents-increment.patch` | 12, 44, 60, 74, 89, 91, 94, 96, 98, 100, 103, 105, 108, 122 | trailing whitespace. | 14 |
| `evidence/acceptance/2.8/delivery/documents.patch` | 18, 21—23, 27—28, 34, 36, 39, 41, 43, 45, 48, 50, 53, 147, 161, 184 | trailing whitespace. | 18 |
| `evidence/acceptance/2.8/delivery/source.patch` | 519, 567, 838, 922 | trailing whitespace. | 4 |
| `evidence/acceptance/2.8/frontend-01.log` | 534, 536 | trailing whitespace. | 2 |

其中两份before-documents文档共384条来自历史CRCRLF：cr-at-eol只忽略紧邻LF的一个CR，剩下的CR仍被Git报为trailing whitespace；其余39条为行尾空格（失败日志1、收口补丁14、原文档补丁18、源码补丁4、前端失败日志2）。这些历史字节全部保留，不把384条称作实际行尾空格，也不做换行清理。

默认配置仅跟踪修改的诊断为：`[]`；保留原字节并启用cr-at-eol时，仅跟踪修改诊断为：`[]`。普通CRLF中的CR误报和LF转CRLF的stderr提醒与上述诊断分别记录。原历史命令结果只代表当时范围，不回写。暂存后、提交后必须精确匹配上表全部诊断，任何新增或缺失均停止，不把非零退出码概括为可以忽略。

## 第一步：核对工作区（由A后续执行）

窗口：普通PowerShell；目录为项目根；角色为本机仓库使用者，无需应用账号。逐段执行，失败反馈完整命令、退出码和输出并停止。本指南命令本轮未替A执行写操作。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/2.8/commit-paths.txt' -Encoding UTF8
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/2.8/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '版本、范围、指纹、索引或历史空白集合不符，停止。' }
```

预期：result=passed，633份、34655098字节；268份源码、3份本机构建与接受/评审一致；main/HEAD和索引符合本指南、暂存为空。若清单外有新增文件或原字节漂移，先核对并更新材料，不能继续沿用旧指纹。

## 第二步：保留原字节精确暂存，校验暂存blob

```powershell
git --literal-pathspecs -c core.autocrlf=false -c core.eol=lf add --pathspec-from-file=evidence/acceptance/2.8/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.quotepath=false -c core.autocrlf=false -c core.eol=lf diff --cached --no-renames --name-only
if ($LASTEXITCODE -ne 0) { throw '读取暂存范围失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf -c core.whitespace=cr-at-eol diff --cached --no-renames --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) { throw '空白检查命令异常，停止。' }
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/2.8/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存范围、原字节blob或空白集合不符，禁止提交。' }
```

预期：暂存路径恰好等于清单，均普通文件且stage-0，每个blob与清单封存的工作区原字节逐字节相同，包括JSON自身。空白命令可能因上表423条而非零，随后验证器严格比较全集。不要使用git add ./add -A/renormalize，也不要补入原日志/缓存/构建。实际暂存若不符合，不提交或推送，保留错误并核对原因。

## 第三步：提交、提交后blob核对及推送

```powershell
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/2.8/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前核对失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf commit -m 'feat: re-enable original server without restoring old registrations'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/2.8/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交父版本、路径、blob或空白集合不符，不推送。' }
git log -1 --oneline
if ($LASTEXITCODE -ne 0) { throw '读取提交失败，停止。' }
git status --short
if ($LASTEXITCODE -ne 0) { throw '读取工作区失败，停止。' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送失败，不强推，保留错误。' }
$story28LocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '读取本地HEAD失败，停止。' }
$story28RemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '无法核对远端，不宣称上传核对完成。' }
if (($story28RemoteLine -split '\s+')[0] -ne $story28LocalHead.Trim()) { throw '远端main与本地HEAD不一致，停止。' }
```

预期：提交唯一父版本为真实基线，变更路径全集恰好为清单，HEAD树全部blob与封存工作区原字节相同；提交后暂存为空，只允许17份既有排除文件留在工作区。推送后远端main与本地HEAD一致。--staged/--commit是供后续实际执行的只读验证入口，本轮未执行，不预填通过；提交/推送/远端核对亦未执行。本验证器在原验收机器运行，需要仍保留本地构建及原证据；不是缺少忽略文件的新clone安装/验收脚本。

## 持续保留事项

Git六项未执行，D22-01 medium/defer/open，固定0006_probe重号及真实检出/旧库启动/未来升级/交付门禁不由本次blob核对替代。O26-01 open/root-cause-unknown，原间歇核实失败/清草稿风险不因本故事接受或准备上传关闭。R1—R3仍in-progress，本人反馈澄清/补查如实保留，不代填满意度、零重复或返工数。

史诗3真实任免/降级/交接及E1-R4、全系统FR/NFR、课程/教师门禁与现实外部价值仍待；史诗2保持in-progress、回顾optional，3.1—3.3 backlog，不开始3.1。实验A按原安排继续观察至**2026年12月7日19:56:03（北京时间）**，未结算，不因交付准备/提交而提前结算。
