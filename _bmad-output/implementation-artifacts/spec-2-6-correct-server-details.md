---
title: '故事2.6：修正原服务器名称或识别说明并保留登记关联'
type: feature
created: '2026-12-03'
status: done
route: dispatch
review_loop_iteration: 0
story_key: '2-6-修正原服务器名称或识别说明并保留登记关联'
baseline_commit: 4770e726599a96be39b43f61b5913d10b08fc8db
context: ['AGENTS.md', '_bmad-output/project-context.md', 'evidence/acceptance/2.6/start-and-plan.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

P11选中原服务器，同页修正名称/说明；成员重读原ID看到新值，全部登记保持。正式13项AC及依赖沿epics故事2.6，逐项计划见context。

## Boundaries & Constraints

锁内重核当前管理权、原ID、expected_version；沿现有名称规范和唯一约束，排除本对象判重。成功只改名称/说明、version+1及服务端updated_at。原ID、enabled、全部登记/其他服务器保持；登记操作不新增管理版本前置。

仅虚构隔离库/MockSMTP；不读个人配置凭据、不真实发信或操作AutoDL，不改规则/迁移/依赖，不暂存提交推送、不启子agent、不开发2.7及角色操作。自检停review，人工结果留空。

## I/O & Edge-Case Matrix

| 输入/状态 | 结果 |
| --- | --- |
| 空名/首尾空白/内部字符 | 空名拒绝；仅去首尾空白，大小写及内部字符保留 |
| 另一项重名/本项原名 | 重名409且不写；本项可只改或清空说明 |
| 旧版/非法版本 | 拒绝；刷新后手动改，不套最新版本重放 |
| 失权/CSRF/夹带字段 | 拒绝，零越权内容及写入 |
| 忙碌/中段故障 | 503 DATABASE_BUSY/完整回滚 |
| 未知/晚响应/换目标 | 原ID核对当前值，不推断历史结果；旧响应及finally不改新目标 |

</frozen-after-approval>

## Code Map

- `backend/app/{api,services,data}/servers.py`：复用details/serialize/by_id及统一transaction、require_scope；现无管理原ID读写。
- `frontend/src/servers.js`、`frontend/src/views/ServersView.vue`：保留新增/成员列表，增加隔离编辑模型及同页处理区，复用FormField/StatusNotice。
- `backend/tests/conftest.py`、`scripts/verify_update_registration_runtime.py`：复用禁个人配置/网络、真实API/CLI虚构前置及Edge运行设施。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/servers.py`：管理原ID GET/PATCH、白名单/版本/唯一与原子保存。
- [x] `frontend/src/server-correction.js`、`frontend/src/views/ServersView.vue`：选中/读取/修正/冲突刷新/未知核对，身份、目标及操作代次隔离。
- [x] `backend/tests/test_server_correction{,_concurrency,_continuity}.py`、`frontend/tests/server-correction*.test.js`：矩阵、真实独立连接竞争/第三连接、身份联动。
- [x] `scripts/verify_server_correction_{runtime.py,edge.mjs}`、`scripts/server_correction_manual.py`：两模式Edge/重启、本人环境启停预检。
- [x] `scripts/capture_server_correction_delivery.py`、`evidence/acceptance/2.6/`、`README.md`、本规格及`sprint-status.yaml`：逐AC/失败记录、完整差异/新增全文/指纹、三项一批指南及新聊天独立评审请求。

Given合法管理者及原S，When同页修正并成员重读，Then AC01—05名称/版本正确且原登记逐字段保持。

Given真实数据与active对照，When越权、旧版、并发、故障或晚响应，Then AC06—11零泄露/无覆盖/无半保存，不串目标。

Given真实多人/更新/self终态及身份维护，When两模式Edge、本人继续登记及重启，Then AC12—13键盘/布局及持久化符合原契约；未来能力另追踪。

## Implementation Notes

### 当前接受接续（2026-12-03，D-208）

A在最终验收汇总后明确“接受故事2.6”（D-208）。M01—M15当前适用本人检查反馈齐备，R26-01由原评审round-02独立关闭，无新增待修产品问题；首轮“需修改”、修前复现、全部失败及人工澄清/复查历史保留。原生/规格done，本故事5点，累计15条107点；第二轮接受5条39点，剩5条55点。O26-01仍open/root-cause-unknown，人工首次焦点现象原因未定、明确加载后复查符合，两者不混同、不宣称根因解决。Git六项未执行、D22-01 medium/defer/open及未来真实停用/启用/管理关闭、角色/E1-R4与全系统义务继续。R1—R3仍in-progress；实验A观察至2026-12-07T19:56:03+08:00，未结算。本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持，虚构服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.7，不宣布第二轮或史诗结束。

[接受决定](../../evidence/acceptance/2.6/acceptance-decision.json)、[逐AC原件](../../evidence/acceptance/2.6/manual-session-01/final-acceptance-summary.md)、[已接受指纹](../../evidence/acceptance/2.6/accepted-manifest.json)。以下开发自检时点记录保留。

- A于本聊天明确“批准并继续”。实施前重读磁盘规格，与展示版本一致，冻结块保持；基线/分支/既有排除项一致。按用户要求直接顺序实施，不启动子agent；Git统一diff以无索引方式生成，不执行技能默认暂存。

- 开发自检后端788、最终前端461/构建、2.6两模式Edge/各自重启及8持续悬挂场景、相关共享两模式/重启、最终本人副本启停预检通过并停止。真实多人/更新/self及身份/资料维护、原ID后续本人操作有实际证据。
- 两项产品红测/修复、脚本预期错误、一次原因未明的development身份核实异常及状态换行检查均保留；最终第5轮同产品两模式通过，不改写原异常。详见[报告/逐AC](../../evidence/acceptance/2.6/report.md)、[失败历史](../../evidence/acceptance/2.6/failure-history.json)。
- [完整差异及指纹](../../evidence/acceptance/2.6/delivery/manifest.json)、[三项一批人工指南](../../evidence/acceptance/2.6/manual-check-guide.md)、[新聊天独立评审请求](../../evidence/acceptance/2.6/independent-review-request.md)。按A要求停in-review/原生review，不执行技能默认委派评审或标done。独立评审/人工结果空，已接受14条102点保持；Git六项/D22-01、未来联动及实验A观察义务保持，不开始2.7。

## Spec Change Log

## Review Triage Log

### 当前独立关闭接续（依据round-02，不改首轮原件）

- [x] [Review][Patch] **R26-01 / medium / P2 / closed / verified_fixed**：原评审独立复验通过并关闭，[报告](../../evidence/reviews/2.6/round-02/report.md)、[关闭决定](../../evidence/reviews/2.6/round-02/finding-resolution.json)。无新增待修产品问题；下方open段落保持首轮历史。
- O26-01仍open/root-cause-unknown；A已在披露后的最终汇总基础上明确接受，接受不证明异常原因解决。人工首次焦点现象及随后复查保留。

### R26-01首评与原开发修复接续（2026-12-03，待原评审复验）

- [ ] [Review][Patch] **R26-01 / medium / P2 / open**：首轮独立评审“需修改”。旧S保存响应的页面收尾夺走T键盘焦点，T数据/草稿/busy正确；A明确委托复现修复。原首评报告/发现及原首交付保持，不由本聊天关闭。
- 开发修复：复用模型已有操作/身份/目标归属检查，await及nextTick后仍匹配且用户没有后续键盘/指针/焦点活动才移动焦点。正常字段纠错/保存和选择的焦点保持，旧finally/数据/busy逻辑不改。新增只读captureOperation，不改后端/迁移/依赖/规则。
- 原独立脚本修前两模式实际复现，新有效DOM回归修前失败；修后前端462/构建、两模式各14共28个实际DOM焦点/事件/键盘场景、原2.6两模式/重启、原结束两模式/取消/键盘/重启、原恢复探针3项及修后新本人环境机器预检通过并停止。原788后端同字节复用，不冒称本轮重跑。
- [修复报告](../../evidence/acceptance/2.6/repair-01/report.md)、[完整故事/修复增量及指纹](../../evidence/acceptance/2.6/repair-01/delivery/manifest.json)、[原评审复验请求](../../evidence/acceptance/2.6/repair-01/recheck-request.md)。O26-01仍open/root-cause-unknown；Git六项/D22-01、未来联动、实验A观察义务保持。规格in-review/原生review、人工/接受空、14条102点不变，不开始2.7。


## Verification

根目录运行已有锁定环境pytest（排除`backend/tests/test_git_checkout.py`原六项）、`npm.cmd --prefix frontend test`及`run build`；新增两模式runtime。按影响回归新增/共享/本人创建更新结束，未改机制沿同字节证据；Git六项/D22-01保留。人工与独立评审不由自检代填。
