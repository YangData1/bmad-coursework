# T-02 首轮新聊天独立顺序评审

**结论：本轮评审通过，未发现需要修改的产品问题。** 这仅是所列基线和覆盖范围内的独立评审结论；T-02仍待A本人检查及明确接受，不记已验收完成，不计故事点，累计已接受业务仍23点。

评审日期2026-11-23，Asia/Shanghai。真实新评审聊天ID为`01a207a3-08ad-7e30-8805-f046bbffc7bc`，与开发聊天`01a20787-d63a-7e62-8a26-4e3c48de97c2`不同。全程由本聊天顺序执行，未启动子agent。各检查视角均由同一评审助手执行，不声称存在多个独立审查人。会话身份和可靠观测范围见[review-session.json](review-session.json)，个人有效分钟、等待及准确会话起止未测，保持空缺。

## 输入与真实性核对

已从根`AGENTS.md`入口完整读取`_bmad-output/project-context.md`，再查来源索引。原规则的历史进度未被当作当前状态。读取epics T-02完整范围、前置和四项条件；架构AD-1/3/4/5/6、technical-contract的身份/当前授权/初始化/事务、local-runbook §3、verification-plan；PRD FR-1/2/13/14/15、相关BR/NFR及D-078/D-093、D-144—146；当前sprint-plan、preparation-tasks、完整sprint-status、README和T-01/1.1—1.3收口。读取metrics-protocol、本次规格、交付报告、自检、操作指南、源代码/测试/工具及真实失败/后轮结果。

HEAD和分支为`c448a20bbc70f538f0e40d687d1456eaa6aa5fde`、`main`。交付为其上的未提交工作区，评审前暂存差异为空。初始Git状态见[git-status-before.txt](git-status-before.txt)。

[input-verification.json](input-verification.json)独立核对delivery-02的163项源输入、4项派生文件，共167项原字节大小/SHA-256，全匹配；manifest自身另行散列，其SHA-256为`eef790fd8dd40e25911e9aafd5321585c01103ec47e39121e06a1dad1b9c0ba9`。连同manifest共168条原交付修改/新增路径，files.txt与实际Git候选集相等，无缺失或额外输入。20份源码含全部未跟踪新增文件，76,647字节source.patch及49,341字节documents.patch均可从当前文件重新生成并逐字节匹配。没有用默认git diff遗漏未跟踪文件。

`workspace-before.json`保存评审前非忽略文件指纹和Git索引指纹；最终保持性见[final-verification.json](final-verification.json)。本轮仅新增本目录的评审记录/探针及追加准备任务会话、观测区间CSV记录。原产品源码、规格、规则、状态、开发证据、旧评审证据和交付manifest均保持，未创建ZIP、源码快照或递归封存旧证据。

技能采用`.agents/skills/bmad-code-review/SKILL.md`，配置已解析。按用户明确要求覆盖其子agent、问题数量下限、再次确认、自动修改/自动done和下一故事选择步骤；在本聊天顺序完成缺漏检查、边界路径追踪、验证覆盖检查及原AC对照，所有结果仅写评审记录。没有更新规格或原生验收状态。

## 原四项条件与七组重点

| 原条件/重点 | 已核对的实现和实际证据 | 评审判断 |
| --- | --- | --- |
| C1；重点1/2：指定原账号、已验证邮箱、本人申请和核对 | `cli.py`仅注册本机命令；复用原login_name解析器及login_key查稳定ID，不创建身份。注册证据要求register flow绑定该账号/当前email_key、flow关闭且当前challenge已消费，SMTP accepted不能单独通过。人工版本、平台账号、课题组、脱敏来源均非空，交互默认取消；`--confirm`也需全部参数。15类拒绝/取消/缺参数及本轮独立规范化登录名、8类锁后变化探针通过。 | 符合；虚构演示不代替现实核对。 |
| C2；重点2/3：锁后重验和原子性 | `initialize`在BEGIN IMMEDIATE后重新执行candidate，再查申请version/内容和平台占用；人工输入在锁外。profile、active/admin、approved、head共用一个最外层事务，无子提交、网络或慢哈希。四个写阶段之后故障测试全部回滚。原三轮竞争及本轮另三轮真实双独立连接竞争均最多一者成功。 | 符合。 |
| C2；重点3：第三连接核对胜败对象 | 本轮`independent_probes.py`从原API准备两人，用屏障同时竞争。新第三连接逐人查完整账号及申请：胜者原字段不变且active/admin、批准版本/审核者/时间及profile归属吻合；败者完整账号/申请不变且没有profile。邮箱flow/challenge完整不变，head恰指向胜者。 | 符合，证据超过只数slot。 |
| C2/C3；重点4：有效唯一head和防删/降级/撤销 | 0004固定slot=1、非空唯一外键、正版本；插入/更新有效目标、防删、目标降级/撤销/删除及REPLACE兜底。`require_head`在development/demo启动及正常identity授权快照调用；缺失/无效拒绝。11类直接约束、缺失/无效启动和运行中损坏503/无数据测试通过。已有任何head先拒绝，本轮无效既有head也实际返回HEAD_EXISTS且无写入。没有运行时删除/替换HTTP入口。 | 符合；正常身份核验范围不被扩大成所有公共静态/CSRF请求停服。 |
| C4；重点5：关闭bootstrap、原凭据和实际能力 | 本轮runtime在临时复制应用中按原注册/登录/申请API准备，停止bootstrap后运行真实交互manage命令，再正常demo、demo重启、development。Edge158.0.4370.33以原密码登录同ID，context全部当前permissions为真，本人申请approved，退出后context 401；两模式检查1280/1440/640。页面明确继承能力和日常审核/成员管理/任免/交接未交付；相关管理API保持404。 | 符合当期已交付范围。 |
| 重点6：升级、恢复、测试隔离和既有回归 | 266后端包含旧0003库backup→升级、账号/既有摘要保持及另路径恢复、外键/CSRF、真实Git LF和迁移失败/回滚。runtime另查当前账号/申请/profile/head的backup及另路径恢复。test模式在读个人配置之前强制临时库、MockSMTP、CSRF；成功引导前置不使用审批fixture。原三类Edge回归的原始输出/结果已核对，本轮另重跑后端、前端和T-02正常模式Edge。 | 符合当期范围，不宣称未来登记或全系统恢复已通过。 |
| 重点7：进度、计分、会话和规则提案 | T-01/1.1—1.3已接受，原生三条done/17条backlog及23点一致；T-02单列in-review/待人工接受，没有原生故事键。开发自检和本次新评审分别记录，准备任务不进入业务首轮通过率分母。规则刷新提案明确未批准/未应用，有效AGENTS/主文原字节不改。 | 符合；本轮不代填A接受，不开始1.4/其他任务，1.7/2.1继续冻结。 |

## 本轮实际执行

| 命令 | 实际结果 | 证据 |
| --- | --- | --- |
| `uv run --frozen python -m pytest -v -s` | 266通过，0失败/跳过；42.56秒pytest时间，进程退出0 | [backend.log](backend.log)、backend.invocation.json |
| `npm.cmd --prefix frontend test` | 70通过，0失败/跳过，退出0 | [frontend.log](frontend.log)、frontend.invocation.json |
| `npm.cmd --prefix frontend run build` | Vite构建成功，退出0 | [build.log](build.log)、build.invocation.json |
| `uv run --frozen python scripts/verify_bootstrap_runtime.py --output evidence/reviews/T-02/round-01/runtime` | 真实本机CLI、demo/重启/development及Edge通过，退出0 | runtime.log、runtime.invocation.json、[runtime/results.json](runtime/results.json)及各原始CLI/Edge日志 |
| `uv run --frozen python evidence/reviews/T-02/round-01/independent_probes.py` | 12组独立检查通过，退出0：3轮竞争、8类锁后前置变化、规范化登录名及无效既有head | [independent-probes.json](independent-probes.json)、independent-probes.log及invocation |

八类锁后变化分别为：消费证据撤回、flow不再关闭、当前邮箱变更、申请删除、申请版本变化、申请内容变化、申请状态变化、另一head已建立。每类都先用原API形成合法候选、成功preview，实测等待其他连接持有写锁，其他连接提交后再获得事务；结果按预期拒绝，全表状态与其他连接提交后的状态相同。失效状态变更明确标为SQL故障fixture，不假称实际审核/现实核对。

已查看本轮1280账号页和640窄窗截图；角色、文字导航和继承能力说明正确，无新增未来管理入口。自动键盘登录/退出不代替A人工焦点、窗口和完整操作验收。`runtime/results.json`中工具固定字段`independent_review:false`原样保留，表示工具本身不签发独立评审结论；本聊天的独立评审身份/结论由review-session和本报告承载。

## 问题表与真实失败

[findings.md](findings.md)和[findings.csv](findings.csv)记录本轮0项已确认问题；无待修复阻断项，不为数量制造发现。未改全局issues.csv，也未把开发工具失败当作新的产品评审事件。

开发runtime-01的真实错误已读：Edge误等“已通过”（实际为“通过”）超时，随后SQLite连接未显式关闭导致备份文件占用/清理失败。原runtime-invocation及edge-demo日志、runtime-02/03通过结果均保持。本轮各测试/运行命令未失败。评审读取时曾误写旧迁移文件名`0003_membership_application.sql`，只读命令报告不存在；随即通过rg确认并读取真实`0003_membership.sql`，不计产品缺陷或测试失败。输入核对的Git LF警告未改配置/换行；最终另核对0001—0003和.gitattributes原字节。

## 限制与待办边界

本轮全部使用虚构账号、临时数据库和MockSMTP，真实SMTP尝试0，未操作个人库，也没有指定现实初始人选或声称现实管理员参与。现实人选/依据、个人库停服备份升级及首次初始化、A本人检查和明确接受继续待执行。没有增加T-02必须重新真实发邮件的要求。

1.4真实审核、1.6撤销、3.x任免/交接、服务器/登记及E1-R1—R4、完整NFR-1共享数据矩阵/NFR-2三十轮、全系统恢复、老师验收和外部价值未由本次评审推定通过。未实施的功能没有用fixture或SQLite探针冒称交付。

本轮仅记录评审，未修改产品代码/验收状态/个人数据或Git索引历史，未暂存、提交、推送。规则提案仍须另行批准。T-02不记done；下一步仅为A按指南进行本人检查并另行明确接受，开始下一任务需后续明确委托。
