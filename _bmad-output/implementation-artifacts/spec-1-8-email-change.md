---
title: '故事1.8：验证新邮箱后更换本人联系与登录地址'
type: feature
created: '2026-11-24'
status: done
accepted_at: '2026-11-24T22:38:37+08:00'
route: dispatch
review_loop_iteration: 0
baseline_commit: 823de9ab3ca313d9bbb418d137f168154676326a
story_key: 1-8-验证新邮箱后更换本人联系与登录地址
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="实施规格待确认；正式契约以epics及批准来源为准">

## Intent

P05验证新邮箱后原子换绑，P08及登录读取同一账号的新地址。落实正式12项AC及[逐项计划](../../evidence/acceptance/1.8/preflight.md)，接续1.6真实撤销。

## Boundaries & Constraints

原邮箱在成功前生效；保持原ID、密码、auth_version、资格、角色、head及关联。复用已有结构和邮件机制。仅隔离库/MockSMTP；真实收信另确认地址与用途。不读个人库/凭据，不开发冻结或未来故事；顺序无子agent，不暂存提交推送，自检后review。

## I/O & Edge-Case Matrix

| 场景 | 条件 | 结果 |
| --- | --- | --- |
| 换绑 | 本人、版本及码有效 | 换址/版本/消费/旧能力失效同事务 |
| 拒绝 | 他人/占用/旧版本/无效码 | 原址保持，错误计数须提交 |
| 重发 | 60秒、10分钟、5错 | 新代废旧，失败不恢复 |
| 邮件 | 接受/失败/未知/晚回调 | 锁外发送，不复活旧代 |
| 竞争/故障 | 独立连接、中段异常 | 至多一次成功或完整回滚 |
| 旧页/丢响应 | 身份变化/结果不明 | 清旧内容，先核对，不重放 |

</frozen-after-approval>

## Code Map

- `backend/app/services/{registration,registration_inputs,auth}.py`：复用规范化、HMAC、会话与验证码；`data/database.py`负责事务。
- `frontend/src/{auth,api,registration}.js`：复用身份代次、防伪与校验；P08直接读accounts邮箱。
- `scripts/verify_{review,revocation}_runtime.py`：复用隔离副本、原API/CLI和Edge；不得读取个人配置。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/email_change.py`及`app/__init__.py`：新增本人开始/验证接口，锁后重验、唯一和原子完成。
- [x] `backend/app/services/email_verification.py`、`registration.py`：提取共用验证码/发送原语，保留注册行为。
- [x] `frontend/src/email-change.js`、`components/EmailChangePanel.vue`、`views/AccountView.vue`：同页步骤、错误、核对结果及晚响应保护；复用`styles.css`。
- [x] `backend/tests/test_email_change*.py`、`frontend/tests/email-change.test.js`：覆盖矩阵及真实撤销、登录、查询联动，回归既有业务。
- [x] `scripts/verify_email_change_runtime.py`、`verify_email_change_edge.mjs`、`email_change_manual.py`、`capture_email_change_delivery.py`：两模式Edge、重启、人工隔离入口、含新增源码的完整差异及指纹。
- [x] `evidence/{acceptance,reviews}/1.8/`、README及现有跟踪/度量：逐AC证据、失败历史、每批至多三项人工指南、新聊天评审请求；只记真实决定。

Given正式前置，When执行AC-1.8-01—12，Then逐项核对当前适用断言。真实QQ收信未授权不执行；登记、找回grant、关联修正、真实角色变更及完整NFR保持待验证，不计通过。

## Implementation Notes

2026-11-24：A回复“1”，对应“同意规格并继续实施”。重读磁盘规格与preflight指纹一致；此决定只批准本故事实施规格，不是人工验收或真实发信授权。沿真实基线顺序实施，用户要求覆盖技能的子agent、暂存、自动评审/完成步骤。

## Spec Change Log

## Review Triage Log

## Verification

`uv run --frozen python -m pytest`；`npm.cmd --prefix frontend test`；`npm.cmd --prefix frontend run build`。新运行脚本完成后执行两模式Edge及适用回归，保留每轮原始结果。人工检查/独立评审/接受留空。


2026-11-24T20:15:31.879664+08:00 开发自检完成：387后端/180前端、构建、runtime-04两模式实际稳定Edge及重启、原审核/context/IDNA、全新人工隔离启动smoke通过。共用机制注册行为保持；已按逐AC矩阵检查，失败/修复/重测保留。完整报告见[开发报告](../../evidence/acceptance/1.8/report.md)，含新增源码的基线差异及指纹见[交付manifest](../../evidence/reviews/1.8/delivery-01/manifest.json)。

按本次明确要求停在in-review/原生review，不执行技能默认子agent/暂存/自动评审或done。真实QQ收信待验证，A检查0项/接受空，新聊天独立评审待执行；未来关联修正/登记/找回grant/真实角色联动继续保留。当前累计已验收42点，不增加本故事8点。


2026-11-24T20:48:37.279637+08:00 S18-REVIEW-001（P2既有测试隔离）经A明确委托开发修复：公共pytest前置内置临时配置根/环境清理/个人文件及库/真实SMTP网络阻断，新增虚构副本普通入口和防护反例。产品/前端/规则/迁移/锁未改；普通后端390项通过（最新日志见fix-001），原报告有保留/defer/open保持，待原评审独立复验，不自行关闭。原初次隔离事件/受保护重跑、本次虚构红灯及工具失败/修复重测均保留。此前开发全量也经过该既有读取路径，原“未读取个人配置/凭据”表述不作为无保留结论；不读取真实内容确认其是否含凭据。本次修复未读取个人配置/库/既有凭据、真实发信0，人工0/12/接受空，review/in-review及42点保持；冻结1.7/2.1，不提交推送或下一故事。报告evidence/reviews/1.8/fix-001/report.md，复验请求evidence/reviews/1.8/fix-001/recheck-request.md。


2026-11-24T21:42:32.030714+08:00 故事1.8第二轮独立复验通过，S18-REVIEW-001关闭/无新增问题；A明确开始人工检查（D-162）。人工隔离副本与已评审源码/构建一致，原甲乙active/member、原邮箱保持，尚未撤销或换绑，启动smoke通过。当前仅机器准备，M-01—M-03待本人反馈，人工0/12/接受空，真实QQ收信仍待另行明确环境/发件收件/用途/数量确认；review/in-review、42点和冻结1.7/2.1保持，无Git暂存提交推送或下一故事。入口evidence/acceptance/1.8/manual-acceptance.md及manual-session-02。


2026-11-24T22:09:50.374709+08:00 M10—M12已收到A“都符合预期，并且不需要重登”反馈，Mock本人12/12确认；原M09首次反馈/落库不一致及补查后通过均保留。原ID1/2/3新邮箱/version2、auth_version1及资格/角色/head/profile只读一致。真实QQ使用另一个新隔离副本，SQLite只读backup来自本故事虚构验收库；新配置SMTP授权码空，未读个人配置或凭据，正常demo无邮件配置启动检查通过并已停。A提供同一QQ作发件和收件，仅地址选择，不是发信授权；拟1封换邮箱验证，待单独明确确认后才本机配置并发送。真实发信0/接受空，review/42点及冻结1.7/2.1保持。入口evidence/acceptance/1.8/real-mail-session-01/preparation.json及unconfigured-startup.json。


2026-11-24T22:36:33.126480+08:00 故事1.8本人Mock M01—M12及真实QQ R01—R09逐批确认完成，最后R07—R09反馈“都符合预期”。本次QQ按D164独立库授权1次SMTP accepted，A实际收到并用真实码完成；有效成员查新址、旧址拒绝/QQ和原登录名原口令同身份、同库重启保持均已确认。只读核对原ID2/version3/auth_version1/active/member、密码比较/profile/head保持，原M09差异及补查历史保留。23份已评审源码/12保护文件保持，001已第二轮独立关闭无新增。最终验收汇总evidence/acceptance/1.8/final-acceptance-summary.md等待A单独明确接受；当前review/in-review/accepted_at空/42点，不计8点、不提交推送/下一故事，1.7/2.1冻结。未重跑整套测试；未读取授权码/验证码或个人配置/库，真实元数据及反馈与Mock分开。


2026-11-24T22:40:15.982338+08:00 故事1.8最终接受（D-165）：A在最终验收汇总后明确“接受故事1.8”，接受后首次时钟工具观测2026-11-24T22:38:37+08:00（非消息发送/点击精确时刻）。Mock本人12/12及真实QQ独立库1次收信/用码/新查询/新旧邮箱及原登录名登录/同库重启均有本人确认，原M09差异/补查及首次隔离事件/修复/重测全部保留；001第二轮独立关闭、无新增问题，首轮有保留不回写。23份已评审源码/12保护文件/358份汇总前指纹及89份评审文件接受前一致。规格/原生done，本故事8点，累计50点；七条done/另13条backlog，史诗1in-progress，冲刺1原68点剩18点、全162点剩112点，原68/94及v1基线不改，不按点估工时。本轮仅文档与状态收口，不重跑测试、不读写业务/个人库/既有凭据、不新增发信、不代停服务，不开始其他故事或Git暂存提交推送；1.7/2.1冻结、未来关联/找回grant/登记/角色及完整NFR接续。入口evidence/acceptance/1.8/acceptance-decision.json及closeout.md，缺测个人分钟/等待/准确会话统计不补。
