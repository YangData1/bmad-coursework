---
title: '3.2 降级管理员并立即收回管理权，保留成员能力'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
story_key: '3-2-降级管理员并立即收回管理权-保留成员能力'
baseline_commit: '323820e704002d5b372215d0295cd0c61606a21c'
baseline_branch: 'main'
context:
  - 'AGENTS.md'
  - '_bmad-output/project-context.md'
  - '_bmad-output/planning-artifacts/epics.md'
  - '_bmad-output/implementation-artifacts/epic-3-context.md'
  - '_bmad-output/implementation-artifacts/sprint-2-plan-v1.1.md'
---

<frozen-after-approval reason="用户批准后锁定意图">

## Intent

实现正式故事3.2全部17项AC及D-112：当前唯一主管理员在P12核对并确认降级其他管理员；原会话立即失去管理权，清除旧管理内容，经P01提醒后免密码继续P06共享和本人登记。

## Boundaries & Constraints

唯一业务写入为原目标management_role=member与demotion_seq+1，同一短事务共同提交。锁后核验操作者当前登录版本/active/head、head.version，以及目标原ID/active/admin/非head/revocation_seq/demotion_seq。保留资格、auth_version、revocation_seq、head指向/版本、资料、申请、密码、邮箱、服务器和全部登记；不新增版本字段、迁移、角色表、邮件、推送、轮询或3.3交接功能。

提醒确认只确认实际展示的既有序号快照；旧ack不得吞掉新事件或覆盖新身份。当前资格撤销/改密优先按各自分支；重新任命后不以历史降级误报当前member。不把一般403当成身份事件。未知结果按原ID核对当前事实，不重放POST或自动换新快照。

顺序无子agent，仅虚构隔离库/MockSMTP，不读个人库或凭据、不真实发信或操作AutoDL。不改规则、不暂存提交推送；开发止于review，独立评审和本人验收留空，接受量仍18条136点。Git六项、D22-01、O26-01、未来联动及R1—R3继续；实验A仍观察至2026-12-07T19:56:03+08:00，不提前结算。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 结果与错误 |
| --- | --- | --- |
| 确认/取消 | 原目标与五项预期快照 | 取消无POST；合法确认仅角色与降级序号改变 |
| 无效/重复/旧周期 | head、非active/admin、旧序号/归属 | 409无写；不存在404；刷新后重新明确确认 |
| 无权/伪造 | 非head、失效Cookie、CSRF、额外字段 | 401/403/422或既有CSRF错误；零无权详情 |
| 竞争/故障 | 排队失权、同/异目标、中段异常、忙碌 | 锁内重验；同目标一次、异目标可各成；回滚或503 |
| 旧页/悬挂/晚响应 | 新核实、目标切换、后续用户活动 | 清无权数据，旧响应不回填、不抢焦点；保留许可读取 |
| 提醒/成员继续 | 展示快照、旧ack、再次任命/降级 | 仅确认所见；P01正确分支；降级继续免密码到/servers |

</frozen-after-approval>

## Code Map

- `backend/app/api/administration.py`、`services/administration.py`、`data/administration.py`：复用3.1目标读取、五字段白名单、head授权及事务；增加`POST /api/management/administrators/:id/demote`，成功返回原目标/归属与明确降级结果。
- `backend/app/services/auth.py`：现context已区分当前member降级，但ack空体会确认请求到达时最新计数，须补实际展示快照。复用Cookie既有seen计数，禁止新增权限版本。`backend/app/api/auth.py`沿原接口。
- `frontend/src/administration.js`、`views/ManagementAdministratorsView.vue`：扩展同页降级、原目标确认及未知核对；保留3.1操作/epoch/owner/目标及已核实身份保护。
- `frontend/src/auth.js`、`views/LoginView.vue`、`App.vue`、`api.js`：检查身份代次、P01路由/确认竞争；现继续按钮去/account，须按正式降级分支去/servers。必要时修正共用守卫，保持其余本人事务路径。
- `frontend/src/action-focus.js`：复用R31-01已独立关闭的操作/生命周期/活动/当前DOM焦点保护；确认渲染、提醒ack及恢复核实也不得让旧收尾夺焦点。
- `backend/tests/test_administration*.py`、`test_auth.py`、`test_membership_revocation.py`及各真实业务helper：复用真实3.1任命/审核、文件库独立连接overlap与第三连接snapshot；不以SQL改角色代替正式任免。
- `scripts/verify_administration_runtime.py`、`verify_administration_focus_runtime.py`、`administration_manual.py`：借用隔离副本/CLI/API/稳定Edge/限定PID机制；新建3.2入口及新证据，不复制旧故事结果或操作旧人工库。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/administration.py`：降级服务、白名单及成功/冲突反馈；角色与序号共同提交、唯一head防护、失败共同回滚。
- [x] `backend/app/services/auth.py`、`frontend/src/auth.js`：context提供所展示提醒快照，ack校验且只推进相应已见值；防未来/伪造快照、旧ack吞新事件和晚响应覆盖。同步`backend/tests/test_auth.py`、`test_membership_revocation.py`及`frontend/tests/auth.test.js`等原调用方，保留撤销/改密语义。
- [x] `frontend/src/administration.js`、`views/ManagementAdministratorsView.vue`、`views/LoginView.vue`及必要共用身份入口：降级确认/取消/反馈，清无权管理内容、P01提醒、成员继续；保留当前正常错误定位及R31-01焦点保护。
- [x] 新`backend/tests/test_administration_demotion.py`、`test_administration_demotion_concurrency.py`、`test_administration_demotion_continuity.py`：逐AC权限/快照/周期、真实管理与本人写入两序、故障/忙碌、三类登记/身份维护/NFR/重启。
- [x] 新`frontend/tests/administration-demotion.test.js`、`auth-notice-snapshot.test.js`及受影响原测试：真实auth模型配合状态模型，覆盖悬挂、目标切换、核实失败恢复、旧响应、ack竞争和当前身份不倒退；实际DOM另由Edge验证。
- [x] 新`scripts/verify_administration_demotion_runtime.py`、`verify_administration_demotion_edge.mjs`、`administration_demotion_manual.py`：新虚构前置、真实3.1任命后正式降级、两模式/重启/在途与焦点矩阵；新人工副本版本和角色预检后限定停服。
- [x] 新`scripts/run_administration_demotion_check.py`、`capture_administration_demotion_delivery.py`：命令/版本/源码指纹、新标签日志、失败修复重测、真实基线完整差异及新增全文，既有17份本地日志/缓存保留排除；不递归ZIP或重复大封存。
- [x] `evidence/acceptance/3.2/`、本规格、`README.md`、`sprint-status.yaml`和`evidence/sprints/sprint-2/progress.md`：逐AC证据/准确执行数/排除影响/剩余义务，三项一批指南及新空白聊天独立评审请求；自检就绪才in-review/review。

下表是逐项执行索引，完整验收权威仍为`epics.md`故事3.2原文，不能按摘要减少断言。

| AC | Given / When / Then |
| --- | --- |
| 01 | Given真实任命M且H当前head；When P09→P12选择/取消/确认；Then完整原账号及平台关联、前后角色/保留影响可见，取消无写、确认不串目标。 |
| 02 | Given五项快照匹配；When锁内降级；Then仅角色与demotion_seq+1，第三连接全字段核对其余数据/head不变，读取不再递增。 |
| 03 | Given head本人/普通成员/无资格/缺失或旧快照；When降级；Then head受保护，409或404、零写，重新核对确认。 |
| 04 | Given真实敏感数据及head对照、各无权身份；When直读/写、伪造或缺错CSRF；Then拒绝且不泄露，许可成员共享仍可读。 |
| 05 | Given真实降级已提交、原admin Cookie不变；When旧管理读写；Then成员审核/撤销/关联及清单新增/修正/停用/启用均拒绝，本人context仍有效；未交付交接接口只验证拒绝，不实现3.3。 |
| 06 | Given当前active/member及未见降级；When启动/路由/切回/pageshow/操作前核实；Then先清管理内容/旧响应再P01提醒，关闭留安全入口，继续免密码到P06，ack只认所见，重登不重复旧事件。 |
| 07 | Given真实未结束/self/server_disabled及多成员记录；When降级后读取、本人创建/更新/结束或改他人；Then原数据保持、本人合法可用/唯一规则不变、他人拒绝。 |
| 08 | Given独立请求连接同一文件库；When同目标并发/重复与异目标降级；Then同周期仅一次+1，重复409，异目标各成功，第三连接核对head/登记不变。 |
| 09 | Given真实任命后七类管理写入前置；When各控制管理先提交/降级先提交且管理等待；Then前者完整保留，后者锁后403零写，停用/共同关闭不半保存。 |
| 10 | Given合法本人创建/更新/结束；When各与降级按两序重叠；Then仅降级不失去成员写权，按原登记规则提交、最终member，响应不恢复管理导航。 |
| 11 | Given真实admin及三类记录；When先撤销被拒，正式降级后另行撤销→原账号重申→拒绝补正→获批；Then各权限正确、仅member恢复、原归属终态保留。 |
| 12 | Given已降级原会话；When真实关联/Mock邮箱/找回维护及随后撤销；Then资料当前、角色/head/登记保持，只有改密废旧登录，提醒按当前失效范围分支。 |
| 13 | Given合法降级；When仅角色写后、序号写后提交前分别故障及独立持锁超时；Then共同回滚、原admin/序号保持或503，未知不假报确定结果。 |
| 14 | Given真实任命/降级多周期与撤销再获批；When重放旧任命/旧降级/旧ack；Then两序号拒旧角色请求，ack不吞新事件，再任admin不误报member，head不变。 |
| 15 | Given悬挂/丢响应、切M→N、旧管理响应及新身份核实；When恢复或旧响应晚到；Then按原ID核对、不重放/串目标/倒退权限/回填无权数据；后续活动及新核实后不抢焦点，失败可重试。 |
| 16 | Given稳定Edge、长文本及不同窗口；When键盘确认/取消/Tab/Escape及提醒继续；Then焦点进出/背景隔离/文字完整、当前错误可定位，白名单/no-store/无敏感持久存储。 |
| 17 | Given隔离真实前序与唯一head；When开发代理/构建同源完整流程和各自重启；Then原账号member/正确序号持久、共享及本人业务可用、逐项证据齐备；真实交接/F7余段仍留3.3。 |

## Implementation Notes

2026-12-04用户明确“批准并继续，保留完整规格”。批准前重读文件与规划指纹一致，冻结意图保持；按完整规格顺序直接实施，用户禁止子agent及Git暂存优先于技能默认交接/暂存步骤。基线保持323820e704002d5b372215d0295cd0c61606a21c/main。

已实现原目标降级及D-112锁后当前授权/目标快照、角色与序号共同保存；P12普通确认/取消/未知核对与R31-01焦点保护保持。本人context签名快照复用既有计数，ack只确认所见并重新核实当前身份；P01免密码继续/模态内失败重试、旧管理/旧ack晚响应保护及实际本人登记操作完成，无迁移/依赖/规则变化。签名不是新增权限版本，不改变auth_version职责。

后端适用全套995实际通过，最终专项64通过，最终只收集999/去重覆盖999，不冒称一次999全量执行；前端572/最终构建、最终两模式各16组Edge/各自重启、原R31-01两模式34组焦点及原密码重置两模式/重启通过。新人工副本匹配最终源码/构建，未任命/降级，预检业务数据不变且已停服，A0/15/接受空。失败与修复重测原样保留，详见[逐AC报告](../../evidence/acceptance/3.2/report.md)、[准确计数](../../evidence/acceptance/3.2/verification-summary.json)及[失败历史](../../evidence/acceptance/3.2/failure-history.json)。

按用户要求止于review/in-review，不启动step-04默认评审子agent或冒称独立评审，不执行自动done收口；新空白聊天独立评审请求已提供，冻结意图不变，Git索引/保护文件/17份既有排除项核对保持。累计接受18条136点，3.3仍backlog，Git六项/D22-01/O26-01/R1—R3/实验A原截止及后续交接义务保持。

## Spec Change Log

## Review Triage Log

## Design Notes

无待用户裁决的需求空白。多层身份/提醒与真实并发影响较大，走完整dispatch规格。现有数据结构足够，无迁移/数据删除/部署/外部副作用。具体API错误名及提醒快照字段在实施中一致细化，不改变契约权限或增新用户步骤。

3.1真实降级周期回归由本故事补齐；head归属真实交接周期仍留3.3。提醒ack协议变化须同步原调用方和运行探针，不能以降低断言消除旧测试失败。旧Cookie响应覆盖的风险需用真实并发与后续context核对，不能仅断言前端变量。

## Verification

- 根目录项目`.venv`运行适用pytest，沿公共隔离前置，Git六项不执行；旧迁移用例是否适用按D22-01及真实命令逐项披露，不把排除计通过。新增与原相关测试先执行，再按共用auth影响完成必要回归。
- 空npm配置/独立缓存运行前端测试和build；共用身份/提醒改变须验证原撤销/改密/登录/退出/邮箱、任命和各业务旧页，不机械重跑无关集；仅收集与实际执行分列。
- 独立请求/连接/写锁屏障/第三连接核对管理七类及本人三类两序、同异目标、目标周期、等待权限变化和两阶段故障回滚。NFR-1有真实共享数据与有效成员正向对照；NFR-2沿三类各10轮，按受影响范围复用或重测并指明证据。
- 记录真实稳定Edge/Python/SQLite/锁与源码摘要；两模式各自重启，1280×720/100%、1440和窄窗，实际DOM焦点、悬挂/晚成功/晚失败、身份恢复/后续活动/卸载、P01旧ack与免密码继续，不以截图替代操作。
- R1每批最多三项，明确窗口/角色/完整动作/预期/差异反馈；R2验收前核对版本、未操作的新副本、角色/三类登记及限定启停；R3给绝对目录、新独立聊天/参与关系、准确提示和返回本聊天位置。人工及独立结论不预填。

## 规划核对记录

已完整读取根AGENTS.md及项目规则主文，顺序加载bmad-build渲染工作流；用户禁止子agent优先。原始epics 3.2/D-112、相关PRD/架构/技术/UX、验证/运行合同、第二轮计划及R1—R3、3.1规格与接受/独立焦点修复已核对；缓存不代替原文。

当前HEAD及本地origin/main均为完整基线323820e704002d5b372215d0295cd0c61606a21c，标题feat: appoint active members as administrators；未联网核验远端服务。开始时已跟踪差异/暂存为空，17份未跟踪项全部在用户指定四组排除内；初始索引、270份源码和规则/迁移/锁及排除项摘要见`evidence/acceptance/3.2/before-state.json`。此时只新增规划材料，未实施或执行产品测试，3.2仍backlog；当前规格待检查点批准。

## R32-01原开发修复接续（D-217）

首评发现P2 R32-01并判“需修改”：旧ack悬挂时，全局布尔标记挡住新核实后的合法确认/关闭及免密码继续。A转交原开发聊天处理，冻结规格意图不变。本次只把在途ack绑定既有operation及本次对象，自己的补核实阶段仍防重复，旧finally不解除新ack；未加角色/登录版本、未改后端或所见签名快照，不自动重放。

修前原模型和两模式Edge复现，新增10项红测保留；首修后补核实防双击另有10通过/1失败并修正，最终原572+新增11共583前端/构建通过。最终两模式新DOM各9组证明旧Promise仍悬挂即可完成新确认/关闭，覆盖晚成功/失败、新旧先后、防重复/旧finally及焦点；原降级流程各16组/重启和密码重置两模式/重启通过。后端同字节复用原首评真实999全量，本次未重跑，不改写原开发995/64/去重999口径。

修复只做开发自检，不自行关闭R32-01；原首评需修改/open和原410开发证据均原字节保持。最新完整故事/修复增量/原字节指纹见[修复交付](../../evidence/reviews/3.2/fix-001/delivery/manifest.json)，[修复报告](../../evidence/reviews/3.2/fix-001/report.md)与[交回原评审复验](../../evidence/reviews/3.2/fix-001/recheck-request.md)。新人工副本匹配最终构建/源码、未任命降级、预检不改库且已停服；人工0/15/接受空。继续review/in-review、18条136点、3.3 backlog，Git六项/D22-01/O26-01/R1—R3和实验A原截止保持；无Git暂存提交推送、子agent、个人库/凭据/真实邮件/AutoDL操作。


## 正式接受收口（2026-12-04，D-218）

A在逐AC最终验收汇总后明确“接受故事3.2”（D-218）。M01—M15及M13分段补查完成，原评审round-02已独立关闭R32-01，新增待修产品问题0项；首评需修改/open及全部失败、澄清、补查原件保留。原生/规格done，本故事13点，累计19条149点；第二轮接受9条81点，剩3.3一条13点，仍backlog且未开始。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及真实交接/归属周期/E1-R4余段/完整F7/最终全系统义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。当前甲ID2 active/member、auth_version1、demotion_seq2，登记5/version1未结束；长资料ID4在补查明确任命后取消降级，仍admin/demotion_seq0，唯一head ID1/version1保持。虚构副本已停服、数据库保留；仅文档状态收口，源码/构建/规则/迁移/锁/Git索引保持。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不自动关闭史诗/冲刺/回顾。

[接受决定](../../evidence/acceptance/3.2/acceptance-decision.json)、[收口](../../evidence/acceptance/3.2/closeout.md)、[完整逐AC汇总](../../evidence/acceptance/3.2/manual-session-01/final-acceptance-summary.md)。冻结规格意图保持原字节；以上开发/修复阶段review、人工空及问题open为当时历史，不回写。
