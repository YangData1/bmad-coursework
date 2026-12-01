---
title: '故事2.2：在目标服务器创建本人使用登记并核对保存结果'
type: feature
created: '2026-11-30'
status: in-review
route: dispatch
review_loop_iteration: 0
story_key: '2-2-在目标服务器创建本人使用登记并核对保存结果'
baseline_commit: cd620e756c4252d56ad210e646dbf7bedfcd3fec
context: ['AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/implementation-artifacts/epic-2-context.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

从已交付清单进入真实目标，创建并核对本人具体未来预计或无法预计登记。正式范围及全部15项AC以[故事2.2](../planning-artifacts/epics.md#故事22在目标服务器创建本人使用登记并核对保存结果)为准，本规格只组织实现，不缩减契约。

## Boundaries & Constraints

复用当前账号/资格、服务器和公共隔离机制。锁内复核身份、enabled、已有登记和严格未来；稳定外键、未结束部分唯一、最外层单次提交。UTC毫秒、接口Z、北京时间输入/显示；管理员仍只能创建本人登记。无个人库/凭据/真实邮件、规则修改、Git暂存提交推送或子agent。不开发2.3及后续操作；自检后停review，人工结果留空。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 结果及异常 |
| --- | --- | --- |
| 创建 | at+带时区严格未来 / unknown+空时间 | 保存本人原目标，初始version=1、两时间相等、结束字段空；错误422且不写 |
| 已有 | 同人同台未结束 | 409 REGISTRATION_EXISTS指向本人原记录，不覆盖；他人同台可成功 |
| 失权/目标 | 旧登录、无资格、伪造、停用、不存在 | 按契约401/403/409/404；无越权内容或写入 |
| 故障 | 锁超时/提交前异常/响应丢失 | 503或回滚；结果不明先读回原目标，不自动重放 |
| 读回 | 预计已到/unknown/切换目标或身份 | 派生提示且不改库，丢弃旧响应，不错填他处 |

</frozen-after-approval>

## Code Map

- `backend/app/data/database.py`：复用transaction/get_db/teardown，保持显式SQL及连接关闭。
- `backend/app/services/auth.py`：复用require_scope；`services/registration.py`是账号注册，复用时钟/ISO，不混入使用登记。
- `backend/app/{api,services,data}/servers.py`：现有清单及白名单；扩展目标读取。
- `frontend/src/{api,auth,servers}.js`：复用CSRF、身份代次、时间格式和核实方式。
- `backend/tests/conftest.py`：公共隔离；现有身份测试助手完成真实业务前置。

## Tasks & Acceptance

**Execution:**
- [x] `backend/migrations/0008_usage_registrations.sql`：登记全字段、外键、状态一致性及部分唯一；旧迁移保持。
- [x] `backend/app/{data,services,api}/usage_registrations.py`：创建及本人未结束读取；扩展servers目标读取；`backend/app/__init__.py`注册接口和真实详情深链接。
- [x] `frontend/src/usage-registrations.js`、`views/ServerDetailView.vue`：目标/身份核实、表单/读回、单调计时、未知核对、失权清理；`router.js`、`views/ServersView.vue`、`App.vue`、`styles.css`接通详情、导航及样式。
- [x] `backend/tests/test_usage_registrations{,_concurrency,_continuity,_migration}.py`及`frontend/tests/usage-registrations.test.js`：覆盖矩阵和全部适用AC。
- [x] `scripts/verify_usage_registration_runtime.py`、`verify_usage_registration_edge.mjs`、`usage_registration_manual.py`：新虚构环境、两模式及重启、Edge操作、限定目标启停。
- [x] `evidence/acceptance/2.2/`、`README.md`及本规格/冲刺状态：逐项证据、失败历史、三项一批指南、独立评审请求、完整差异/新增文件/SHA-256清单。

**Acceptance Criteria:**
- Given有效成员及真实清单，When创建两种预计并刷新/重启，Then满足正式AC-01—04/09/14/15。
- Given真实登记及各身份，When直请求、等待失权、发生故障或旧响应，Then满足AC-05/07/08/10/13，NFR-1逐入口零泄露且有正向对照。
- Given同一临时文件库及独立会话/连接，When同步执行A/B/C各10轮，Then AC-06全部反馈、内容、数量和归属通过，第三连接核对且留请求/事务时序。
- Given本故事真实登记，When经既有API撤销、重申/拒绝/重审、核对关联、换邮箱和找回，Then AC-11/12稳定归属及旧登录拒绝通过；未来联合回归保持待验证。

## Implementation Notes

- A回复“批准并继续”。批准后首次工具观测为2026-12-01T13:30:38+08:00；重读磁盘规格未发现外部改动，先确认ready-for-dev后按step-03进入in-progress。冻结块保持原文。首次开工仍为2026-11-30T23:45:35+08:00，不因续聊或跨日改写。
- 顺序完成实现及自检，未派生agent。新增登记三层及迁移、目标详情/本人区、身份/目标代次和未知结果核对、正式时间及回归。只在临时虚构库/MockSMTP执行，无个人库/真实邮件/Git写入。
- 595项适用后端全量回归通过；末次受影响后端57项通过（含完整30轮），前端314项及构建通过，runtime-07两种模式Edge/真实浏览器后退/重启通过；数量重叠不相加。I/O矩阵五行均有实际通过测试，详见[逐AC自检](../../evidence/acceptance/2.2/report.md)。
- 首轮失败、修复和复测分别留存；当前Git专用6项因内部暂存操作未执行，原历史迁移用例恢复执行，影响已披露。未交付的后续共享/终态/角色业务明确待验证。
- [完整源码差异和指纹](../../evidence/acceptance/2.2/delivery/manifest.json)、[每批三项人工指南](../../evidence/acceptance/2.2/manual-check-guide.md)、[新聊天独立评审请求](../../evidence/acceptance/2.2/independent-review-request.md)已准备。R1—R3行动落实中，人工反馈和效果未填。
- 按用户边界停在in-review/原生review；独立评审交由新空白聊天执行，本聊天只做开发自检，Review Triage Log仍空。未执行技能默认子agent评审、标done或提交Git。

## Spec Change Log

## Review Triage Log

## Verification

根目录运行`uv run --frozen python -m pytest`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`，按影响确定适用范围并明确排除原因/影响。新增迁移须验证空库、v7保留升级/备份和重复校验；不继承旧测试排除为永久豁免。Edge两模式真实操作覆盖键盘、错误、未知、身份/目标切换、1280×720/1440/窄窗及持久化。命令/结果在执行前均为计划。
