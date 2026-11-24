---
title: '故事1.5：按平台账号找到课题组和联系邮箱'
type: feature
created: '2026-11-24'
status: done
accepted_at: '2026-11-24T14:51:15.974605+08:00'
route: dispatch
review_loop_iteration: 0
baseline_commit: 1b308e229b64fdb455021b406a01905947ecf6f4
story_key: 1-5-按平台占用账号找到课题组和邮箱
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="用户明确委托正式1.5，仅真实取舍再询问；原批准契约不变">

## Intent

交付[正式1.5](../planning-artifacts/epics.md#故事15按平台占用账号找到课题组和邮箱)全部10项AC：有效成员从P08独立导航精确查找平台账号，同页取得已核对课题组和当前已验证邮箱，供系统外自行联系。

## Boundaries & Constraints

同一只读快照复用当前身份/资格/head核验与accounts、verified_profiles。键去首尾空白，内部字符/大小写保持；参数化SQL、字段白名单、no-store。目标revoked仍返回联系信息及停用提示；查询者无资格拒绝。草稿/审核原因不公开，不新增表或依赖。

只做1.5；1.7/2.1冻结。虚构隔离库/MockSMTP；成功闭环经原注册/登录/申请/审核和T-02真实CLI。撤销/角色等未来功能仅标注受控状态测试。不接触个人库/凭据、不真实发信、不改规则、不暂存提交推送。顺序无子agent，自检后review，人工结果留空。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期 | 异常 |
| --- | --- | --- | --- |
| 正常及读源 | active/member/admin/head，精确平台键 | profile课题组及accounts邮箱，草稿无效 | 无匹配明确空 |
| 输入 | 空、首尾空白、大小写、SQL/HTML字符 | 空422；精确参数化；转义完整文本 | 失败不报空 |
| 资格 | 匿名/none/pending/rejected/revoked及重申 | 401/403，零共享内容；目标撤销仍可查 | 伪造身份无效 |
| 旧页/在途 | 核实/失权/退出、A慢于B | 先清敏感资料，旧响应不回填/串人 | 核实失败只重试 |
| 浏览器 | 三窗口、键盘、长资料、两模式 | 独立导航/同页结果，完整可读 | 加载/空/失败区分 |

</frozen-after-approval>

## Code Map

- `backend/app/services/auth.py:require_scope`、`data/database.py:transaction(write=False)`：复用授权和只读事务，不修改身份机制。
- 新增`backend/app/{api,services,data}/platform_lookup.py`；工厂注册及SPA白名单。
- `frontend/src/{api,auth}.js`：沿共用身份代次和生命周期；新增`platform-lookup.js`及`views/PlatformLookupView.vue`，App/router接入口。
- `scripts/verify_review_runtime.py`、`verify_auth_edge.mjs`：复用隔离、原API/CLI与Edge工具，原材料不复制。

## Tasks & Acceptance

- [x] 后端查询族/工厂：精确只读接口、授权优先、白名单及失败。
- [x] 前端模型/页面/App/router/styles：P08及当前身份、目标响应保护、键盘。
- [x] 后端/前端测试：矩阵、快照/只读、真实业务闭环及相关回归。
- [x] `scripts/verify_lookup_*`：隔离两模式Edge、失败/旧响应/窗口及重启；提供人工复现入口。
- [x] `evidence/{acceptance,reviews}/1.5/`及README/当前冲刺/度量：逐AC证据、人工指南、独立评审请求、完整源码差异含新增文件和指纹。

Given正式前置，When执行AC-1.5-01—10，Then逐项留实际证据；完整NFR-1、真实撤销/变更/换邮箱/找回联动由未来故事接续，不提前计通过。

## Implementation Notes

基线main/HEAD准确、起始干净；前置已接受，累计31点。没有未决意图缺口或不可逆动作；实现涉及前后端、测试和交付。用户明确的顺序/仅真实取舍询问/review停止点覆盖技能默认子agent、重复批准和自动评审收口。计划已在聊天说明，按正式契约继续。

## Spec Change Log

## Review Triage Log

## Verification

`uv run --frozen python -m pytest`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`，两种正常模式的隔离Edge及相关前序回归。独立评审和人工接受另行执行。


开发自检已完成。最后产品前端136项/构建、最终两模式Edge及重启通过；后端全量及扩展专项见报告，不把历史326和28相加。原审核和context两路径回归通过。两项产品自检问题及一个工具定位失败已修复，原失败与另轮重测保留。新聊天独立评审/人工接受未执行，不计3点；人工指南每批三项。依据本次明确停止点，不执行技能默认并行评审/自动done。完整交付及逐AC见[报告](../../evidence/acceptance/1.5/report.md)和[新评审请求](../../evidence/reviews/1.5/new-review-request.md)。

最终补齐：后端全量329项通过，最终runtime-06两模式逐身份页面/直请求矩阵、四成员真实审核及重启通过；人工隔离七账号已重新准备并机器启动验证。报告和manifest以最新记录为准。


2026-11-24T14:47:10.287350+08:00 故事1.5人工M-01—M-09已按三批收到A符合预期反馈，首轮独立评审通过/0待改保持。最终只读核对两成员受控revoked及原profile/邮箱保留，16份已评审源码/保护文件一致；未改产品、未重跑整套测试。最终验收汇总evidence/acceptance/1.5/final-acceptance-summary.md待A单独明确是否接受，不把三次“符合”当最终接受；原生review/规格in-review，accepted_at空、累计31点、另15条backlog和冻结1.7/2.1保持。个人库/既有凭据未读写，真实邮件0，无子agent/Git暂存提交推送或下一故事。缺测个人分钟/等待/会话数不补造。


## A明确接受与最终收口

2026-11-24T14:52:15.476226+08:00 A在最终验收汇总后明确回复“接受故事1.5”（D-156）。接受首次落盘观测2026-11-24T14:51:15.974605+08:00，不是消息发送/点击精确时刻。九项本人检查已逐批确认，首轮独立通过、0待修改产品缺陷；规格和原生状态done，本故事3点，累计34点。原报告/失败/重测/评审及接受前汇总保持原字节；产品源码与已评审16文件一致，本轮不重跑已通过套件。

[接受决定](../../evidence/acceptance/1.5/acceptance-decision.json)、[最终收口](../../evidence/acceptance/1.5/closeout.md)。冻结1.7/2.1及未来联合回归义务保留；个人有效分钟/等待/准确会话ID等缺测仍空，不开始1.6或其他故事、不读写个人库/既有凭据、不真实发信、不暂存提交推送。上文review/待接受均是原时点。
