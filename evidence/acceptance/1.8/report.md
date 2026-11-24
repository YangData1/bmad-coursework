# 故事1.8开发自检报告

**开发自检完成，送新聊天独立评审；规格in-review、原生review。真实QQ收信、A本人检查及最终接受均未完成。** 本故事8点尚未计入，累计已验收仍42点。所有发码测试使用MockSMTP，真实发信0；个人库、个人配置和既有凭据未读取或修改。冻结1.7/2.1及其他故事未开工。

## 基线、来源和实际实现

起始及当前HEAD/main：`823de9ab3ca313d9bbb418d137f168154676326a`。开始时工作区干净，当前为本故事未提交工作区，无暂存/提交/推送。规则、正式故事12项AC、依赖及契约核对见[preflight.md](preflight.md)和[原始指纹](preflight.json)；A回复“1”批准具体规格并继续，仅记录D-160，不是人工验收或真实发信确认。

- P05“我的账号”增加填写新地址→同页验证码→验证并更换，明确区分当前生效与待验证地址，沿正式深蓝/蓝紫、标签/焦点/44px控件和共用组件。普通错误保留新地址，验证码操作后清空；发送未知与最终提交未知分别提示，最终未知先读取本人当前邮箱及版本，不自动重放。
- 新增本人`POST /api/me/email-change/start`和`.../complete`。本人ID取会话，none/active/revoked均可；取写锁后重验会话，flow绑定本人/用途/新目标/代次/原email_version及auth_version。开始与最终都检查目标邮箱唯一，沿既有trim/IDNA/本地部分保留规则。同一当前邮箱返回无需更换，不浪费发信。
- 更新邮箱/键、email_version+1、一次消费、旧邮箱版本关联的未完成change_email/reset_password flow关闭/挑战作废共同提交，中段异常全部回滚。保持账号ID、登录名、密码哈希、auth_version、资格、管理身份、head归属和profile；不增加批量登出。
- 注册与换邮箱复用`email_verification.py`的挑战生成、HMAC、码检查/错误计数、SMTP提交和发送回写。600秒/60秒/5错不变；网络在事务外，accepted/failed/unknown与验证分开，回调仅改本代发送字段。原注册完成点保持，原注入时钟/发送回写的测试仍可用。
- 账号本人白名单增加email_version，供本次结果核对；P08继续JOIN accounts当前邮箱，没有联系地址副本。现有0001—0004已含所需结构，未新增/修改迁移或依赖；reset_grants、服务器/登记等未来实体没有预建。

## 实际验证结果

下列日志按真实顺序保留，不以最后通过覆盖较早失败。

| 验证 | 实际结果 | 原始证据 |
| --- | --- | --- |
| 共用机制初步回归 | 104项通过 | [backend-common-01.log](runs/backend-common-01.log) |
| 换邮箱首轮规则/竞争 | 39项通过 | [backend-change-01.log](runs/backend-change-01.log) |
| 后端最终全量 | **387项通过**，含本次新增41项；注册/登录/申请/审核/查找/撤销及迁移/权限/SMTP均回归 | [backend-all-01.log](runs/backend-all-01.log) |
| 前端最终全量 | **180项通过**，含本次新增23项 | [frontend-06.log](runs/frontend-06.log) |
| Vue构建 | 成功，47模块；最终JS为index-aI3R7oca.js，CSS为index-D592tjJQ.css | [build-02.log](runs/build-02.log) |
| 本故事Edge主闭环 | demo及development两模式，通过实际稳定Edge原生CDP键盘/页面/API；1280×720/100%、1440参考及640窄窗、长目标/发送失败/未知、错误码/丢最终响应、P08/新旧登录、pending/正式撤销/角色及旧页/退出/后退；同库重启保持 | [runtime-04/results.json](runtime-04/results.json)、[demo Edge](runtime-04/demo/edge/results.json)、[development Edge](runtime-04/development/edge/results.json) |
| 前序审核真实链路回归 | 两模式Edge/真实审核/补正/重启通过；普通admin/降级的既有fixture边界仍明确 | [regression-review-01/results.json](regression-review-01/results.json) |
| 原context时序 | Waitress及Vite两路径通过 | [日志](runs/regression-context-01.log)、[Waitress](regression-context-01/waitress/result.json)、[Vite](regression-context-01/vite/result.json) |
| IDNA规范化回归 | test模式7账号/7次Mock邮件通过，真实SMTP0 | [结果](regression-idna-01/result.json)、[日志](runs/regression-idna-01.log) |
| 人工隔离副本 | 正式原API/CLI/审核前置，尚未撤销/换邮箱；新manual启动入口smoke通过，业务未改 | [准备](manual-session-01/preparation.json)、[smoke](manual-smoke-01/results.json) |

实际环境：Windows，Python3.14.5/SQLite3.50.4，Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0、Waitress3.0.2、pytest9.2.0、email-validator2.3.0；Node24.16.0/npm11.13.0、uv0.13.9。Vue/Vite/Router版本及锁保持。实际Edge`158.0.4370.33`；本聊天为headless自动操作，不冒称A手工浏览器验收。

## 逐项AC证据

本表的“通过”限开发实际执行的断言。AC12中的真实收信尚未完成，因此不称12项全部验收通过。

| AC | 当前结果与关键可观察事实 | 对应证据 |
| --- | --- | --- |
| 01 验证前原址 | 模拟断言通过。发码后第三连接账号不变，旧邮箱仍能登录；Edge的P05和另一有效成员P08均旧址，错误/发送失败/取消不换址 | `test_old_until_verified_and_atomic_identity_and_sessions`、`test_invalid_email_keeps_old_and_flow`；runtime-04 |
| 02 原子替换/身份 | 模拟断言通过。仅email/email_key/version改变，原密码/auth_version/资格/管理/profile/head保留；两个原会话继续属于同一ID | 上述正常测试、`test_real_revocation_contact_login_and_head_preserved`；runtime-04的headContext及before/after |
| 03 规范化/唯一 | 通过。格式/换行拒绝，IDNA域键一致、本地部分不改；发码后被注册占用拒绝且不消费；注册↔换绑真实重叠两种顺序各只有一个成功 | `test_normalization_and_duplicate_at_prepare_and_finish`、`test_registration_and_email_change_share_unique_key[register/change]`，全量日志含独立连接trace/响应及第三连接结果 |
| 04 本人/用途绑定 | 通过。合法none/active/revoked可办，匿名/CSRF/伪造字段/其他账号/用途/目标/代次/token拒绝；等待期间登录版本变化后锁内拒绝，无修改 | `test_auth_csrf_whitelist_and_cross_account_purpose_target`、`test_lock_wait_rechecks_session[start/complete]`；runtime-04 pending及正式撤销矩阵 |
| 05 码/时限/计数 | 通过。001234保留0，非六位ASCII字符串拒绝；599999ms可成功、600000及之后拒绝；第1—5错各次落库，第五错后正确码仍拒绝，一次成功不可再用 | `test_ascii_string_format`、`test_expiry_boundary`、`test_fifth_error_is_committed`；backend-all-01 |
| 06 重发 | 通过。59999ms拒绝不变token/代次/原挑战；60000ms新代且新数值不同；发送失败不恢复旧码。同scope两会话并发只一代成功、不向另一请求泄露能力；重发↔验证两序符合 | `test_resend_boundaries_distinct_code_and_failed_no_restore`、`test_same_scope_resend_gate_across_sessions`、`test_controlled_resend_and_fifth_wrong_competition`；前端取消/冷却/刷新测试 |
| 07 发送/晚回调 | 模拟通过。未配置无flow；回写失败为unknown且prepared仍能验证；SMTP等待期间独立写入及新代消费可提交，晚回调不改变作废/消费/代次。接受后QUIT等分类由共用真实适配器单元测试回归；实际QQ未执行 | `test_unconfigured_and_callback_failure_prepared_usable`、`test_smtp_wait_allows_write_and_late_callback_cannot_revive`、既有`test_mail.py`；runtime-04失败/unknown页面 |
| 08 竞争消费 | 通过。三个场景均独立请求/线程/连接、屏障重叠；同码、同账号两目标、两账号同目标，均仅一个200，其余409，第三连接只一版本改变/一次消费 | `test_overlapping_finish_only_one_winner[same_code/same_account_targets/different_accounts_target]`；全量日志的trace/responses/third_connection |
| 09 原子/旧能力 | 通过。分别在换址、消费、旧能力关闭后注入故障，账号/flow/challenge与故障前完全一致；去除故障后同流程手动重测成功，其他旧版本能力关闭并拒绝 | `test_fault_rolls_back_all_then_retry[replace_email/consume/close_old_capabilities]`及竞争旧版本分支；reset_grant尚未引入，待1.9 |
| 10 登录/查人/撤销 | 通过。新邮箱及原登录名/原密码登录原ID，旧邮箱拒绝；P08读取新址与原关联。正式P10撤销后原Cookie本人换绑仍revoked，P08有效查询者可查新址/停用提示，目标本人403；head改址不丢职责 | `test_real_revocation_contact_login_and_head_preserved`、backend-all-01；runtime-04全部闭环及headContext |
| 11 同页/旧页/未知 | 自动通过。三窗口/长地址/键盘/字段关联/焦点及44px，错误保留普通输入；真实保存后丢响应只POST一次，GET核对；发送未知与保存未知分别反馈；退出后晚响应/后退不回填，核实失败不冒报撤销；no-store/持久存储空 | frontend-06的23项新测试；runtime-04截图、checks/measurements/safety/cache及原context回归；本人验收未执行 |
| 12 真实收信/证据 | **部分通过，真实QQ待验证**。Mock闭环/两模式/重启/异常/竞争/回滚及当前共享正向对照均通过；没有真实发信、实际QQ收信或用真实码完成，不以此前1.1替代 | runtime-04、全量/前端日志、[剩余义务](#剩余义务与交接)、[人工记录](manual-acceptance.md) |

## 失败、修复及矩阵自检

[failure-history.json](failure-history.json)保留真实过程：前端首轮173通过/3失败（身份核实中null账号错误清流程），第一次修正未完整解决、第二轮仍3失败；第三轮176通过。扩展晚失败/另一页改址反例后176通过/3失败，修复序号及邮箱版本清理后179通过；再补跨目标scope验证最终180通过。两项产品自检事件分别关联PC-14与PC-08，属开发期修正，未称独立评审或done后返工。

runtime-01因为浏览器工具在P08找账号页退出按钮而失败，修正导航到P05后runtime-02两模式通过。布局/长文本/发送分支补查为runtime-03两模式通过；再加退出后晚响应/head/后退，为最终runtime-04两模式通过。工具错误不计产品缺陷。没有删除早轮日志、截图或把早轮改成最终通过。

规格矩阵逐行核对：换绑/拒绝由正常与权限/唯一测试覆盖；重发由时间/错误/并发及前端scope测试覆盖；邮件由模拟异常及真实适配器单元测试覆盖；竞争/故障由独立文件库/连接及三处故障覆盖；旧页/丢响应由真实createAuth反例和两模式Edge覆盖。以上覆盖用例已在所列输出执行且无skip，不以存在但未运行的测试充数。源码完整差异另作本聊天顺序自检，不冒称新聊天独立评审。

## 送审材料与操作入口

- [完整源码补丁](../../reviews/1.8/delivery-01/source.patch)、[全部修改/新增文件](../../reviews/1.8/delivery-01/files.txt)、[逐文件SHA-256及原字节大小](../../reviews/1.8/delivery-01/manifest.json)。以真实基线生成，含所有新增源码，在临时目录实际重放；没有暂存或ZIP。
- [新聊天独立评审请求](../../reviews/1.8/new-review-request.md)和[开发顺序自检](../../reviews/1.8/self-check.md)。新的评审聊天须重新读取根规则、主文及正式契约，按完整差异审阅，不把本报告当独立结论。
- [人工指南](manual-check-guide.md)分四批、每批三项；[人工记录](manual-acceptance.md)保持0/12、未接受。人工副本当前源码/构建匹配，服务smoke结束后已停，不占用个人运行环境。

复验命令（新运行输出目录须换名，保留旧轮）：

```powershell
uv run --frozen python -m pytest -v -s
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_email_change_runtime.py --output .analysis/email-change-new-check
```

## 剩余义务与交接

1. 真实QQ：先明确隔离测试库绝对路径、收件地址、换邮箱用途及预计数量，再等A明确确认；不要求贴SMTP秘密，不读取个人配置或既有凭据。未执行不算AC12完成。
2. 新聊天独立评审、A每批至多三项亲手检查和最终明确接受均待执行；当前review/in-review、accepted_at空，不计8点，不自动done。
3. 1.7实际关联修正、1.9旧邮箱reset_grant失效/找回、史诗2登记归属/各终态/当前邮箱、史诗3实际任命/降级/交接继续待对应故事接续。当前只核对已具备profile不变、已有flow失效及当前入口NFR-1；NFR-2不适用，不宣称全系统NFR或现实外部价值已验证。

本轮没有新增人工选择题或改变批准契约。个人有效分钟、等待、准确聊天ID/会话数/消息数无可靠值时留空，不按墙钟/点数估算。1.7/2.1继续冻结，其他故事不开工，不结束冲刺，不进行Git暂存提交推送。


2026-11-24T20:48:37.279637+08:00 S18-REVIEW-001（P2既有测试隔离）经A明确委托开发修复：公共pytest前置内置临时配置根/环境清理/个人文件及库/真实SMTP网络阻断，新增虚构副本普通入口和防护反例。产品/前端/规则/迁移/锁未改；普通后端390项通过（最新日志见fix-001），原报告有保留/defer/open保持，待原评审独立复验，不自行关闭。原初次隔离事件/受保护重跑、本次虚构红灯及工具失败/修复重测均保留。此前开发全量也经过该既有读取路径，原“未读取个人配置/凭据”表述不作为无保留结论；不读取真实内容确认其是否含凭据。本次修复未读取个人配置/库/既有凭据、真实发信0，人工0/12/接受空，review/in-review及42点保持；冻结1.7/2.1，不提交推送或下一故事。报告evidence/reviews/1.8/fix-001/report.md，复验请求evidence/reviews/1.8/fix-001/recheck-request.md。
