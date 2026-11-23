---
title: '故事1.4：管理员核对申请并反馈审核结果'
type: feature
created: '2026-11-23'
status: done
accepted_at: '2026-11-24T02:03:02.094483+08:00'
route: dispatch
review_loop_iteration: 0
baseline_commit: 289a9a443a31e95a308a2eacaad70b3f2e02b939
story_key: 1-4-管理员核对申请并反馈审核结果
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="A明确委托完整正式故事并授权常规实现测试；沿用批准契约">

## Intent

实现[正式故事1.4](../planning-artifacts/epics.md#故事14管理员核对申请并反馈审核结果)的11项AC：当前管理者在P09→P10选申请，同页人工核对并通过或反馈原因；申请人在P04/P05读取实际结果、补正重提和重新核对。

## Boundaries & Constraints

取锁后重验当前权限、pending、版本和平台独立唯一；通过同事务写profile、active/member和approved，拒绝保留资格/profile。只普通成员，不改稳定ID、邮箱、凭据、登录版本或head。草稿不当已核对资料；旧请求不覆盖新版本。

复用T-02真实CLI，正常前置经原注册/登录/申请，全部虚构隔离库/MockSMTP。异常fixture另标。个人库只读核对不初始化，不真实发信，无秘密入证据。保留原迁移0001—0004、锁及SQL LF；已有结构满足契约，无新增迁移需要。

不实施1.5/1.6/1.7/2.1或史诗3；候选冻结。顺序无子agent，不暂存提交推送；开发自检后review，不代填人工接受。精简证据不递归历史材料。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期 | 错误处理 |
| --- | --- | --- | --- |
| 管理读取 | 当前admin/head，真实pending | 列表及选中目标/版本/已验证邮箱/当前资格/profile | 加载、空、失败分别表达；无权零详情 |
| 通过/拒绝 | 当前pending/版本一致、人工已核对 | 通过原子三对象；拒绝必填原因且无权限/profile变化 | 422/409/401/403/503稳定code |
| 旧请求/竞争 | 双审核、补正两序、平台竞争、等待失权 | 一份胜者、旧请求拒绝，第三连接核对 | 不覆盖新内容、不泄露占用者 |
| 故障/未知 | 写中断、锁超时、响应丢失 | 共同回滚；未知先读目标申请/资格/profile | 不自动重放、不假报成功/失败 |
| 联动/旧页 | 原会话获批、拒绝补正、切目标/失权/晚响应 | P04/P05当前一致，旧提示清理 | 失权清管理资料，失败可核对 |

</frozen-after-approval>

## Code Map

- `backend/app/services/auth.py`：require_scope在同事务授权，identity白名单、正常head校验；`data/database.py`唯一事务负责人。
- `backend/app/{api,services,data}/membership_review.py`：新增审核族；复用membership查重/本人快照，不调用bootstrap授管理员方法。
- `backend/migrations/0003_membership.sql`和0004：现有版本/原因/元数据/profile唯一及head防护已够用，保持原字节。
- `frontend/src/{auth,api,membership}.js`：保留context补核实、identity代次、IDNA与旧提示修复；新增审核状态模块和P09/P10视图，App/router接入口。
- `scripts/verify_bootstrap_runtime.py`、`verify_runtime.py`：复用隔离副本、MockSMTP、真实CLI/进程工具；新脚本不得读个人配置。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/membership_review.py`及工厂：管理列表/详情/审核、白名单、短事务三对象及异常。
- [x] `frontend/src/membership-review.js`、`views/Management{Home,Members}View.vue`、App/router/styles/Account：正式同页流程、人工核对提示、目标保护/未知结果/失权清理。
- [x] `backend/tests/test_membership_review*.py`及前端测试：矩阵、独立请求/连接屏障及第三连接、两序/故障/回归。
- [x] `scripts/verify_review_*`：隔离原API→T-02 CLI→正常两种模式Edge、键盘/长文本/未知/旧响应与持久化；人工可复现前置。
- [x] `evidence/{acceptance,reviews}/1.4/`、README/度量/当前冲刺：逐AC、未执行、人工指南、新评审请求、完整源码差异含新增文件/指纹及大小，停review。

Given正式故事前置，When执行AC-1.4-01—11及1.3接续，Then记录真实响应与落库；未引入的撤销/登记/任免联合段保留待后续。

### Review Findings

首轮新聊天独立评审：**需修改**。聊天 `01a20805-5805-7dd1-887d-633c743a0bb4`，真实基线 `289a9a443a31e95a308a2eacaad70b3f2e02b939`。仅记录，修复0项；保持in-review/review，人工检查与接受留空。

- [x] [Review][Patch][P2] S14-REVIEW-001：确定拒绝后核对同一申请丢失已填写原因 — `frontend/src/membership-review.js:85`；真实写锁503/Edge与响应式反例已确认。
- [x] [Review][Patch][P3] S14-REVIEW-002：身份核实时空账号触发未捕获Promise异常 — `frontend/src/membership-review.js:76`；真实Edge及模型均确认，未观察到持续卡死。
- [x] [Review][Patch][P3] S14-REVIEW-003：P10缺少管理导航选中标识 — `frontend/src/App.vue:58`；P09正向对照与P10截图已确认。

- [x] [Review][Patch][P2] S14-REVIEW-004：列表重选同一账号把旧审核草稿套入补正后的新版本 — `frontend/src/membership-review.js:50`；本轮两模式真实v1→503→恢复→拒绝/补正v3→重选/手动保存v4确认。

完整来源、触发、证据、影响与建议：[独立首轮报告](../../evidence/reviews/1.4/round-01/report.md)及[findings.json](../../evidence/reviews/1.4/round-01/findings.json)。Rejected：无。

## Implementation Notes

用户已明确授权上述正式范围，覆盖技能默认再批准、子agent和自动done流程；内联顺序实施，新聊天独立评审另交。无未决业务/架构冲突；普通审核按AC-09/UX页内提交，不新增确认弹窗。前置接受记录和当前工作区已核对，规则历史不替代当前记录。

开发自检完成：301后端/91前端、构建、两种正常模式真实API/CLI/Edge联动及重启、注册/IDNA/本人申请/登录精确context回归通过。三项实际开发问题修复和各轮失败保留；不是新聊天独立评审，不标done，不计8点。个人库实际只读为迁移1/2且无head，未改。完整逐AC及源指纹见[开发报告](../../evidence/acceptance/1.4/report.md)、[新评审请求](../../evidence/reviews/1.4/new-review-request.md)。

## Spec Change Log

## Review Triage Log

2026-11-23T19:12:25.614607+08:00 S14-ROUND-01：3项open（P2×1/P3×2），独立顺序评审，未修复；后端301/前端91及既有隔离流程通过，新增真实反例证明需修改。保持review，A检查及接受不代填。


## Verification

`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`，隔离两模式真实Edge及原注册/登录/本人申请/精确context回归。人工接受及新聊天评审尚待执行。

## 2026-11-23 fix-001开发修复接续

A明确委托修复S14-REVIEW-001/002/003，原首轮需修改不改、原报告/反例原字节保持。产品只改membership-review.js和App.vue，新增真实createAuth同步watch反例/边界测试及隔离Edge探针。确定拒绝后的主动重核只在同一有权身份/目标/pending版本恢复未保存原因，版本/状态改变清旧草稿，不自动重放；临时空账号不放行allowed，P09/P10按管理meta高亮。真正暂停/换账号/失权/目标切换/晚响应仍清理，未知仍先读三对象。

修复前新增反例91通过/4失败、实际Edge真实503/空账号/导航三项复现；修后104前端、35后端审核、构建、两模式针对性Edge及原审核完整运行/重启、两路径登录准确context通过。目标暂读失败后再次核对的同一恢复遗漏有103通过/1失败，修复重测另存；新增工具对合法获批资料误断言也保留。见[fix-001报告](../../evidence/reviews/1.4/fix-001/report.md)及[原评审复验请求](../../evidence/reviews/1.4/fix-001/recheck-request.md)。

上方首轮三项勾选仍留空，表示尚待原评审独立关闭；开发已修复不代填关闭。规格in-review/原生review、人工接受空、累计23点保持；同一开发聊天不增加会话/同一PC事件不重计。个人库未读写、真实邮件0，未开始1.5或其他后续，不自动Git写入。

2026-11-23T20:37:28.721134+08:00 最终追加边界复核：本次retry改动引入首次无旧owner恢复遗漏，新增104通过/1失败反例后修复，最终105前端/构建/edge-after-03两模式通过；此前104及delivery-01为原时点。最新交付delivery-02、fix-only-02.patch；原失败/早轮捕获保留，仍待原评审关闭，不增会话/PC计数或人工接受。

2026-11-23T20:40:00.630727+08:00 最终差异工具修复：仅修复补丁使用LF原字节生成，fix-only-03.patch已实际重放；旧补丁/失败保留，最新交付delivery-03。三项产品仍待原评审关闭，首轮需修改/105前端/35后端审核/两模式Edge/23点保持。


## 第二轮独立复验接续

2026-11-23T23:42:58.775964+08:00 原评审聊天完成round-02：原001—003逐项通过并关闭，原勾选仅表示本轮技术关闭，首轮report/findings保持原字节与需修改。相关状态检查新增P2 S14-REVIEW-004 open，未修复：同账号新版本经列表select仍带旧决定，真实手动保存为v4；整体仍需修改。105前端/35相关后端/构建、两模式修复Edge和完整审核runtime、两路径准确context通过，不抵消新反例。

[复验报告](../../evidence/reviews/1.4/round-02/report.md)、[原项关闭](../../evidence/reviews/1.4/round-02/finding-resolution.json)、[新问题](../../evidence/reviews/1.4/round-02/findings.json)。规格in-review/原生review不变，人工检查及接受空，累计23点；不计8点、不开始其他故事或Git写入。


## 第二轮反馈开发修复接续（fix-002）

2026-11-24T00:01:04.755551+08:00 故事1.4 fix-002：接续原评审round-02新增P2 S14-REVIEW-004，草稿绑定账号/申请版本/当前资格，所有目标快照统一核对；同版本保留，版本或状态变化清旧决定/原因/字段并要求重新核对。新增反例修前106通过/7失败，修后最终117前端/构建、两模式真实503→恢复v1→另一会话拒绝→本人补正v3→列表重选清旧草稿、空决定不POST及人工重新填写保存v4通过；原三项修复Edge与原审核正常链路/重启两模式回归通过。系统Python缺依赖的工具失败及虚拟环境重跑、新反例和原历史全部保留。004仅开发自检通过，待原评审独立关闭；原001—003已关闭、首轮及第二轮需修改不回写。规格in-review/原生review，人工检查/接受空，2会话/累计PC7/ADR0和已验收23点保持；个人分钟/等待/消息数缺测留空。不读写个人库、真实邮件0，不开始下一故事或Git暂存提交推送。交接evidence/reviews/1.4/fix-002/recheck-request.md，最新完整差异delivery-01，修复增量fix-only.patch。

S14-REVIEW-004原待办不勾选；本轮没有新的独立评审结论。冻结批准块、原状态和AC不变。


2026-11-24T00:06:46.232070+08:00 故事1.4 fix-002最终边界接续：交付核对发现本轮新增的retry新版分支清草稿后未重绑当前pending版本，重新填写也被拦住；新增118项中117通过/1失败后修复，最终118前端/构建通过。两模式retry真实新版→新填写手动保存、004列表重选最终重测、原三项Edge及原审核完整runtime/重启最终重测均通过。原117项及delivery-01/report.md/final-checks.json是较早时点，全部保留；最新report-02.md/recheck-request-02.md/fix-only-02.patch/delivery-02/final-checks-02.json。本次边界遗漏属于004同一草稿归属修复的开发修正，不独立关闭004、不重复PC/会话。首轮/第二轮需修改、原三项关闭、review/in-review、A检查接受空、23点/2会话/PC7/ADR0保持；个人工时/等待空，个人库/真实邮件/下一故事/Git写入0。


## 第三轮独立复验接续

2026-11-24T00:16:28.629901+08:00 原评审聊天完成round-03，S14-REVIEW-004独立复验通过并关闭；列表重选及retry读取新版均清旧决定/原因、提示重新核对，空决定无POST，重新填写后实际手动保存v4；同版本保留输入。118前端/构建、两模式原004/新增retry边界、原001—003保护和正常审核runtime/重启通过，未发现新增产品问题。未重跑后端35/301、IDNA及准确登录context专项，不冒称本轮执行。

[第三轮报告](../../evidence/reviews/1.4/round-03/report.md)、[关闭004](../../evidence/reviews/1.4/round-03/finding-resolution.json)。原首轮和第二轮需修改、原三项关闭及全部历史原件保持。全部评审问题现已技术关闭；规格in-review/原生review、A本人检查/接受空、累计23点及冻结1.7/2.1保持，不自动进入下一故事或Git写入。


2026-11-24T00:31:43.406428+08:00 A明确开始1.4隔离人工检查，每批最多三项。已核对原人工M-01—M-12全空，当前已记录本人完成0；另建第三轮复验代码的隔离副本（旧构建与当前不一致，旧副本保留），原API五账号/MockSMTP+T-02真实CLI，无审核状态fixture。新入口evidence/acceptance/1.4/manual-session-01/start.py，说明manual-check-guide-02.md；启动机器自检通过但未算A结果，8014留给本人启动。第一批M-01—M-03待反馈；M-13—M-15追加覆盖原因保留、新版清草稿与重新填写、身份核实，导航在M-03覆盖。仍review/in-review、A接受空/23点、2会话/PC7/ADR0；个人工时/等待缺测空，个人库未读写/真实邮件0，不开始1.5或Git写入。


2026-11-24T01:57:54.224786+08:00 故事1.4人工M-01—M-15已逐批收到A符合预期反馈，重点原因保留/新版清草稿及重填/身份核实/管理导航均有本人确认，原误操作定位和指导遗漏/补查及锁释放历史保留。产品源码与第三轮复验保持一致，四项产品问题已独立关闭。最终验收汇总evidence/acceptance/1.4/final-acceptance-summary.md，等待A单独明确是否接受；不是接受或done，review/in-review、accepted_at空、累计23点/2会话/PC7/ADR0保持。未重跑既有测试套件；人工正常demo隔离/MockSMTP，真实邮件0，个人库未读写，未开始1.5/冻结候选或Git写入。

## A明确接受与最终收口

2026-11-24T02:07:44.710073+08:00 A在最终验收汇总后明确回复“接受故事1.4”；接受首次可靠观测2026-11-24T02:03:02.094483+08:00，非消息发送/点击精确时刻。M-01—M-15均有本人反馈，四项产品评审问题已独立关闭，执行规格与原生状态同步done，本故事8点、累计31点。首轮/第二轮需修改及全部历史保持原样；上文review/待接受均为原时点事实。产品源码不变，本轮只同步接受/状态/文档并机械核对差异，不重跑产品测试或冒称新评审。

[接受决定](../../evidence/acceptance/1.4/acceptance-decision.json)、[最终收口](../../evidence/acceptance/1.4/closeout.md)、[接受后完整差异/清单](../../evidence/reviews/1.4/accepted-delivery-01/manifest.json)。两聊天/首轮需修改/PC7/ADR0保持，个人工时/等待/消息数缺测留空，未观察done后返工不填0。未来联合/完整NFR按原故事接续；个人库/真实邮件/冻结候选不动，不开始1.5，不暂存提交推送。
