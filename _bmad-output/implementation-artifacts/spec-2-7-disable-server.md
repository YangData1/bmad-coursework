---
title: '故事2.7：停用服务器清单项并统一管理关闭未结束登记'
type: feature
created: '2026-12-03'
status: done
route: dispatch
review_loop_iteration: 0
story_key: '2-7-停用服务器清单项并统一管理关闭未结束登记'
baseline_commit: 80c13074600b38b2690c4da6ff2bd328489bafb0
context: ['AGENTS.md', '_bmad-output/project-context.md', 'evidence/acceptance/2.7/start-and-plan.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

P11核对原服务器并确认停用，同事务关闭其全部未结束登记。沿正式2.7的16项AC、依赖和原契约；逐项验证计划见context。

## Boundaries & Constraints

锁内复核当前管理权、原ID及状态；实际变更检查管理版本。全部未结束含撤销遗留和管理者本人；统一服务端时刻、server_disabled/服务器停用/当前操作者及版本递增。保留最新计划、self和他台。

仅虚构隔离环境/MockSMTP；不读个人库或凭据，不操作AutoDL，不开发2.8，不改规则/迁移/依赖，不启子agent，不暂存提交推送。自检停review，独立评审和人工结果留空。

## I/O & Edge-Case Matrix

| 状态 | 反馈及保存结果 |
| --- | --- |
| 确认/取消 | 原目标提交/零停用写请求 |
| 已停用重复 | 仅现状，不改版本/时间/原因 |
| 旧版/失权/CSRF | 拒绝且零本次写入、零越权内容 |
| 中段故障/忙碌 | 共同回滚/503 DATABASE_BUSY |
| 未知/切目标/晚响应 | 原ID核对当前事实，不重放、不串目标或夺焦点 |

</frozen-after-approval>

## Code Map

- `backend/app/{api,services,data}/servers.py`：复用target/read/serialize及统一transaction、require_scope。
- `backend/app/data/usage_registrations.py`：新增受限关闭数据操作，无提交；现有表已支持终态，无需迁移。
- `frontend/src/{server-correction,usage-registrations}.js`：复用操作代次、原ID核对及焦点归属；补已知终态合并保护。
- `scripts/verify_server_correction_runtime.py`：复用虚构API/CLI前置和两模式设施，不复制其旧证据。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/servers.py`、`backend/app/data/usage_registrations.py`：停用及当前结果读取，唯一外层事务。
- [x] `frontend/src/server-disabling.js`、`frontend/src/views/ServersView.vue`：同页确认、取消、核对、失权及焦点保护。
- [x] `frontend/src/usage-registrations.js`、`frontend/src/views/ServerDetailView.vue`：终态/停用合并保护及原因反馈。
- [x] `backend/tests/test_server_disabling{,_concurrency,_continuity}.py`、`frontend/tests/server-disabling*.test.js`、`frontend/tests/usage-registrations.test.js`：矩阵、独立连接竞争/回滚、真实身份联动和旧响应。
- [x] `scripts/verify_server_disabling_{runtime.py,edge.mjs}`、`scripts/server_disabling_manual.py`：两模式Edge、重启、本人环境启停预检。
- [x] `scripts/capture_server_disabling_delivery.py`、`evidence/acceptance/2.7/`、`README.md`、本规格及`sprint-status.yaml`：逐AC证据、三项一批指南、独立评审请求及完整差异/新增全文/指纹。

Given真实多人/更新/self/撤销遗留及S/T，When确认停用并重复核对，Then AC01—06共同提交、范围和权限符合契约。

Given独立请求/连接，When控制创建/更新/本人结束/修正/撤销的先后及中段故障，Then AC07—12无漏关、覆盖或半提交，第三连接核对。

Given真实关闭及身份维护能力，When未知/旧页/晚响应、重申/补正/重审/资料邮箱密码维护、两模式Edge及重启，Then AC13—16不复活、不重放，终态及持久化正确。

## Implementation Notes

A明确批准并继续，按用户要求直接顺序实施，无子agent、Git暂存或自动评审。冻结块保持。服务器停用/全部未结束共同提交、重复现状、当前授权/管理版本和原ID结果核对已实现；P11确认/取消/焦点及P07已知终态合并保护完成。

后端全套837通过/1旧未实现预期失败，修正后52项通过，另补联系两序2通过；最终收集839项，按去重/同字节覆盖，不声称最后重跑全套。前端最终489/构建、最终2.7两模式Edge及重启/各8悬挂晚响应/核实网络失败原ID保留、受影响前序实际业务回归及本人环境启停预检通过并停止。所有失败历史保持；新聊天独立评审和人工结果空。

[逐AC报告](../../evidence/acceptance/2.7/report.md)、[完整源码差异及指纹](../../evidence/acceptance/2.7/delivery/manifest.json)、[三项一批人工指南](../../evidence/acceptance/2.7/manual-check-guide.md)、[新聊天独立评审请求](../../evidence/acceptance/2.7/independent-review-request.md)。停in-review/原生review，不标done；接受量15条107点、剩5条55点保持。O26-01原因未明、Git六项未执行/D22-01、未来启用/角色/全系统义务及实验A观察保持，R1—R3继续in-progress，不开始2.8。

## Spec Change Log

## Review Triage Log

## Verification

使用锁定环境pytest、前端test/build及新增两模式runtime；按影响回归创建/共享/更新/结束/修正。Git六项未执行、D22-01及O26-01继续追踪；实验A原截止及R1—R3保持。详细命令、范围和排除项见context。


## 正式接受接续（D-210，2026-12-03）

A在最终验收汇总后明确“接受故事2.7”（D-210）。独立首轮评审通过、有保留项，新增待修产品缺陷0项；M01—M15实际反馈齐备。原生/规格done，本故事13点，累计16条120点；第二轮接受6条52点，剩4条42点。Git原六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及未来启用/角色/E1-R4/全系统义务继续。实验A仍观察至2026-12-07T19:56:03+08:00，未结算。原失败/修复/重测、评审及人工澄清/定位历史保持。本次只同步文档状态，源码/构建/规则/迁移/锁及索引保持，虚构服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.8；史诗/回顾状态不变。

接受后首次显式工具时钟观测：2026-12-03T20:58:14+08:00，非准确消息时间或个人工时。此前自检及待验收文字为历史阶段记录，冻结块不变。独立评审实跑后端839/839、前端489/489、两模式及重启、额外锁等待2/2通过，与原开发837通过/1旧预期失败及修复历史分开保留。M04为自动刷新分支，M07后补确认管理版本3，M08忘记切网址后的澄清及M10预览比例缺测不回填。

[正式接受决定](../../evidence/acceptance/2.7/acceptance-decision.json)、[收口](../../evidence/acceptance/2.7/closeout.md)、[逐AC原汇总](../../evidence/acceptance/2.7/manual-session-01/final-acceptance-summary.md)。
