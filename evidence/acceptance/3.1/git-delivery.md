# 故事3.1 Git交付准备

3.1已由A明确接受并done（D-215）：累计18条136点、第二轮8条68点，剩3.2/3.3共2条26点。本轮只准备精确交付清单、字节指纹和后续操作命令，未暂存、提交或推送，不开始3.2。原首评“需修改”、R31-01修前/中间失败、修复、原评审round-02独立关闭、新版人工15项与窗口/编号澄清及补查、接受收口均保留原字节。

项目根：`D:\UserData\Documents\ChatGPT\软件工程项目`，分支main；真实HEAD/唯一提交父基线`158e915b3b7ca58f1384b9f9aef3e52a13867cf2`，标题`feat: re-enable original server without restoring old registrations`。功能仍为该基线上的未提交工作区。索引SHA-256为`10aa9b0535f950d474c8608992f8e84305cf4bca899677c4cf01b56083a10aef`，暂存为空。存在origin、上游origin/main；只读本地引用，未联网核验远端，后续推送不使用强推。

## 交付范围与规模

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM、LF，每行一个精确文件，排序去重，无目录/通配符。包含原任命源码/测试/工具、首评、R31-01修复、独立复验、脱敏新版人工准备/反馈/补查、接受收口、决策/规格/冲刺及度量。本轮只新增交付材料并追加metrics.csv和issues.csv的3.1事实行；两份CSV原字节前缀及BOM保持，不刷新原接受manifest，不复制旧故事或运行副本。

| 含本轮材料自身的实际统计 | 值 |
| --- | --- |
| 文件数量 | 761 |
| 原始字节总大小 | 19479672字节（18.577 MiB） |
| 最大单文件 | `evidence/acceptance/3.1/git-delivery-checks.json` |
| 最大单文件字节 | 466113 |
| 源码/测试/运行工具 | 26 |
| 当前规格/决策/度量/冲刺文档 | 8 |
| 开发/人工/接受/本轮交付证据 | 295 |
| 首评/修复/独立复验证据 | 432 |

当前文档八份：README、3.1规格、epic-3-context、sprint-status、decision-log、metrics.csv、issues.csv、第二轮progress。原计划/其他故事/实验X/Y记录未变，不重复列入。文档修前副本是已有精确增量证据，不是数据库备份或新复制的旧故事材料；源码修前片段和历史patch也仅保留已有修复证据，不另生成封存。

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小、SHA-256、原始Git blob OID、版本核对、换行转换路径全集、空白诊断全集、排除路径和扫描结果。该JSON自身为避免递归不自哈希，但计入总数/总大小，后续暂存/提交时仍二进制比较其blob；其最终SHA-256另由本次回复提供。清单、本指南、两个辅助脚本、准备前快照均有指纹。修改任何文件后应停止并重新生成核对结果，不能沿用旧指纹。

## 已评审/已接受版本与真实测试口径

实际核对287份源码/依赖、3份本机构建、26份故事源码/测试/工具、312份接受清单记录、49份最终人工session记录及既有保护/准备前材料，均与原记录相符。具体去重及重叠范围见JSON；不把各清单数量相加称不同文件数。六份接受文档与原接受指纹一致；新追加的两份CSV不在原接受manifest，作为本轮增量单独证明。

metrics.csv由17行追加为18行，3.1首评结果仍“需修改”，接受时间沿D-215的`2026-12-04T14:59:40+08:00`（明确接受后首次工具时钟观测代理，非准确消息/点击时刻）；起始时间沿baseline.json观测代理。R31-01在issues.csv单事件追加，68行，关闭来源为原评审round-02，不另行代关或重计两类复现。PC/ADR正式去重汇总、会话/消息、个人投入/等待、done后返工数/观察截止缺测留空；不从无待修产品问题推导0或计算实验效果。

后端开发当时全套932通过，后加3条不同用例在专项分批通过；最终935仅收集，未在某次最终全套935执行通过。最终90及首评独立90为重跑子集，不加到932/935上。R31-01仅前端焦点修复，后端未变，原评审round-02及本轮未执行后端pytest/935全量。复验实际前端555、构建、原探针两模式4组、实际DOM焦点矩阵34组、完整两模式及各自重启通过；4/34有重叠不累加成38个独立AC。本人普通点击只证明正常操作，精确晚响应/焦点竞争仍引独立技术证据。本轮交付准备不重跑同字节产品套件。

## 排除与脱敏边界

清单排除个人配置/凭据、.analysis/instance、数据库及备份实体、浏览器资料、依赖、缓存、Python字节码、frontend/dist和ZIP等封存。3份本机构建仅作版本核对，不提交；原虚构运行副本/旧人工库保留原位置，不复制入证据。路径、假账号、模拟资料与摘要属于脱敏证据；模拟测试常量不作个人凭据。文本特征扫描范围/结果见JSON；静态扫描不等于所有秘密类型识别保证，PNG只核字节指纹。

既有原日志`evidence/acceptance/2.7/backend-target-01.log`和三处npm缓存本机保留、继续排除。本轮不读取原日志正文。准确排除文件17份（原日志1、缓存16），路径见JSON，不扩为任意未跟踪文件豁免。三处缓存为：

- `evidence/reviews/2.4/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-02/empty-npm-config/cache/`

## 换行转换核对

当前core.autocrlf=true，core.safecrlf/core.eol未显式设置，属性文件仅编号SQL指定LF，本次SQL无变更。对全部交付路径实际使用不带-w的hash-object --stdin-paths，与工作区原始blob OID比较：默认clean改变420份；单次core.autocrlf=false/core.eol=lf改变0份。text/eol/filter/working-tree-encoding/ident有效属性均unspecified；验证器每次重新检查，属性变化立即停止。

下方git add只在本次命令关闭转换，保留CRLF/混合换行，不修改仓库/全局Git配置、规则或.gitattributes，不做renormalize。blob核对通过Python二进制cat-file --batch逐字节比较，避免PowerShell文本管道转码。JSON自身也核blob。未运行暂存/提交/clone/checkout/checkout-index，本次hash探针与后续blob核对不替代原Git六项或新clone安装/迁移验收。新clone不带忽略的本机构建，需另按锁构建；本验证器用于保留原验收环境的机器。

## 历史空白提示的准确范围

保留原字节并显式core.whitespace=cr-at-eol时，相对真实父基线的全部交付变化共9份文件、409条Git诊断。跟踪修改用diff --check，每份未跟踪新增用no-index --check；不能只看跟踪修改的结果。下表为诊断精确行号集合，范围含两端；逐条路径/行号/类型见JSON。

| 文件 | 精确行号 | 条数 |
| --- | --- | --- |
| `evidence/acceptance/3.1/closeout-01/before-documents/README.md` | 168—378, 380—512 | 344 |
| `evidence/acceptance/3.1/closeout-01/before-documents/evidence/sprints/sprint-2/progress.md` | 1—40 | 40 |
| `evidence/acceptance/3.1/closeout-01/documents-increment.patch` | 11, 26, 41, 50, 72, 102 | 6 |
| `evidence/acceptance/3.1/delivery/documents.patch` | 6, 161, 171, 209 | 4 |
| `evidence/acceptance/3.1/delivery/source.patch` | 18, 66, 92, 670 | 4 |
| `evidence/reviews/3.1/fix-001/delivery/documents.patch` | 6, 175, 185, 232 | 4 |
| `evidence/reviews/3.1/fix-001/delivery/fix-documents.patch` | 6, 50 | 2 |
| `evidence/reviews/3.1/fix-001/delivery/fix-only.patch` | 130 | 1 |
| `evidence/reviews/3.1/fix-001/delivery/source.patch` | 18, 66, 92, 720 | 4 |

按原字节分类：CRCRLF或额外CR尾部384条，实际行尾空格/Tab 25条，其余0条。普通CRLF末尾一个CR已被cr-at-eol忽略；不能把额外CR诊断统称为空格。patch中用于表示上下文空行的单个空格同样会被Git报出，保留既有patch原字节，不做目录级豁免。默认配置仅跟踪修改的诊断64条，关闭转换并cr-at-eol时仅跟踪修改0条；它们与全部交付全集、LF/CRLF转换stderr提醒分别保存，不能混作同一范围。

暂存/提交后验证器须精确匹配本次诊断全集，新增或缺失任一诊断均停止。直接空白命令可能非零，不能概括为可忽略；必须随后由验证器判定集合完全一致。

## 第一步：工作区核对（由A后续执行）

窗口为普通PowerShell，目录为项目根；无需应用账号。逐段执行，失败提供命令、退出码和输出并停止，勿发秘密。以下写操作本轮均未代执行。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '无法读取HEAD，停止。' }
Get-Content -LiteralPath 'evidence/acceptance/3.1/commit-paths.txt' -Encoding UTF8
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) { throw '范围、指纹、版本、索引或空白全集不符，停止。' }
```

预期result=passed，761份、19479672字节，main/HEAD和索引与本指南相符，暂存为空。仅允许17份指定旧本地排除项；出现新变动不能悄悄扩大清单。

## 第二步：精确暂存并校验索引blob

```powershell
git --literal-pathspecs -c core.autocrlf=false -c core.eol=lf add --pathspec-from-file=evidence/acceptance/3.1/commit-paths.txt
if ($LASTEXITCODE -ne 0) { throw '暂存失败，停止。' }
git -c core.quotepath=false -c core.autocrlf=false -c core.eol=lf diff --cached --no-renames --name-only
if ($LASTEXITCODE -ne 0) { throw '读取暂存范围失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '读取暂存统计失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf -c core.whitespace=cr-at-eol diff --cached --no-renames --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) { throw '空白检查命令异常，停止。' }
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '暂存路径、blob原字节或空白集合不符，禁止提交。' }
```

预期暂存路径恰好等于清单、普通文件/stage0，每个blob原字节与已封存工作区相同，包括checks.json本身。不要用git add .、git add -A或renormalize；不加入数据库/缓存/构建/原日志。失败保留现场，不提交/推送。

## 第三步：提交、提交后blob核对和推送

```powershell
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) { throw '提交前核对失败，停止。' }
git -c core.autocrlf=false -c core.eol=lf commit -m 'feat: appoint active members as administrators'
if ($LASTEXITCODE -ne 0) { throw '提交失败，不推送。' }
.\.venv\Scripts\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) { throw '提交父版本、路径、blob或空白全集不符，不推送。' }
git log -1 --oneline
if ($LASTEXITCODE -ne 0) { throw '读取提交失败，停止。' }
git status --short
if ($LASTEXITCODE -ne 0) { throw '读取工作区失败，停止。' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送失败，不强推，保留错误。' }
$story31LocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '读取本地HEAD失败，停止。' }
$story31RemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '远端未核实，不能声称上传已核对。' }
if (($story31RemoteLine -split '\s+')[0] -ne $story31LocalHead.Trim()) { throw '远端main与本地HEAD不一致，停止。' }
```

预期提交唯一父版本为本指南基线、变更路径全集等于清单、提交树所有blob与封存原字节一致；暂存为空，仅指定17份本地项留在工作区。推送后远端main与本地HEAD相同。--staged/--commit入口仅提供给后续真实操作，本轮未执行，不预填通过；提交/推送/远端核对同样未执行。当前仅实际运行只读--worktree、hash/属性/空白及接受指纹核对。

## 保留义务

Git六项未执行、D22-01 medium/defer/open及检出/原库启动/未来迁移门禁未放行；O26-01仍open/root-cause-unknown，历史间歇核实失败的可用性风险与后续取证不消失。R1—R3 in-progress；正式降级/交接/真实角色及归属周期、E1-R4余段、完整F7和最终全系统FR/NFR、教师/现实外部价值另接续。史诗/冲刺/回顾不自动关闭，3.2/3.3仍backlog，不开始3.2。实验A继续观察至**2026年12月7日19:56:03（北京时间）**，不提前结算或改历史，不补缺测工时/返工数。没有操作个人库/凭据、真实邮件或AutoDL。
