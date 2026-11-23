---
title: '故事1.3：申请成员资格、查看本人结果并补正或重新申请'
type: feature
created: '2026-11-23'
status: done
accepted_at: '2026-11-23T16:13:19.729966+08:00'
acceptance_record: evidence/acceptance/1.3/acceptance-decision.json
route: dispatch
review_loop_iteration: 0
baseline_commit: 49c0d668d1ad6ad13bc99ae3f665d8616e708598
story_key: 1-3-申请成员资格-查看本人结果并补正
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="A明确委托完整正式故事并授权常规实现测试；不另造业务选择">

## Intent

交付[正式故事1.3](../planning-artifacts/epics.md#故事13申请成员资格查看本人结果并补正)全部11项当期适用AC。P04同页办理本人申请、状态/原因、补正和撤销后原账号重申；P05摘要和当前资格一致。原始AC及契约是唯一需求正文。

## Boundaries & Constraints

复用注册/登录/退出/当前授权及IDNA和旧响应保护。新增0003，保留0001/0002和SQL LF；只新增申请及最小已核对profile，申请入口只写申请，不写profile/资格/角色。稳定账号、平台键独立唯一，pending草稿不预占关联。无head仍bootstrap本人事务。

不实现T-02、1.4审核、撤销或其他后续功能；1.7/2.1冻结。结果状态仅用隔离test/MockSMTP合法fixture，不能算真实审核/撤销；不用个人库、不发真实邮件、无网页自批准。无子agent、无暂存提交推送；开发自检后停review，人工接受留空。既有无关根日志不读取/修改/纳入差异或归档。证据不递归收集旧ZIP/补丁或整个evidence。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期 | 失败处理 |
| --- | --- | --- | --- |
| 首次申请 | none、无申请、有效资料 | 本人唯一pending，原账号/邮箱/资格/角色不变 | 空白字段422；普通输入保留 |
| 补正/重申 | rejected当前版本或revoked无pending | 原申请更新pending、版本增加、清旧审核字段；profile不变 | 旧版本/状态409，不覆盖 |
| 展示 | none/active/revoked及合法申请组合 | 当前资格与申请分开，active只看，pending不重提 | 加载/失败/无申请分开 |
| 关联 | 他人已核对占用/本人关联/同键两草稿 | 拒绝他人占用；本人允许；草稿不预占 | 不泄露占用者资料 |
| 授权 | 本人会话、伪造ID/审核字段/旧Cookie/CSRF | 本人白名单；无权和自授拒绝 | 无越权读取和写入 |
| 竞争/故障 | 双首次/双补正、锁等待失权、忙/中段失败 | 一份胜者、不覆盖；共同回滚；GET不写 | 503/409分开；未知先GET核对，不重放 |
| 旧页/UI | 切回/晚响应/换账号、长文本/键盘 | 先核实、旧内容不回填、同页完整可看 | 核实失败可重试，不误报撤销 |

</frozen-after-approval>

## Code Map

- `backend/app/services/auth.py`的current_account/identity，`data/database.py`的显式事务，复用当前本人授权。
- `backend/app/{api,services,data}/membership.py`及`backend/migrations/0003_membership.sql`承载新业务；复用RegistrationError及统一no-store错误。
- `frontend/src/{auth,api}.js`保留1.2核实收口，不重放密码；新增`membership.js`及`views/MembershipView.vue`复用FormField/StatusNotice/tokens。
- `frontend/src/{App.vue,router.js}`、`views/AccountView.vue`接本人导航和准确文案；Flask深链接增加membership。
- `scripts/verify_auth_runtime.py`的test隔离及注册前置可复用；新工具只构造合法测试状态，无正式测试接口。

## Tasks & Acceptance

- [x] `backend/migrations/0003_membership.sql`：最小两表/外键/唯一/状态约束及原库升级回归。
- [x] `backend/app/{api,services,data}/membership.py`：本人GET/POST、白名单/查重/版本/锁后授权、原子保存。
- [x] `frontend/src/membership.js`、`views/MembershipView.vue`和本人导航：同页状态、输入/焦点/未知核对及生命周期保护。
- [x] `backend/tests/test_membership*.py`、`frontend/tests/membership.test.js`：矩阵、真独立连接竞争/第三连接、故障、隐私和旧响应。
- [x] `scripts/verify_membership*`：隔离人工前置、Waitress/Vite及实际Edge1280/1440/640、键盘、异常和状态分支。
- [x] `README.md`和`evidence/{acceptance,reviews}/1.3/`：逐AC结果/边界、三项一批人工指南、新评审请求、完整源码差异/新文件/指纹和大小；度量/冲刺送review。

Given正式故事前置，When执行AC-1.3-01—11，Then逐项核对全部断言并记录真实证据；1.4/1.6及E1-R1—R4未来部分不计通过。

## Implementation Notes

规划核对：T-01/1.1/1.2已接受，main/HEAD与用户一致。无待用户决定的业务缺口；新增SQL仅在临时库执行，个人库升级由人工指南说明。A已确认既有无关日志保留排除。按本次明确授权直接进入实施；顺序内联执行，开发自检不冒充独立评审。

A随后自行删除无关日志；重新Git核对仅余本故事新规格，HEAD未变。未读取日志正文。

开发自检就绪送review：后端221/前端64、干净复现、构建、实际Edge和既有注册/登录回归通过。首轮工具失败及各轮重测留在evidence/acceptance/1.3；新评审/人工接受未执行。详见[开发报告](../../evidence/acceptance/1.3/report.md)。

## Spec Change Log

## Review Triage Log

### Review Findings

- [x] [Review][Patch][P2] S13-REVIEW-001：同页提交pending后读取合法approved/active新结果，仍保留“待管理员人工核对；尚未授予成员资格”旧提示，与当前有效资格矛盾。首轮位置：`frontend/src/membership.js:49—54`。依据AC-1.3-03/10、PC-13；[独立round-01报告](../../evidence/reviews/1.3/round-01/report.md)及原反例保持。fix-001修复后，原评审聊天[round-02独立复验](../../evidence/reviews/1.3/round-02/report.md)通过并关闭同一事件；首轮仍需修改，规格in-review及冲刺review保持；A人工验收/接受未发生。

Rejected：自授资格/profile、锁后沿用旧版本/权限、未知POST自动重放、晚响应回填及bootstrap契约冲突等候选判断，经代码/本轮测试排除；逐项验证依据见round-01报告。不为问题数编造缺陷，不把合法fixture算真实审核/撤销。

## Verification

`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`；新隔离运行脚本、既有注册/登录精确context回归。真实新评审聊天及A人工检查/接受待执行。

## 2026-11-23 fix-001开发修复接续

A明确授权修复S13-REVIEW-001后，按原故事/AC及首轮证据顺序整改。开始新的本人申请读取时清上次操作notice；提交成功及未知GET核对仍各自生成本轮反馈，不隐藏全部提示、不改后端资格规则。

- [x] 开发修复及新增反例：修复前前端70项中65通过/5失败，实际Edge复现pending→approved/active仍有旧“尚未授予”。原失败另存。
- [x] 修复后70前端/221后端、构建、Waitress/Vite各10个同页状态观察点及既有成员资格/登录精确context回归通过；pending→未通过、撤销/原账号重申、未知GET核对、普通草稿/错误恢复均检查。隔离fixture不算真实审核/撤销；新工具未匹配显式GET导致末尾故障注入超时原件保留，修工具后另轮通过。
- [x] 原评审聊天round-02独立复验通过，关闭S13-REVIEW-001；70前端、Waitress/Vite状态转换及申请原运行回归、首轮独立探针原同页触发均通过。A人工检查/接受未执行。

原首轮open/需修改记录保留其时点事实，本次不替评审关闭问题。规格in-review、冲刺review保持，不计5点，不进入下一故事或Git写入。详见[fix-001报告](../../evidence/reviews/1.3/fix-001/report.md)与[复验请求](../../evidence/reviews/1.3/fix-001/recheck-request.md)。

## 2026-11-23 round-02独立复验接续

上段“待原评审关闭”为开发交接时点事实。原评审聊天现已独立验证fix-001及相关状态转换，S13-REVIEW-001关闭，首轮仍需修改；原round-01全部原件保留。最新结果/请求/数据库/浏览器及输入指纹见[round-02报告](../../evidence/reviews/1.3/round-02/report.md)。本轮未修改产品代码或代填人工验收，不标done、不计完成点数、不开始后续故事。

## 2026-11-23 本人明确接受后的收口

A完成M-01—M-11本人检查并逐批确认符合预期，阅读最终11项AC/DOD验收汇总后明确回复“接受故事1.3”。接受落盘观测为2026-11-23T16:13:19.729966+08:00，不是消息发送/个人点击精确时刻，见[接受决定](../../evidence/acceptance/1.3/acceptance-decision.json)。按原批准计5点，规格及原生故事done；1.1—1.3累计已接受23点，另17条backlog，史诗1仍in-progress，不是冲刺结束。

首轮需修改1项P2→fix-001→round-02独立复验关闭原事件历史保持；同一开发/同一评审共2个聊天，PC1/ADR0、个人分钟/等待/消息数缺测不补造。实际Edge158.0.4370.33正式64位；1280×720/100%等按本人对应步骤确认，没有逐值控制台测量原件就不补造。审核/撤销是隔离测试前置，不计1.4/1.6正式功能或完整F1。后台221/前端70及相关Edge证据对应源码保持，收口不改代码、不重复测试。

当前交付以[最终收口](../../evidence/acceptance/1.3/closeout.md)、[准确提交清单](../../evidence/acceptance/1.3/commit-paths.txt)和最终文件指纹为准。旧文段中的review/待接受保留其历史时点，最新接受由本节/acceptance-decision承接。T-02未开始，1.7/2.1冻结，未来真实联合回归按原故事接续；不开始下一项，不自动暂存/提交/推送。
