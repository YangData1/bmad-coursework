---
title: '故事2.5：更新本人计划并按规则说明延期'
type: feature
created: '2026-12-03'
status: done
route: dispatch
review_loop_iteration: 0
story_key: '2-5-更新本人计划并按规则说明延期'
baseline_commit: a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a
context: ['AGENTS.md', '_bmad-output/project-context.md', 'evidence/acceptance/2.5/start-and-plan.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

P07同页更新本人原登记的预计及本次说明，供有效成员重读共享计划。正式14项AC沿epics故事2.5，逐项计划见context。

## Boundaries & Constraints

写锁内复核当前登录、active、本人归属、未结束和服务器enabled，先核对expected_version，再以最新原预计判断说明；新具体预计严格未来。成功共同保存计划/说明/version+1/updated_at，原ID/归属/创建时刻/终态保持。冲突不写、刷新后手动改；未知先按原ID核对，不重放。旧请求不伤新条，更新与结束两序最终已结束。

只用虚构隔离库/MockSMTP；不读个人凭据、不真实发信、不操作AutoDL、不改规则、不暂存提交推送、不启子agent。自检后停review，人工接受留空；不开发停用启用、角色或2.6，不新增迁移、依赖、历史表和用户限制。

## I/O & Edge-Case Matrix

| 场景 | 预期 |
| --- | --- |
| 具体→更晚/unknown | 非空白说明必填 |
| 具体→更早/unknown→未来 | 说明不强制；其他合法更新不额外强制 |
| 旧版本/已结束/旧R新N | 拒绝且原内容/时间/终态不变 |
| 失权/CSRF/故障/忙碌 | 零越权写入；共同回滚，忙碌503 |
| 未知/晚响应 | 原ID核对当前值，不推断超时请求结果、不回填旧目标 |

</frozen-after-approval>

## Code Map

- 后端现有usage_registrations三层：复用transaction、require_scope、own_by_id和estimate，不改结束版本语义。
- 前端现有createUsageRegistration/createEndRegistration：复用身份/目标代次、请求与P07，新增独立更新草稿和原ID核对。
- 公共conftest强制临时库/禁个人配置及网络；现有结束并发/身份链和Edge隔离运行器可复用。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/usage_registrations.py`：PATCH原ID更新、字段白名单、版本先验、说明/未来规则和原子保存。
- [x] `frontend/src/usage-registrations.js`、`frontend/src/views/ServerDetailView.vue`：同页表单、动态说明、冲突刷新及未知/晚响应/键盘保护。
- [x] `backend/tests/test_update_registrations{,_concurrency,_continuity}.py`、`frontend/tests/update-registrations.test.js`：规则矩阵、独立连接竞争、回滚、真实身份联动及原ID保护。
- [x] `scripts/verify_update_registration_{runtime.py,edge.mjs}`、`scripts/update_registration_manual.py`：两模式Edge/重启及本人环境启停预检。
- [x] `scripts/capture_update_registration_delivery.py`、`evidence/acceptance/2.5/`、`README.md`、本规格和`sprint-status.yaml`：逐AC证据、失败历史、完整差异/新增全文/指纹、每批三项人工指南、新聊天评审请求。

Given真实本人登记，When按四种说明规则更新并重读，Then AC01—04/09计划与时间一致，版本冲突不覆盖。

Given真实数据及active对照，When越权、等待失权、故障或晚响应，Then AC05/07/08/10/11零泄露、无半保存、不伤新条。

Given真实更新和结束API，When独立请求受控执行两序并做身份维护/Edge/重启，Then AC06/12—14终态和最新计划持久，补齐2.4 AC08。

## Implementation Notes

- 已按真实完整基线直接顺序实施，无迁移/依赖变更。适用后端728通过，之后只补两项admin/head本人正向测试并单独2通过；前端423通过/构建。实际用已有锁定.venv执行同一pytest入口，未宣称再次安装或运行未执行的uv命令。
- 四种说明、版本先验、原ID终态/新条隔离、真实更新/结束两序、真实身份维护、回滚/忙碌及未知/晚响应均已开发自检。两模式Edge/重启、各20晚响应场景、原创建/共享/结束两模式/重启、本人环境启停机器预检通过并停止。
- 原前端4失败及恢复修复、运行器编码、Edge变量/同步失败和重测分别保留；不改旧历史或将自检称独立评审。逐AC及排除见[报告](../../evidence/acceptance/2.5/report.md)，[矩阵/任务审计](../../evidence/acceptance/2.5/verification-audit.json)。
- 读取系统临时完整源码差异1454行，包含全部新增源码；按测试日志/实际落库核对任务和矩阵。冻结块保持，人工验收/独立评审空；按A要求停in-review/原生review，不运行默认子agent评审、不标done。Git六项/D22-01/未来联动与实验A观察义务保持。
- [完整差异/原字节指纹](../../evidence/acceptance/2.5/delivery/manifest.json)、[每批三项本人指南](../../evidence/acceptance/2.5/manual-check-guide.md)、[新聊天独立首评请求](../../evidence/acceptance/2.5/independent-review-request.md)。

- A明确回复“批准并继续”。实施前重读规格，内容与展示版本一致，冻结块保持；直接顺序实施，不启动子agent。

## Spec Change Log

## Review Triage Log

### Review Findings（独立首评，2026-12-03）

本轮结论需修改；原生review/规格in-review保持，冻结块未改，人工验收/接受留空。完整独立证据见[首评报告](../../evidence/reviews/2.5/round-01/report.md)，不是开发自检或多人评审。

- [ ] [Review][Patch] **R25-01 / medium / P2**：旧PATCH或原ID GET尚未返回时切换服务器，清理context/base但保留busy，导致已ready的新目标创建/更新/结束/核对继续禁用；4项独立模型断言失败、两模式Edge共8场景复现。只记录，待原开发聊天修复并另轮复验。`frontend/src/usage-registrations.js:299`。
- [x] [Review][Defer] **D22-01 / medium / defer，未关闭**：沿既有编号接续，固定0006_probe与现有迁移重号；原Git六项因内部暂存仍未执行。勾选只表示已登记延期，不表示问题关闭或测试通过。`backend/tests/test_git_checkout.py:49`；后续仍须授权隔离检出、适配探针并实际执行。

#### Rejected

- 文档patch重建字符串不等：false。历史混合行尾导致规范化表现不同，重建逐行内容和原字节摘要均一致，见首评行尾审计；不作为产品问题。

## Verification

根目录：`uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s`；`npm.cmd --prefix frontend test`及`run build`；新增两模式runtime。按影响回归创建/共享/结束；Git六项及D22-01保持。NFR-2三类30轮沿2.2，改动影响创建/约束或有失败疑虑时复测。所有失败另存；技术自检不替代独立评审或人工验收。

## R25-01原开发聊天修复接续（2026-12-03，待原评审复验）

A明确委托按首评复现修复。修前原独立模型4失败、两模式Edge共8场景复现、新增有效14项全部失败均保留；更新模型现在按操作代次隔离busy/成功/异常/reload/finally。换目标释放旧界面占用，未确认原ID仅内存保留，返回时先按原R核对，不承诺取消、不自动重放、不以新N推断旧请求。旧finally不能解除新PATCH/新GET的busy。

原4项及新增14项、全部前端437/构建通过；两模式新增各12场景（旧响应仍悬挂时实际创建/更新/取消确认结束/核对及新旧请求重叠）、原各20晚响应、2.5常规两模式/各自重启、原创建/共享/结束两模式/各自重启、相关后端131通过。修后本人新虚构环境机器启停/重启/角色登录预检通过并停止，人工结果空。

[修复报告](../../evidence/acceptance/2.5/repair-01/report.md)、[完整故事差异及修复增量/指纹](../../evidence/acceptance/2.5/repair-01/delivery/manifest.json)、[失败/修复/复测历史](../../evidence/acceptance/2.5/repair-01/failure-history.json)、[给原评审聊天的复验请求](../../evidence/acceptance/2.5/repair-01/recheck-request.md)。原R25-01未勾选/首评“需修改”不改，本聊天不关闭；原生review/规格in-review、A人工/接受空、13条94点保持。Git六项/D22-01/未来联动/实验观察义务继续，不开始2.6。冻结块、项目规则/后端/迁移/依赖/索引保持，原首交付及首评字节不覆盖。

## R25-01独立复验接续（2026-12-03，round-02）

- [x] [Review][Closed] **R25-01 / 原medium/P2**：原评审未参与修复，round-02独立复验通过并关闭，无新增待修产品问题。依据包括旧请求持续悬挂时新目标真实可操作、旧成功/失败/finally不改新PATCH/原IDGET忙碌、返回原R核对不重放，以及独立4/437/131项和两模式新24/晚40场景及主流程重启。见[原评审报告](../../evidence/reviews/2.5/round-02/report.md)和[关闭记录](../../evidence/reviews/2.5/round-02/finding-resolution.json)。首轮“需修改”及其原未勾选项按历史时点保留，不覆盖原件；历史来源差异限制按round-02报告保留，关闭依本轮独立实际执行。
- D22-01仍medium/defer/open，Git六项未执行；未来联动/实验A继续。当前开始按[正式人工指南](../../evidence/acceptance/2.5/manual-check-guide.md)逐批引导，环境/源码/构建与复验版一致，[本人进度](../../evidence/acceptance/2.5/manual-session-01/PROGRESS.md)。规格in-review/原生review不变，A实际结果/明确接受尚空，等待人工完成后汇总及明确接受，不标done、不开始2.6。

## 本人检查完成接续（2026-12-03，等待明确接受）

A已按每批最多三项完成M01—M15当前适用检查并反馈符合；M12补答确认取消/确认结束、共享移除与B显示新2，M13普通切换取消保留3/version2。精确竞争/悬挂/晚响应沿原独立round-02技术证据，不冒称本人点击执行。M14重启符合，M15给出stop成功及process=null；11:20:13只读核对同虚构库重启前后完整business相等，源码/构建/保护及原评审指纹不变，原1/self、新2/v1与3/v2保持、服务已停止。

[最终验收汇总/逐AC与剩余义务](../../evidence/acceptance/2.5/manual-session-01/final-acceptance-summary.md)、[本人逐批记录](../../evidence/acceptance/2.5/manual-session-01/PROGRESS.md)、[最终只读审计](../../evidence/acceptance/2.5/manual-session-01/final-readonly-audit.json)。原M05额外两次合法保存引起版本增量按实际保留，原失败历史不改；本轮审计工具ZoneInfo错误及修后通过也另存，不修改产品/依赖。**当前明确接受为空，规格in-review/原生review和13条94点不变，展示汇总后等待A明确接受再同步done。** Git六项/D22-01/未来联动/R1—R3跟踪及实验A至2026-12-07 19:56:03继续，不开始2.6、不暂存提交推送、不操作个人库/凭据/真实邮件/AutoDL，不改冻结块或规则。


## 正式接受接续（2026-12-03，D-205）

A在最终验收汇总后明确接受故事2.5（D-205）。M01—M15当前适用人工检查反馈齐备，原评审round-02独立通过并关闭R25-01，无新增待修产品问题；首轮“需修改”及全部失败/修复/复测历史保留。原生/规格done，本故事8点，累计14条102点；第二轮接受4条34点，剩6条60点。Git原六项未执行、D22-01 medium/defer/open、未来服务器修正/停用启用/管理关闭及角色/E1-R4/全系统义务继续。R1—R3继续in-progress，实验A观察至2026-12-07T19:56:03+08:00，未结算。本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持；虚构服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.6，不宣布第二轮或史诗结束。

[接受决定](../../evidence/acceptance/2.5/acceptance-decision.json)、[接受收口](../../evidence/acceptance/2.5/closeout.md)、[已接受源码/构建指纹](../../evidence/acceptance/2.5/accepted-manifest.json)。此前review/接受空及首评未勾选项保留历史时点，冻结块不改；本次不重跑同字节产品套件。
