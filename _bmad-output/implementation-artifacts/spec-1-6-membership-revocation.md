---
title: '故事1.6：撤销普通成员资格，保留原账号及遗留记录'
type: feature
created: '2026-11-24'
status: done
accepted_at: '2026-11-24T19:14:55+08:00'
route: dispatch
review_loop_iteration: 0
baseline_commit: 76cf4af5427a282fb740bb420bf9099ba765e293
story_key: 1-6-撤销普通成员资格并保留原账号与遗留记录
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="待用户确认实施规格；正式契约仍以epics及批准来源为准">

## Intent

落实[正式1.6的11项AC](../planning-artifacts/epics.md#故事16撤销普通成员资格并保留原账号与遗留记录)：P10确认撤销，P08收权，原账号重申、拒绝、补正和真实重审获批。前置及逐AC计划见[核对记录](../../evidence/acceptance/1.6/preflight.md)。

## Boundaries & Constraints

取写锁后复核当前操作者、目标普通成员和head；资格与提醒同事务，重复仅现状。保留账号、密码、登录版本、邮箱、申请及profile。复用身份代次、本人申请和审核；不增加恢复、原因、邮件、任免或登记功能。

顺序无子agent；仅虚构隔离库/MockSMTP，不读个人配置或既有凭据。1.7/2.1冻结；不改规则/迁移/锁，不暂存提交推送。自检后review，独立评审与人工接受另行执行。

## I/O & Edge-Case Matrix

| 场景 | 输入 | 结果 | 异常 |
| --- | --- | --- | --- |
| 选择 | active/member | 取消不写，确认撤销 | 目标绑定不串人 |
| 重复 | revoked/member | 现状，序号不再增 | none冲突 |
| 权限 | 无权操作者、admin/head目标 | 拒绝且无泄露 | CSRF必验 |
| 旧页 | 旧Cookie/晚响应 | 清内容、提醒、本人事务可达 | 核实失败只重试 |
| 重申 | pending/rejected | 无共享权；再获批仅member | 原ID保持 |
| 保存 | 忙/故障/丢响应 | 回滚或先核对现状 | 不自动重放 |

</frozen-after-approval>

## Code Map

- `backend/app/services/auth.py:require_scope`、`data/database.py:transaction`：复用当前授权及事务；`data/auth.py`读取目标/head。
- `backend/app/services/membership.py`、`membership_review.py`：复用真实重申/审核，不复制状态规则。
- `frontend/src/{auth,api,platform-lookup}.js`、`views/LoginView.vue`：复用身份/旧响应/提醒；仅修复实测缺口。
- `scripts/verify_review_runtime.py`、`verify_auth_edge.mjs`：复用隔离副本、原API/CLI与Edge，不调用旧受控撤销工具冒充业务。

## Tasks & Acceptance

- [x] 新增`backend/app/{api,services,data}/membership_revocation.py`，在`backend/app/__init__.py`注册：成员列表/当前目标/撤销接口，白名单及统一错误。
- [x] 新增`frontend/src/membership-revocation.js`及`components/MemberRevocationPanel.vue`，由`views/ManagementMembersView.vue`接入：同页选人、原生dialog确认、焦点与结果核对，沿用`styles.css`。
- [x] 新增`backend/tests/test_membership_revocation.py`、`frontend/tests/membership-revocation.test.js`：覆盖矩阵、独立连接竞争/锁后重验/回滚及原账号闭环；必要时补既有测试。
- [x] 新增`scripts/verify_revocation_runtime.py`、`verify_revocation_edge.mjs`：两模式Edge、旧页/晚响应、三窗口、重启及前序回归；`scripts/revocation_manual.py`提供人工隔离入口。
- [x] 新增`scripts/capture_revocation_delivery.py`及`evidence/{acceptance,reviews}/1.6/`交付；更新README、当前冲刺/规格/度量和真实决定：11项证据、每批至多三项人工指南、独立评审请求、完整含新增源码差异及指纹。

Given正式故事前置，When执行AC-1.6-01—11，Then核对全部当前适用断言；接续1.3 AC05、1.4 AC04、1.5 AC04—06。登记/找回/真实角色变化仍待后续，NFR-1仅当前入口，NFR-2不适用。

## Implementation Notes

2026-11-24：A明确回复“①同意规格并继续实施”（尾随字符v不解释为额外要求）。重读磁盘规格，与此前指纹一致；经ready-for-dev进入in-progress，保留原基线。用户明确要求覆盖技能默认子agent/暂存及自动评审/完成步骤；本聊天直接顺序实施，完整差异写到文件检查，Git索引不变，自检后review。此批准不是人工验收。

## Spec Change Log

## Review Triage Log

## Verification

`uv run --frozen python -m pytest`；`npm.cmd --prefix frontend test`；`npm.cmd --prefix frontend run build`。新增运行脚本后实际执行两模式Edge及适用前序回归，保留每轮失败/修复/重测。人工检查和接受留空；规格最终in-review、原生review，不计8点。


开发自检完成：后端全量346项、前端157项、构建、runtime-04两模式真实撤销/重申拒绝补正重审/P05及重启、原审核两模式和原context时序通过；失败/修复历史保留。最终P05能力文案已同步，人工隔离副本02/启动smoke-02与当前源码/构建一致，尚无A本人结果或最终接受。

矩阵审计：选择/取消由前端确认行为及两模式原生dialog验证；重复/权限/事务由17项后端专项及全量真实执行；旧页/晚响应/失效Cookie和未知结果由前端反例与runtime-04验证；真实重申链由后端及Edge分别验证。当前适用断言有证据；登记/找回/真实角色变化保留未来义务，不计通过。

依据用户明确停止点，仅进入in-review/原生review，不执行技能step-04默认三子agent评审、问题数量下限或step-05自动完成。新聊天独立评审另行开展，不把本聊天顺序自检写成独立评审。Git完整源码差异含新增文件，不进行暂存。详情见[报告](../../evidence/acceptance/1.6/report.md)、[人工指南](../../evidence/acceptance/1.6/manual-check-guide.md)及[新评审请求](../../evidence/reviews/1.6/new-review-request.md)。

2026-11-24T16:28:08.983831+08:00 故事1.6首轮新聊天独立评审通过，0项待修改产品问题；A按D-158明确开始隔离本人检查。现有人工副本源码/构建匹配，甲乙active/member和全部seq0；复用原副本02、MockSMTP，首批M-01—M-03待本人实际反馈，当前确认完成0。规格in-review/原生review、接受空、累计34点与冻结1.7/2.1保持。完成全部本人检查后先展示最终汇总，再等待明确接受；不操作个人库/真实邮件/下一故事或Git索引。入口evidence/acceptance/1.6/manual-acceptance.md及manual-session-03。


2026-11-24T17:37:37+08:00 故事1.6本人M-01—M-14已逐批确认符合，最后同一虚构副本停服/重启及三窗口状态检查完成；Ctrl+C无响应、.ps1执行策略阻止及原生命令成功路径全部保留。23份已评审源码/9份保护文件/隔离构建核对一致，首轮独立评审通过/0待修改产品问题。最终验收汇总evidence/acceptance/1.6/final-acceptance-summary.md等待A另行明确接受；review/in-review、accepted_at空、34点及冻结1.7/2.1保持，不计8点、不结束冲刺、不开始其他故事或Git暂存提交推送。个人工时/等待/准确会话数缺测不补。


2026-11-24T19:18:35.855629+08:00 故事1.6最终接受（D-159）：A在14项本人检查及最终验收汇总之后明确“接受故事1.6”，首次时钟观测2026-11-24T19:14:55+08:00（非消息发送/点击精确时刻）。首轮独立评审通过/0待修改，23份源码/9份保护文件及150份评审文件接受前核对一致，原汇总/失败/澄清/停服受阻及重测保持。规格/原生done，本故事8点/累计42点，六条done/另14条backlog，史诗1仍in-progress；第一轮68点剩26点，全162点剩120点，原68/94及v1基线不改，不换算工时。本轮仅接受收口、不重跑测试、不读写个人库/既有凭据/业务库、不真实发信、不开始其他故事或Git暂存提交推送；冻结1.7/2.1、后续联合及完整NFR义务保持。入口evidence/acceptance/1.6/acceptance-decision.json及closeout.md，缺测个人分钟/等待/准确会话统计不补。
