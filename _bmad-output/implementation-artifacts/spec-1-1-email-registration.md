---
title: '故事1.1：通过邮箱验证注册本人系统账号'
type: feature
created: '2026-11-22'
status: done
accepted_at: '2026-11-23T02:04:11.412479+08:00'
acceptance_record: evidence/acceptance/1.1/acceptance-decision.json
route: dispatch
review_loop_iteration: 0
baseline_commit: 8c3177de7754025502783871d8eae2a6eae4944c
story_key: 1-1-通过邮箱验证注册本人系统账号
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="本次用户明确委托正式故事；技术步骤已授权顺序推进">

## Intent

实现已批准[故事1.1全部14项AC](../planning-artifacts/epics.md#故事11通过邮箱验证注册本人系统账号)：同页填写资料、验证邮箱，原子创建唯一正式账号，回登录入口明确提示。批准原契约不重写；完整AC以epics及其原始来源为准。

## Boundaries & Constraints

沿用T-01、PC-02/08—11/13—16及technical-contract。只有accounts、email_flows、email_challenges新增业务表和0002迁移，0001及SQL LF保护保持。显式bootstrap，无自动登录、无资格/管理提权。无密码登录、申请、T-02或其他故事实现，1.7/2.1冻结。无关日志原样保留，无Git提交推送。

真实邮件前先模拟测试。真实QQ收信须配置仅留本机，发信前说明收件对象和用途并等A明确确认；缺依赖如实未执行。开发自检后停review，新聊天评审及A人工接受另办。

## I/O & Edge-Case Matrix

| 场景 | 输入/前置 | 预期行为 | 异常反馈 |
| --- | --- | --- | --- |
| 正常注册 | 有效资料及当前正确码 | 一个none/member账号，消费且关闭，不登录 | 回P01明确提示 |
| 输入/唯一 | 登录名、密码、邮箱边界或重复 | 后端独立拒绝，不改原账号 | 422字段错误/409重复 |
| 绑定/时间/次数 | 错scope/能力/代次，600秒，第五错 | 拒绝；错误次数提交；已用不可重放 | 明确原因和重办路径 |
| 重发 | 跨浏览器同scope，60秒前/边界 | 过早不改；合法新代/新能力废旧且码不同 | 409及服务端重发时刻 |
| 邮件异常 | 接受、失败、未知、回写失败、晚回调 | 一次锁外加密调用，状态诚实；不复活旧码 | 明确失败/结果未确认 |
| 并发/故障 | 同码或同登录名竞争、中段故障 | 最多一次账号创建/消费，共同回滚 | 冲突/故障；第三连接核对 |
| 请求/UI | 缺CSRF、伪造权限、响应丢失 | 不越权，不泄密；结果不明先核对 | 不自动重放 |

</frozen-after-approval>

## Code Map

- `backend/app/data/database.py`：复用独立连接、显式SQL事务及关闭。
- `backend/app/data/migrations.py`：复用编号链、backup和原始字节校验，不改变语义。
- `backend/app/config.py`、`infrastructure/mail.py`：复用隔离测试入口，补QQ适配。
- `backend/app/api/__init__.py`、`responses.py`：统一CSRF/JSON，新增注册路由与领域错误。
- `frontend/src/api.js`、`styles.css`：复用fetch、内存CSRF及tokens。
- `frontend/src/views/SetupView.vue`、`App.vue`、`router.js`：保留运行准备，加入两步注册及登录承载。

## Tasks & Acceptance

- [x] `backend/migrations/0002_registration.sql`：仅三表及必要绑定约束；验证空库/旧库升级和SQL保护。
- [x] `backend/app/services/registration.py`、`data/registration.py`、`services/registration_inputs.py`：输入、准备/消费、唯一/时限/计数与原子性。
- [x] `backend/app/infrastructure/mail.py`、`api/registration.py`：真实适配、异常回写与响应白名单。
- [x] `frontend/src/views/RegisterView.vue`、`LoginView.vue`及共用表单：两步/错误/冷却/核对结果/回登录。
- [x] `backend/tests/test_registration*.py`、`test_mail.py`及前端测试：矩阵边界、真实独立连接竞争和故障；保留失败/重测。
- [x] `scripts/verify_registration*`、README、故事证据/度量与评审交接：实际运行/Edge、逐项AC与未执行项。

验收逐项Given/When/Then继承epics AC-1.1-01—14；不能以模拟SMTP、自检或截图代替真实收信、新评审或人工接受。

## Implementation Notes

2026-11-22：完整核对根规则、正式故事/来源、README、计划、T-01接受与metrics口径。HEAD匹配指定基线，唯一无关未跟踪文件保持。用户授权覆盖技能默认子agent、额外规格审批、自动评审/done/提交步骤；本聊天只做开发自检，真实发信另确认。

## Spec Change Log

## Review Triage Log

开发首次送评审时尚无新聊天评审（历史状态保留）。

| 事件 | 结论与证据 | 路由/当前处理 |
| --- | --- | --- |
| S11-REVIEW-001 | medium/P2，首轮新聊天确认前端拒绝后端合法接受的IDNA等价域分隔符；本人核对报告、原复现和新增回归的修复前3项失败，问题成立 | patch；仅扩展前端域分隔符，原始输入/后端校验不改。round-02于2026-11-23复验通过并关闭；首轮需修改保持。A后续完成分批人工验收并明确接受，见D-134 |

## Design Notes

注册草稿将login_name/key及密码哈希保存在flow，提交版本随代次递增。能力摘要绑定当前流程；最终核对请求的代次与资料版本。结果核对接口必须持相同能力，只返回本次是否完成，避免公开邮箱查询成为身份泄露入口。此为授权范围内实现细化。

## Verification

- `uv run --frozen python -m pytest -v`：后端及既有基础回归。
- `npm.cmd --prefix frontend test`及`run build`：前端/构建。
- 专用临时库和MockSMTP的Edge/CDP流程：两步骤、键盘、错误、冷却、结果核对、窗口和重启。
- 真实QQ、A操作、新聊天评审分别记录；未执行保持未完成。

实施状态：2026-11-22T22:14:36.955585+08:00 开发自检就绪送review；真实QQ、新聊天评审、A人工接受未执行。详细逐项边界见evidence/acceptance/1.1/report.md；本次不标done。

2026-11-22后续接续：A实际收到QQ验证码并成功注册。仅更新配置/验收记录与当前交接，没有应用代码变更。独立只读核对1账号、none/member、accepted、消费/关闭一致；见evidence/acceptance/1.1/real-mail-summary.md。原封存保留，当前新快照为evidence/reviews/1.1/after-real-mail。其余人工、新评审和最终接受仍未完成，保持in-review/review，不计完成点数。

2026-11-23 S11-REVIEW-001修复接续：依用户明确委托进行最小patch，非规格/规则变更。生产代码只扩展邮箱域分隔符；前端22/后端针对20及完整150、IDNA页面和既有运行回归均通过。首轮需修改和验证脚本前置失败保留；见../../evidence/reviews/1.1/fix-001/report.md。继续in-review/review，不启动子agent、不自行评审关闭/done/提交，不进入1.2。

2026-11-23最终接续：round-02独立复验通过并关闭S11-REVIEW-001；A亲自完成既定人工检查，收到[14项AC及DOD汇总](../../evidence/acceptance/1.1/final-acceptance-summary.md)后明确回复“接受”。接受记录时间为2026-11-23T02:04:11.412479+08:00（收到决定后首次观测，非倒填个人点击时刻），D-134及[接受证据](../../evidence/acceptance/1.1/acceptance-decision.json)保存原话。状态由in-review/review同步done，计原批准13点；前述各阶段记录保留其时点事实。完整当前结果/运行/交付和后续义务见[收口](../../evidence/acceptance/1.1/closeout.md)，未测分钟留空。没有规则/AC变更、Git提交推送或下一故事开工；1.7/2.1继续冻结。
