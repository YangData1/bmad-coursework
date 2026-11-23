---
title: '故事1.2：使用邮箱或系统登录名登录同一账号，并能退出'
type: feature
created: '2026-11-23'
status: done
accepted_at: '2026-11-23T13:24:09.410830+08:00'
acceptance_record: evidence/acceptance/1.2/acceptance-decision.json
route: dispatch
review_loop_iteration: 0
baseline_commit: ff10927b0a1a5063864b91fe88a4106eacad82e3
story_key: 1-2-使用邮箱或系统登录名登录同一账号-并能退出
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="用户明确委托正式故事，常规实施测试直接推进">

## Intent

交付[正式故事1.2](../planning-artifacts/epics.md#故事12使用邮箱或系统登录名登录同一账号并能退出)全部11项适用AC：P01双入口密码登录、P05本人只读摘要、退出回P01。唯一需求仍在epics及其原始来源，本规格是执行索引。

## Boundaries & Constraints

复用1.1的账号、邮箱IDNA键及scrypt，T-01的CSRF/同源/事务。无head继续bootstrap本人范围；不授资格/角色。无结构或依赖变化，不改0001/0002、摘要、SQL LF保护或规则主文。不实现申请、审核、T-02、换邮箱、找回、1.7/2.1或未来提醒业务。受控版本/资格测试明确标注前置，不代替后续真实联合回归。隔离账号/模拟邮件，无真实发信。顺序无子agent，无提交推送，开发自检后停review，人工接受留空。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期结果 | 失败处理 |
| --- | --- | --- | --- |
| 同一身份 | 邮箱/登录名与同一密码 | 同一稳定ID，none/member保持 | 不复制账号 |
| 输入/错误凭据 | 空、格式、大小写/空格、临时flow | 规范标识、原值密码，拒绝错误 | 字段或统一凭据错误，无他人数据 |
| 会话/授权 | CSRF、篡改Cookie、过期版本 | 最小会话、清旧session、新token；当前本人白名单 | 401/422，不切换身份 |
| 受控竞争 | 锁外验证后推进hash/版本 | 旧验证不能签发新版本，当前凭据可用 | 中止原登录 |
| 退出/旧页 | 在途请求、后退、切回、刷新 | 清内容，先核实，旧响应不回填 | 失败重试，不误报撤销 |
| 结果不明 | 登录/退出丢响应 | 上下文核对实际会话，不重放密码 | 无法核对时提供手动核对 |
| 独立会话/UI | 两个真实注册的虚构账号、键盘/长标识 | 各自本人；一人退出不影响另一人 | no-store、无持久敏感存储 |

</frozen-after-approval>

## Code Map

- `backend/app/services/registration_inputs.py`及`frontend/src/registration.js`：复用输入规则，保留IDNA回归。
- `backend/app/data/database.py`：显式事务和finally关闭；登录哈希在事务外，最终复核短事务。
- `backend/app/api/__init__.py`、`responses.py`：复用CSRF、JSON、no-store；认证业务另设api/services/data模块。
- `frontend/src/api.js`、`App.vue`、`router.js`：加入内存身份代次、路由核实和生命周期保护。
- `frontend/src/views/LoginView.vue`、新增`AccountView.vue`：正式P01/P05，复用表单/tokens；未来功能不冒充可用。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/auth.py`：双入口认证、当前本人/权限、退出；不建会话表。
- [x] `frontend/src/{api,auth,router}.js`及页面/导航：核实、代次、防重复、结果核对、本人摘要。
- [x] `backend/tests/test_auth*.py`、`frontend/tests/auth.test.js`：覆盖矩阵、独立会话与受控竞争。
- [x] `scripts/verify_auth*`：Waitress/Vite及Edge完整链、窗口/键盘/故障/旧响应。
- [x] `README.md`、`evidence/acceptance/1.2/`、`evidence/reviews/1.2/`：逐AC证据、人工步骤、新聊天请求、含未跟踪文件的完整差异；同步度量和原生review。

Given正式故事规定的前置，When执行AC-1.2-01—11的操作，Then分别核对原文全部断言；依赖未来业务的部分明确待接续，不计通过。

## Implementation Notes

2026-11-23：已按正式契约顺序实施并开发自检；后端179/前端35、构建、Waitress/Vite Edge及既有注册回归通过。两次测试工具问题和重测分别保留。送review，无新聊天评审/人工接受/提交推送。具体见../../evidence/acceptance/1.2/report.md及../../evidence/reviews/1.2/self-check.md。

## Spec Change Log

## Review Triage Log

2026-11-23，首轮新聊天独立顺序评审S12-ROUND-01：**需修改**，1项P2及1项P3；无子agent，未修复、未人工接受。原生保持review，本规格保持in-review。完整原始依据、准确行号/复现及本轮测试见[独立报告](../../evidence/reviews/1.2/round-01/report.md)；原开发自检及失败历史不改。

### Review Findings

- [ ] [Review][Patch][P2] S12-REVIEW-001：登录成功后的context核实在切走/切回时失效，busy结束后仍checking，P01表单禁用且无重试入口。`frontend/src/App.vue:12—14`、`frontend/src/auth.js:61/78—81`；AC-1.2-08/09，PC-08/13。仅记录后续行动项，不接受旧响应或重放密码。
- [ ] [Review][Patch][P3] S12-REVIEW-002：`frontend/src/views/SetupView.vue:26`仍称“密码登录尚未交付”，与本次真实登录能力及导航矛盾；待直接校正旧说明，保留bootstrap共享/管理边界。

Rejected：无；不是开发自检结论，也不代表A已操作或接受。两项待后续明确修复及复验，不自动进入下一故事。

### 2026-11-23 fix-001开发修复接续

用户明确委托修复后，以上两项已开发整改并重测；原清单保留首轮open时点事实，独立关闭仍待原评审聊天复验，不将本自检当复审。规格in-review、原生review保持。

- [x] S12-REVIEW-001开发修复：busy生命周期核实排队、提交结束补一次当前context、再次被打断转可重试错误，保留序号/代次、不重放POST、核实前不显本人内容。修复前10项时序回归失败，修复后45前端通过；隔离Edge两路径各5场景符合原触发时序，不靠刷新。
- [x] S12-REVIEW-002开发修复：首页和setup别名说明准确，bootstrap限制保持，真实Edge核对通过。
- [ ] 原评审聊天独立复验并决定关闭S12-REVIEW-001/002；A人工检查及接受另办。

后端179、构建、既有登录/退出与注册运行回归通过，旧证据不覆盖；首次测试工具等待中止及修正单列。详见[修复报告](../../evidence/reviews/1.2/fix-001/report.md)、[复验请求](../../evidence/reviews/1.2/fix-001/recheck-request.md)。首轮需修改及未来联合回归义务保持，无Git写入或1.3开工。

### 2026-11-23 round-02独立复验关闭

同一首轮评审聊天实际复验fix-001及相关回归：**通过，关闭S12-REVIEW-001（P2）和S12-REVIEW-002（P3）**。上方首轮及开发交接的open/待复验记录保留其当时时点，最新处置以本节和[round-02报告](../../evidence/reviews/1.2/round-02/report.md)为准。

- [x] S12-REVIEW-001：Waitress/Vite各5个准确context在途时序通过；旧响应废弃、新GET核实、不重放POST，失败/再次挂起后可键盘核对恢复，无需刷新。
- [x] S12-REVIEW-002：两路径实际打开首页及setup别名，旧说明已删除，当前登录/摘要/退出说明准确，bootstrap共享/管理关闭边界保持。

本轮45前端/179后端、构建、原登录/退出及注册运行回归均通过；修复/相关回归范围未发现新问题。首轮“需修改”及round-01全部原字节保留，不改首轮通过率。问题沿原event_id关闭，不新增PC事件，同一聊天不增加不同会话数；人工验收/接受仍未执行，规格in-review、原生review保持，不计5点、不进入下一故事或提交推送。

## Verification

`uv run --frozen python -m pytest -v`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`及隔离Edge脚本。开发自检不等于新聊天独立评审或A人工接受。

## 2026-11-23本人明确接受后的收口

A在九项人工反馈及接受前11项AC/DOD汇总后明确回复“接受故事1.2”；首次接受落盘观测为2026-11-23T13:24:09.410830+08:00，见[接受决定](../../evidence/acceptance/1.2/acceptance-decision.json)。按原批准计5点，规格与原生故事同步done；首轮P2/P3需修改→fix-001→round-02通过关闭历史不改，个人分钟和未提供细节不补造。当前[最终收口](../../evidence/acceptance/1.2/closeout.md)承载运行、证据、后续义务及Git清单。T-02未实施、1.7/2.1冻结，不开始1.3，不自动提交推送；旧review/待接受文段保留其时点事实。
