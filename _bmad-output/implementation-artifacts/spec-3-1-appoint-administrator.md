---
title: '3.1 任命有效成员为管理员并分担管理工作'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
story_key: '3-1-任命有效成员为管理员并分担管理工作'
baseline_commit: '158e915b3b7ca58f1384b9f9aef3e52a13867cf2'
context:
  - 'AGENTS.md'
  - '_bmad-output/project-context.md'
  - '_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="用户批准后锁定意图">

## Intent

当前只有初始head能管理。交付正式故事3.1全部15项AC及D-112：head从P09进入独立P12，同页核对有效普通成员并确认任命；目标沿原会话核实后分担成员/服务器管理，保留本人登记能力。

## Boundaries & Constraints

只改目标management_role；原ID、资格、资料、凭据、邮箱、三类登记及唯一head保持。复用目标revocation_seq/demotion_seq和head.version，锁内核对当前操作者及预期active/member；任命不增加这些值或auth_version。不新增版本字段、迁移、降级/交接能力、通知或自动重放。

顺序无子agent；仅虚构隔离库/MockSMTP，不读个人凭据、不真实发信/操作AutoDL。不改规则、不暂存提交推送；自检止于review，人工结果留空。Git六项、D22-01、O26-01及未来联动继续；实验A至2026-12-07T19:56:03+08:00，不提前结算。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期 |
| --- | --- | --- |
| 任命 | 原目标/active/member、两序号、head版本 | 锁内复核；仅角色保存admin |
| 取消/重复 | 关闭窗口/再次提交 | 取消无POST；重复409，不虚报新成功 |
| 无效/旧目标 | 无资格、已admin、自身、缺失、快照变化 | 409或缺失404；无写，重新核对确认 |
| 无权/伪造 | 非head、失效Cookie、CSRF/额外字段 | 401/403/422及既有CSRF错误；零泄露 |
| 竞争/故障 | 同/异目标、撤销两序、锁等待、中段异常 | 合法提交次序；共同回滚；忙碌503 |
| 旧页/未知 | 目标切换、晚响应、悬挂、网络失联 | 清无权内容；按原ID核对事实，不自动重放 |

</frozen-after-approval>

## Code Map

- `backend/app/services/administration.py`、`backend/app/data/administration.py`：扩展任命；保留bootstrap行为。
- `backend/app/services/auth.py`的require_scope、`data/database.py`的transaction：复用head授权、显式事务及关闭。
- `backend/app/__init__.py`：注册新接口及P12同源深链接；当前尚无任命API。
- `frontend/src/auth.js`、`api.js`、`membership-revocation.js`：复用身份代次/错误及同页确认模式，补足悬挂写入恢复。
- `frontend/src/components/MemberRevocationPanel.vue`：参考dialog焦点；复用styles及StatusNotice。
- `backend/tests/test_server_enabling_continuity.py`、`scripts/verify_server_enabling_runtime.py`：参考真实业务链及隔离运行；不得复制旧证据。

## Tasks & Acceptance

- [x] `backend/app/api/administration.py`（新）、上述administration服务/数据及`__init__.py`：head专属`/api/management/administrators`列表、`/:id`读取、`/:id/appoint`任命；白名单提交expected_head_version、expected_revocation_seq、expected_demotion_seq、expected_membership_status及expected_management_role；同快照授权读取，写锁后复核、只更新角色。
- [x] `frontend/src/administration.js`、`views/ManagementAdministratorsView.vue`（新）、`router.js`及`ManagementHomeView.vue`：P09仅head入口、P12同页选目标、确认取消/状态冲突/原ID未知核对，防旧响应倒退、悬挂和焦点丢失。
- [x] `backend/tests/test_administration*.py`（新）：正式权限矩阵、真实任命/撤销/身份/登记联动、独立连接并发/等待/回滚及第三连接全字段核对。
- [x] `frontend/tests/administration*.test.js`（新）：读取/写入/身份交叠、目标周期、未知、悬挂及不重放；按影响回归现有身份/管理/登记集。
- [x] `scripts/verify_administration_runtime.py`、`verify_administration_edge.mjs`、`administration_manual.py`（新）：新隔离前置、两模式Edge/重启、版本核对及限定PID启停；为人工保留未操作副本。
- [x] `scripts/run_administration_check.py`、`capture_administration_delivery.py`（新）：新日志保留失败/修复/重测；完整源码差异含新增全文、真实基线/索引及SHA-256，排除既有本地项，不递归封存。
- [x] `evidence/acceptance/3.1/`、`README.md`、本规格、`sprint-status.yaml`及`sprint-2/progress.md`：逐AC证据、未执行/影响、三项一批指南、新聊天独立评审请求和清楚返回位置；送审in-review/review，不代填人工或加接受点。

以下映射完整引用正式epics AC-3.1-01—15，不能以摘要缩减原文：

| AC | Given / When / Then验收 |
| --- | --- |
| 01—03 | H与已审核M有效，选择/取消/确认/重复或目标失效时，仅合法确认改原M角色；错误无写、head及其余字段不变。 |
| 04—05 | M保留任命前会话，真实任命后核实，可实际审核并管理清单；其他身份直读/写P12拒绝，原共享权限分别保持。 |
| 06—08 | 独立连接同时任命或与真实撤销/改密竞争时，同目标一次、异目标均可；锁后重验资格/角色/两序号/当前head及归属版本，旧请求拒绝。 |
| 09—11 | 真实三类登记存在，任命及关联/邮箱/密码维护后，登记完整保持；原会话admin只写本人登记，实际审核/资料/撤销边界不被角色夹带绕过。 |
| 12—14 | 提交前故障/忙碌或响应不明、切目标/切回/旧响应时，回滚或准确核对；不自动重放；真实Edge键盘/长文本/焦点/窄窗可用。 |
| 15 | 两模式完成真实任命→原会话分担管理→本人登记链并重启后，角色/唯一head/原归属持久；E1-R4仅任命段。 |

## Implementation Notes

2026-12-04按D-213顺序无子agent实施。仅目标management_role写入；D-112原字段锁内复核，P12/原会话管理及真实身份/服务器/三类登记联动已验证。没有迁移、依赖或规则变化。runtime-01发现真实createAuth清账号/权限过渡被误判失权，修正并补真实客户端/同步监听测试；未知、悬挂、晚响应、角色旧读及交互焦点保护均两模式重测。后端当时全套932通过，后加三项专项去重935；最终分层收整后任命/bootstrap90项通过；前端540/构建、runtime-04最终两模式Edge及各自重启、人工新副本预检通过。失败保留，独立评审和人工为空，见[逐AC报告](../../evidence/acceptance/3.1/report.md)。

## Spec Change Log

## Review Triage Log

## Design Notes

无待用户裁决的需求空白；涉及多层及新公开入口，走完整规格。现有字段足够，无结构迁移或外部副作用。测试可构造隔离角色/head周期核对旧快照，但须标明隔离前置；真实降级/交接周期由3.2/3.3补验，不以fixture冒称完成。

## Verification

- 项目`.venv`执行pytest；适用排除逐项列原因及影响，Git原六项不执行，不把排除算通过。
- 空npm配置运行前端测试及build；改变身份共用模块时扩展相应回归。
- 真实稳定Edge记录版本，开发代理/演示同源、1280×720/100%、1440及窄窗；覆盖确认取消、原会话授权、焦点、旧页/在途/悬挂/未知结果，逐模式重启核对。
- 任命竞争不替代NFR-2三类30轮；根据实际变更选择复用或重测，保持正式断言。NFR-1用真实共享数据及有效成员对照。


## R31-01开发修复接续（D-214）

首轮独立评审需修改，R31-01 P2/open；本轮只修页面异步焦点收尾，不改变冻结意图、接口、数据库、当前授权或任命快照。焦点收尾须同时通过模型操作及已核实epoch、页面生命周期、后续用户活动及DOM当前焦点检查；正常错误返回false仍可定位，身份恢复不与自动加载竞争，活动后保留许可读取而不强移焦点。

修前原探针两模式四项失败保留；开发修复和实际DOM回归见[修复报告](../../evidence/reviews/3.1/fix-001/report.md)，等待[原评审复验](../../evidence/reviews/3.1/fix-001/recheck-request.md)，不自行关闭。保持in-review，人工与接受空；原932/935/90口径及其原证据不回写，后端本轮未全量重跑。


## 2026-12-04正式接受接续（D-215）

在完整冻结规格不变的前提下，原评审round-02已独立关闭R31-01、无新增待修产品问题；A在新版虚构隔离副本完成15项本人检查及必要补查，并在最终逐AC汇总后明确“接受故事3.1”。本规格与原生状态同步done，累计18条136点，余3.2/3.3两条26点；先前review/open/人工空的段落是原阶段历史，不回改原失败或等待接受汇总。

接受依据：[接受决定](../../evidence/acceptance/3.1/acceptance-decision.json)、[收口](../../evidence/acceptance/3.1/closeout.md)、[逐AC汇总](../../evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)、[本人差异及补查](../../evidence/acceptance/3.1/manual-session-01/manual-results.md)、[独立复验](../../evidence/reviews/3.1/round-02/report.md)。正常选择/任命/取消/纠错焦点由本人操作，精确晚响应与焦点竞争引独立实际DOM证据。源码/构建不变，不重新跑同字节产品测试，不把935收集写为全量通过。

Git六项未执行、D22-01 medium/defer/open、O26-01 root-cause-unknown、R1—R3及未来正式降级/交接/E1-R4/F7/全系统义务保持。实验A观察至2026-12-07T19:56:03+08:00不提前结算；不开始3.2或Git暂存提交推送，不自动关闭史诗/冲刺。
