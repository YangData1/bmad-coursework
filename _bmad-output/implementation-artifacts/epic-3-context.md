# Epic 3 Context: 分担管理职责并安全交接主管理员

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

唯一主管理员可将管理工作分给有效成员、收回其他管理员的管理权，并安全移交唯一职责；这些变化保持原账号、成员能力和登记。上下文来自正式epics、PRD、架构及技术/验证/运行契约、DESIGN、EXPERIENCE和D-112。规划材料中“未实施”等历史描述不代替当前接受记录。2026-12-04进入本史诗前已接受17条128点，余三条34点；本次只授权3.1。

## Stories

- Story 3.1: 任命有效成员为管理员并分担管理工作
- Story 3.2: 降级管理员并立即收回管理权，保留成员能力
- Story 3.3: 向现有有效管理员移交唯一主管理员职责

## Requirements & Constraints

任免及交接只允许当前有效head，普通admin可管理成员和服务器、继承普通成员能力，但不能任免、交接或借资格维护停用管理人员。无资格者不能直接任命。所有管理员仍只维护本人登记；停用整台服务器时限定的共同关闭不扩为通用代操作。

资格、申请、已核对资料、密码和管理身份各有职责。原账号ID及登记归属稳定；任命不更改原资格、资料、密码、邮箱、登录版本、提醒计数或head归属。重新申请/获批只恢复普通成员，不自动恢复admin。非成员的新请求不得读取共享登记/课题组/邮箱，必须有真实共享数据和有效成员正向对照。

## Technical Decisions

沿Vue相对/api、Flask分层单体和sqlite3编号SQL；共用Cookie仅识别本人，服务端每次以当前数据授权。读在同一只读快照内授权查询；写在短BEGIN IMMEDIATE取得锁后重验当前会话、权限及目标，由最外层唯一提交或回滚并关闭连接。忙碌503、无效登录401、越权403、旧目标/版本409、输入422分别反馈，敏感响应no-store、字段白名单。

账号管理身份只有member/admin；head从固定slot=1归属推导，必须指向active/admin，初始化、正常启动和数据库约束共同保护唯一在任。任命仅member→admin，不增加head.version；降级仅其他admin→member并增加demotion_seq；交接只向另一有效admin原子变更head归属及版本，成功原人仍admin，失败原人留任。

目标读取及确认提交复用revocation_seq/demotion_seq快照，锁内连同原ID、预期资格/角色及head归属版本核对，拒绝角色/资格周期中的旧请求。撤销才增加revocation_seq，降级才增加demotion_seq；不新增账号版本/角色表，不借auth_version代替角色快照。

## UX & Interaction Patterns

沿正式深蓝/蓝紫tokens、完整文字导航和同页目标处理。P09按身份提供独立P10/P11/P12分类入口；P12仅head可达，实际交付什么能力才开放相应动作。任免/交接用普通确认小窗口，清楚呈现原目标、前后角色与影响；取消无写，焦点进出、Tab和长文本可用。

启动、路由进入、切回/pageshow和操作前核实身份，核实期间不展示旧敏感内容；失权清内容并丢弃旧身份在途响应。未知提交先按原ID读取当前事实，不自动重放或补套快照；目标切换和旧响应不得覆盖当前目标或倒退已核实状态。普通403不一律当资格撤销。任命原会话核实即可取得管理权；降级提示后可免密码继续成员能力；交接不增加第四种强制回登录提醒。

## Cross-Story Dependencies

史诗1及T-02提供真实登录、审核有效成员、合法初始head、身份维护和当前授权；3.2依赖真实3.1，3.3依赖真实3.1/3.2。史诗2不是任命的核心硬前置，但现已交付，3.1必须接续真实服务器管理、本人登记及未结束/self/server_disabled三类记录回归，fixture不能冒充任命业务。

3.1接E1-R4任命段；真实降级/角色周期、真实交接/归属周期分别留3.2/3.3，不提前实现。隔离临时库、MockSMTP、真实迁移/外键/CSRF；并发共用文件库、独立请求连接、屏障及第三连接核对。Edge开发代理/演示同源、重启和按影响回归须留证。开发自检止于review，独立评审和A人工接受分开；不自动关闭史诗/冲刺。R1—R3持续落实，Git六项/D22-01、O26-01及实验A原观察截止继续跟踪。


## 当前接受状态（2026-12-04，D-215）

3.1已在原评审round-02关闭R31-01、新版本人15项及补查完成、A明确“接受故事3.1”后同步done。本故事8点，累计18条136点，余3.2/3.3两条26点；本史诗仍in-progress，后两条backlog，没有开始3.2。原Goal进入史诗前的17条128点及“本次只授权3.1”为历史起点，不覆盖当前接受。

真实任命段完成：甲原member会话取得admin并实际审核/清单管理、保留本人登记边界；head仍原唯一ID1/version1。人工误用主管窗口/全局登记编号口述反向及补查原样保留，最终甲登记7、主管登记6，虚构副本停止。正式降级/交接、真实角色/归属周期、E1-R4余段及完整F7/全系统义务仍后续；Git六项/D22-01、O26-01、R1—R3和实验A原观察截止保持。

当前入口：[接受收口](../../evidence/acceptance/3.1/closeout.md)、[接受决定](../../evidence/acceptance/3.1/acceptance-decision.json)、[原最终汇总](../../evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)。


## 当前接受状态（2026-12-04，D-218；接续前述历史）

A在逐AC最终验收汇总后明确“接受故事3.2”（D-218）。M01—M15及M13分段补查完成，原评审round-02已独立关闭R32-01，新增待修产品问题0项；首评需修改/open及全部失败、澄清、补查原件保留。原生/规格done，本故事13点，累计19条149点；第二轮接受9条81点，剩3.3一条13点，仍backlog且未开始。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及真实交接/归属周期/E1-R4余段/完整F7/最终全系统义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。当前甲ID2 active/member、auth_version1、demotion_seq2，登记5/version1未结束；长资料ID4在补查明确任命后取消降级，仍admin/demotion_seq0，唯一head ID1/version1保持。虚构副本已停服、数据库保留；仅文档状态收口，源码/构建/规则/迁移/锁/Git索引保持。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不自动关闭史诗/冲刺/回顾。

E1-R4任命和降级真实联动已完成适用验收；真实head交接及归属周期仍留3.3，本次接受不自动授权3.3。

[接受收口](../../evidence/acceptance/3.2/closeout.md)、[接受决定](../../evidence/acceptance/3.2/acceptance-decision.json)。


## 当前开发状态（2026-12-04，D-219）

3.3完整实施规格已由A明确批准并继续，本次仅3.3。原子交接/失败留任/原H仍admin、真实角色/资格/归属周期、双方原会话/三类登记/完整F7/E1-R4及并发/回滚/旧页未知焦点/最新head重启开发自检完成。相关后端390/前端619/最终构建、两模式及相关回归通过；1099仅收集，不冒称全量。

3.3原生review/规格in-review；独立评审、本人0/18及接受空，累计接受19条149点保持，3.3的13点未接受。新人工副本最终版本预检一致、未任命/交接且已停止，旧失败/修前修后证据保留。Git六项/D22-01、O26-01、R1—R3、实验A至北京时间2026-12-07 19:56:03及全系统后续保持；不关闭史诗/冲刺/项目，不执行Git暂存提交推送或全系统收尾。以上先前backlog/只授权3.1等为历史时点。

[3.3逐AC报告](../../evidence/acceptance/3.3/report.md)、[后续全系统清单](../../evidence/acceptance/3.3/system-verification-checklist.md)、[独立评审交接](../../evidence/acceptance/3.3/independent-review-request.md)。


## 当前接受状态（2026-12-04，D-220；接续前述历史）

A在18项本人检查及逐AC最终验收汇总展示后明确“接受故事3.3”（D-220）。新聊天独立首评通过、有保留项，新增待修产品问题0；18/18本人操作符合各批预期，17项正式AC的人工/独立技术证据已对应。原生/规格done，本故事13点，累计20条162点；第二轮10条94点已全部接受，但史诗/冲刺/回顾/项目状态未关闭，全系统最终验收仍待后续任务。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及全系统/运行交付义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。当前虚构库唯一head为ID2/version4，原H ID1重审后active/member、auth_version1；H登记7已self结束，B登记8/version1未结束，原self/server_disabled终态保持。副本已停服、数据库保留；源码/构建/规则/迁移/锁/Git索引保持。无个人库/个人凭据/真实邮件/AutoDL或Git暂存提交推送，不自动执行全系统收尾。

本故事当期真实唯一交接、归属往返、资格/角色周期、完整F7及E1-R4适用接续已有独立技术与本人证据并接受；最终全系统FR/NFR及运行交付仍另验，不再把3.3真实交接当尚未开发，也不把单故事通过扩成全系统通过。

[接受决定](../../evidence/acceptance/3.3/acceptance-decision.json)、[收口](../../evidence/acceptance/3.3/closeout.md)、[原逐AC汇总](../../evidence/acceptance/3.3/manual-session-01/final-acceptance-summary.md)。


## 史诗3正式收口接续（D-223，2026-12-05）

A在完整提案展示后明确“确认收口，保留O26及其他边界”；本史诗及史诗回顾均done，结论accepted-with-open-items。二十条故事162点全部正式接受；第二轮正式结束，R1—R3均done，原历史快照由本段接续。O26继续open/root-cause-unknown、D-222仅课程风险接受、D22已有独立closed/verified；实验A至2026-12-07 19:56:03北京时间继续观察，不提前结算。现实核对、SM-2及课程门禁继续待证，项目不关闭。见[本史诗回顾](epic-3-retro-2026-12-05.md)及[第二轮收尾](../../evidence/sprints/sprint-2/closeout.md)。
