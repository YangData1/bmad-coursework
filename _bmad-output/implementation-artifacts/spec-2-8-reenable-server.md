---
title: '故事2.8：核实后重新启用原服务器并保持旧登记结束'
type: feature
created: '2026-12-03'
status: done
route: dispatch
review_loop_iteration: 0
story_key: '2-8-核实后重新启用原服务器并保持旧登记结束'
baseline_commit: f0019481dfc9ce5ebce3a5e920138982357058c4
context: ['AGENTS.md', '_bmad-output/project-context.md', 'evidence/acceptance/2.8/start-and-plan.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

P11核实并确认启用原停用服务器；旧登记完全保持，成员需要时新登记。正式2.8全部15项AC不减，逐项计划见context。

## Boundaries & Constraints

BEGIN IMMEDIATE后核验当前管理权、原ID；已启用仅现状，实际变更核对管理版本，只写原服务器enabled/version/updated_at。全部旧登记、其他对象及身份保持。新登记沿本人唯一、多人共享规则。

仅虚构隔离库/MockSMTP；无个人库、凭据、真实邮件或AutoDL操作。不恢复旧登记/实验，不加证明/勾选、不开发史诗3。不改规则/迁移/依赖，无子agent/Git写入；自检停review，人工/独立评审留空。

## I/O & Edge-Case Matrix

| 情况 | 结果 |
| --- | --- |
| 确认/取消 | 原ID提交/零写请求 |
| 重复/跨周期旧版本 | ALREADY_ENABLED只现状/实际变更409 |
| 失权/旧登录/CSRF | 拒绝，无本次写入和越权内容 |
| 故障/锁忙 | 完整回滚/503 DATABASE_BUSY |
| 未知/悬挂/晚响应 | 原ID只读核对，不重放、不串目标、不倒退或夺焦点 |

</frozen-after-approval>

## Code Map

- `backend/app/services/servers.py`：复用target/read/serialize、require_scope和transaction。
- `frontend/src/server-disabling.js`：参考代次、核对及焦点保护。
- `scripts/verify_server_disabling_runtime.py`：复用隔离设施，不复制旧证据。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/servers.py`：新增POST原ID/enable，白名单仅expected_version；复用管理GET核对。
- [x] `frontend/src/server-enabling.js`、`frontend/src/views/ServersView.vue`：确认/取消、核对及跨操作版本/焦点保护。
- [x] `backend/tests/test_server_enabling{,_concurrency,_continuity}.py`、`frontend/tests/server-enabling*.test.js`：15项矩阵、真正锁等待、第三连接、故障及身份链。
- [x] `scripts/verify_server_enabling_{runtime.py,edge.mjs}`：两模式生命周期、悬挂晚响应、重启及完整库另路径备份恢复。
- [x] `scripts/server_enabling_manual.py`、`scripts/capture_server_enabling_delivery.py`、`evidence/acceptance/2.8/`：预检、指南、逐AC证据、评审请求、完整差异/新增全文/指纹。
- [x] `README.md`、本规格、`_bmad-output/implementation-artifacts/sprint-status.yaml`：同步真实入口及review状态。

Given真实停用，When启用/新建/旧请求到达，Then AC01—09成立。

Given异常及身份变化，When请求与Edge操作，Then AC10—14成立。

Given完整虚构业务库，When两模式重启及备份恢复至另路径，Then AC15全表关系、原终态、索引及唯一head保持，原库不覆盖。

## Implementation Notes

A批准后顺序直接实施，无子agent。后端原ID启用只改服务器行，重复现状/实际变更版本及当前权限保护完成；前端确认、取消、原ID未知核对、跨操作版本合并和焦点保护完成。

适用后端全套888通过，收集后新增重申两项另跑通过，当前890项去重覆盖，不声称最终重跑全套890。前端最终517/构建、最终2.8两模式Edge/重启/完整库备份另路径恢复、受影响修正/焦点/停用两模式回归及本人环境预检通过，副本已停止。四项开发失败/修复/重测保留，见[报告](../../evidence/acceptance/2.8/report.md)和[failure-history](../../evidence/acceptance/2.8/failure-history.json)。

停in-review/原生review；独立评审和人工均空，16条120点接受量保持。R1—R3、O26-01、Git六项/D22-01、实验A原截止及史诗3/全系统义务保持。未改项目规则、迁移、依赖或Git索引，不开始3.1。

## Spec Change Log

## Review Triage Log

## Design Notes

无需求缺口；跨层验证采用dispatch，无生产副作用。沿name精确唯一，无新列。跨操作合并守版本，旧确认不自动换版。

## Verification

先针对性测试，再适用pytest、前端test/build、两模式Edge及恢复；具体命令/排除见context。Git六项/D22-01、O26-01仍追踪；R1—R3落实，实验A观察至12月7日19:56:03北京时间，不提前结算。


## 正式接受接续（D-212，2026-12-04）

A在最终验收汇总后明确“接受故事2.8”（D-212）。独立首轮技术评审通过、有保留项，新增待修产品缺陷0项；M01—M15及M11/M12分步补查、追加M16—M20人工备份/另路径恢复检查反馈齐备。原生/规格done，本故事8点，累计17条128点；第二轮已接受7条60点，剩3条34点。Git六项未执行、D22-01 medium/defer/open、O26-01 root-cause-unknown、R1—R3 in-progress及未来史诗3/E1-R4/全系统义务保持。实验A继续观察至2026-12-07T19:56:03+08:00，不提前结算。首次已停用/version6且未新建的差异、澄清及分步补查历史保留，不推定首次具体操作经过或产品故障。原8028与恢复8038均停止，原库/备份/恢复副本保持；仅同步文档状态，源码/构建/规则/迁移/锁/Git索引保持，不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送、不关闭史诗2、不开始3.1。

本次接受后显式工具时钟观测`2026-12-04T09:48:50+08:00`为记录代理，非准确消息时刻或个人工时。此前开发in-review/待评审/待接受均为历史阶段记录，冻结意图不变。

[明确接受决定](../../evidence/acceptance/2.8/acceptance-decision.json)、[接受收口](../../evidence/acceptance/2.8/closeout.md)、[逐AC原最终汇总](../../evidence/acceptance/2.8/manual-session-01/final-acceptance-summary.md)。独立评审实际890/890后端、517/517前端及两模式重启/完整业务恢复通过；不回写开发原888加补查2。人工恢复操作与机器完整性证据分开，未测精确CSS/缩放值保持空。
