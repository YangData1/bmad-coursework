---
title: '故事1.7：核对并更新成员的平台账号或课题组关联'
type: 'feature'
created: '2026-11-29'
status: 'in-review'
development_self_check_completed_at: '2026-11-29T18:32:00+08:00'
baseline_commit: null
baseline_declared: '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
baseline_verification: '操作者禁止Git；未读取HEAD，111项独立SHA-256匹配CSV的sha256'
approved_observed_at: '2026-11-29T17:54:54+08:00'
route: 'dispatch'
story_key: '1-7-核对并更新成员的平台账号或课题组关联'
review_loop_iteration: 0
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/_bmad-output/project-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="人工批准的意图；更改须由操作者重新决定">

## Intent

P10缺少已核对关联的维护。管理者按现实联系及核对结果，在原页修改原profile；P08新查询显示当前资料。唯一权威契约是`_bmad-output/planning-artifacts/epics.md`完整1.7（AC-01—10），本规格不替代或降低它。

## Boundaries & Constraints

只写原profile的平台账号/精确键、课题组、版本、核对人/时刻。保留账号、申请、邮箱、密码、资格、角色/head；不增加工单、邮件、登记或任免。仅当前admin/head办理，取锁后复核身份与目标版本；CSRF、no-store、白名单和短事务沿现有合同。字段只trim，不加长度限制或猜别名。保存前仍旧关联；失败共同回滚，未知结果先读后决定，不重放。

X内顺序无子agent，不执行Git或独立首评。仅X隔离依赖、runtime虚构库和MockSMTP；不prepare、不读个人配置/库/凭据、不真实发信。开发自检首交付后停服务、停review，人工接受留空；58点保持。2026-11-30零点前未完成则保存停工，不跨日赶工。

## I/O & Edge-Case Matrix

| 情景 | 结果 |
|---|---|
| 空白/额外字段/不合法版本 | 422、就近纠错、无写入 |
| 他人平台键/旧资料版本 | 409、保留胜者、提示核对 |
| 未登录/无权/失效登录/错误CSRF | 拒绝且无资料泄露或写入 |
| 读失败/数据库忙/提交未知 | 分别重试读、503未保存、先核对结果 |

</frozen-after-approval>

## Code Map

- `backend/app/data/membership_review.py`：已有profile写入、版本递增及唯一约束；复用读源。
- `backend/app/services/auth.py`、`backend/app/data/database.py`：复用当前授权和显式事务，不改会话机制。
- `backend/app/services/platform_lookup.py`：P08已读当前profile，不另建共享数据源。
- `frontend/src/views/ManagementMembersView.vue`：P10原页，挂载资料维护组件；保留审核和撤销。
- `frontend/src/auth.js`、`api.js`：复用身份核实与代次，处理核实期间清空状态的生命周期。
- `backend/tests/test_membership_review.py`：正常前置用注册/登录/申请/CLI/审核，不能用fixture替代完整联动。
- `tools/lab_runtime.py`、`RUN-BASELINE.txt`：虚构运行唯一入口；保持原字节。

## Tasks & Acceptance

**顺序计划：**
- [x] `backend/app/data/member_profile.py`：新增原profile查询/条件更新，沿同一版本与唯一规则。
- [x] `backend/app/services/member_profile.py`、`backend/app/api/member_profile.py`、`backend/app/__init__.py`：增加管理资料读写入口；授权、白名单、版本、唯一及事务回滚。
- [x] `frontend/src/member-profile.js`、`frontend/src/components/MemberProfilePanel.vue`、`frontend/src/views/ManagementMembersView.vue`：同页选目标、核对后保存/取消编辑、字段纠错、重试与未知结果核对、失权清理。
- [x] `backend/tests/test_member_profile.py`、`frontend/tests/member-profile.test.js`：验证以下完整AC的当期断言，双连接竞争及第三连接、故障/忙碌、生命周期/草稿/晚响应。
- [x] `tools/story17_runtime_check.py`、`tools/story17_edge_check.py`：在runtime虚构库及新副本验证真实前序、两模式、重启与实际Edge；工具失败及重测如实记录。
- [x] `evidence/implementation/1.7/development-01/`：命令/cwd/读写路径、问答、失败修复重测、前后哈希、含新增文件完整差异、逐AC证据及人工指南；本X状态交付时仅review。

**AC（编号对应主文，Given/When/Then）：**
- 01：Given已核对目标，When管理者同页修正一项/两项，Then原ID及他人资料保留、版本和核对元数据同步。
- 02：Given未保存/申请草稿，When查询或取消/离开/拒绝，Then旧profile生效、不批准申请。
- 03：Given空白/原键/他人键，When前后端核验，Then必填、精确独立唯一、原键不误报。
- 04：Given成功A→B或只改课题组，WhenP08新查，ThenB正确、A真实空、同一当前邮箱。
- 05：Given不同权限/CSRF/伪造字段，When读写，Then当前管理权及锁内复核、拒绝无写入。
- 06：Given同版本或不同目标争同键，When独立请求并发，Then一胜一冲突、第三连接核对胜者全部字段。
- 07：Givenactive/revoked/admin/head目标，When改资料，Then身份资格角色不变；未来登记归属/终态待接续。
- 08：Given故障/忙碌/丢响应，When保存或读，Then原子回滚/明确拒绝/先核对不重放；只读不改时刻。
- 09：GivenEdge三种窗口与长/特殊文本，When键盘及越权请求，Then正式同页布局、转义/参数化、无泄露/持久缓存、失权丢晚响应。
- 10：Given真实前序审核资料，When查旧→修改→查新→重启，Then权限与持久化一致、有效对照下未授权零内容，保留真实证据与未执行项。

## Implementation Notes

- 2026-11-29：操作者原话“1. 保留完整规格，同意并继续实施”，17:54:54+08:00首次观测并从磁盘重读；冻结内容保持。Git禁止，baseline_commit留空，声明版本和独立哈希分别记录；不以声明冒充实际HEAD。
- 复用当前profile结构，不新增迁移；新增分层资料端点及P10组件，新增36项后端/26项前端场景。额外复用`frontend/src/platform-lookup.js`既有空白规范化函数，仅导出以避免JS/Python集合偏差；`frontend/src/styles.css`固定桌面长页导航，组件按钮间隔沿tokens。
- 前端暂态身份导致目标绑定丢失、Unicode空白偏差已保留失败并修复；工具回显/握手/复跑前置失败另记，不冒充产品或首评问题计数。原始日志见本组SESSION/report。
- 后端约定回归491通过/1指定deselect（另ignore整份Git checkout测试）；后加管理对象保留用例后，1.7针对性36项通过。前端最终228通过；最终CSS细调后构建及两模式实际Edge均通过。Edge158.0.4370.45、独立headless配置、三种尺寸，实际重启原Cookie及资料版本保持。未做A人工检查。
- 只用X/runtime虚构副本或既有虚构基线、MockSMTP，无真实邮件/AutoDL/个人库。最终Edge检查推进虚构库版本，已通过真实API保留短关联并恢复Lab_乙资格，不prepare回退。服务全部停止。
- 交付辅助器新增`tools/story17_command.py`与`tools/story17_delivery.py`，保存命令/cwd/输出、含新增文件差异、前后指纹及附件。开发自检不接step-04；登记和真实角色联动按E1-R2/E1-R4保留，累计接受58点。
- 18:32:00+08:00：已读取基于变更前快照生成的完整backend/frontend/tools/documents差异，逐任务及矩阵核对；结果见本组self-check.md。置in-review及X原生review，未执行独立评审或A接受；后续仅交付指纹核对与停止。

## Spec Change Log

## Review Triage Log

## Design Notes

采用独立profile端点和P10组件，避免把申请版本与资料版本混用。已有0003足够，不新增迁移；审核继续以当前profile版本递增和平台独立唯一写入。规格单一交付目标，当前无待人工裁决的业务缺口。持久化只操作可恢复的虚构副本，无外部副作用。

## Verification

- `uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints -q`：按共同约定排除Git写入/历史依赖两项，不称全量。
- `npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`：前端与构建。
- 按`RUN-BASELINE.txt`启动demo 8041、development 5041及Vite 5141；实际Edge检查三种窗口、焦点/Tab、错误/取消、重查和失权；重启读回保存结果，结束后核对端口释放。
- 测试临时目录指向X的runtime，锁和依赖版本记录；独立首评与A本人验收不在本阶段执行。
