# 故事1.9开发交付报告

**开发自检通过，送新聊天独立评审；执行规格in-review、原生review，未标done。** 邮箱找回、一次重置凭据、原子改密和全部旧登录失效已实现。真实QQ收信及用码闭环仍待单独安排，A本人检查0项，最终接受未发生；累计已验收业务保持50点，本故事8点未计入。

真实基线和当前HEAD均为`6b94dc1c8b49bc0a25c614372a746819417661df`，分支`main`。开始时工作区/索引干净，当前是本故事未提交工作区；完整新增源码及原字节指纹见[交付manifest](../../reviews/1.9/delivery-01/manifest.json)、[完整源码差异](../../reviews/1.9/delivery-01/source.patch)、[文件清单](../../reviews/1.9/delivery-01/files.txt)。没有暂存、提交或推送，没有ZIP或旧故事证据复制。

## 实现与边界

P01进入P03同页验证当前邮箱，再设置不同新密码。正确验证码立即消费并签发一次grant，截止沿用原挑战；最终在一个短事务中消费grant、替换scrypt密码、递增auth_version、作废旧同用途能力。密码比较和哈希在写锁外，取锁后复核原hash/版本、当前grant及截止；重复或竞争提交不能覆盖胜者，中段异常共同回滚。

复用既有验证码/HMAC、scope、六位ASCII码、600秒/60秒/五错及锁外SMTP机制。新增编号`0005_password_reset.sql`及reset_grants；0001—0004、依赖锁、根规则和公共测试隔离源文件保持。1.8成功换绑同步作废旧邮箱grant，auth_version仍不因换邮箱递增。登录继续沿已有锁外密码验证及锁内hash/auth_version复核。

密码保持8—128 Unicode码点、非全空白/非纯Nd数字、不trim/正规化/裁切、不强制组合，只禁止等于当前密码；实际两次重置证明允许再次使用已成为历史但不同于当前的密码。原ID、登录名、当前邮箱、申请/profile、资格、角色及head归属保持，真实撤销后找回不恢复共享权。成功不自动登录，其他账号会话保持。

P03区分发送未知、验证响应丢失及最终改密结果不明；后两者清除秘密能力，不自动重放，验证未知不能用已消费码再签grant，最终未知可去已有P01手工核对可用凭据。旧页复用身份代次和清理机制，明确提示密码已重置、需新密码，关闭不回旧页，不误用降级继续。后台只有摘要；实际能力仅在对应成功响应与当前页内存短暂使用，密码、码、grant不进入URL、Cookie、日志或持久浏览器存储。

## 实际执行结果

| 验证 | 实际结果 | 证据 |
| --- | --- | --- |
| 首批后端/换邮箱/迁移 | 102通过，30.36秒 | [backend-target-01](tests/backend-target-01.log) |
| 首批并发 | 14通过；真实独立请求/连接、屏障/受控先后及第三连接 | [backend-concurrency-01](tests/backend-concurrency-01.log) |
| 首次普通后端全量 | 459通过、4失败，125.39秒；旧测试对四版迁移/无reset_grants的基线断言失配，原日志保持 | [backend-full-01](tests/backend-full-01.log) |
| 四项修复针对复测 | 4通过，保留原数据/备份/约束/未来入口检查，接续当前第五版结构 | [compat-retest-01](tests/backend-compat-retest-01.log) |
| 最终普通后端全量 | **464通过，141.45秒，无skip**；包含新增“旧改密哈希在途、新一轮真实重置先完成”的反例 | [backend-full-retest-02](tests/backend-full-retest-02.log) |
| 前端全量 | **196通过，无skip**，包含16项本故事模型用例 | [frontend-01](tests/frontend-01.log) |
| 构建 | Vite8.3.8构建成功 | [build-01](tests/build-01.log) |
| 本故事两模式Edge/重启 | demo/development均通过，Edge158.0.4370.33；各四个独立profile、两份同账号旧登录、真实换邮箱/撤销、未知反馈、键盘与三个窗口；同库重启状态一致 | [runtime结果](runtime-01/results.json)、[demo](runtime-01/demo/edge/results.json)、[development](runtime-01/development/edge/results.json) |
| 既有换邮箱两模式 | 正式换绑/撤销/当前联系/新旧邮箱登录及重启通过 | [结果](regression-email-change-01/results.json) |
| 既有审核两模式 | 原API/CLI前置、审核/拒绝/补正/授权/晚响应及重启通过 | [结果](regression-review-01/results.json) |
| 登录context切回两路径 | 已提交登录响应在途切回等时序、首页和本人页面回归通过 | [执行记录](regression-context-01-invocation.log)、[Waitress](regression-context-01/waitress/result.json)、[Vite](regression-context-01/vite/result.json) |
| 注册IDNA浏览器 | 七个虚构地址实际注册/验证/第三连接核对通过，Mock7次、真实SMTP0 | [执行记录](regression-idna-01-invocation.log)、[结果](regression-idna-01/result.json) |
| 新人工副本smoke | 专用虚构副本正常demo启动通过、业务未变，已停止机器smoke进程 | [准备](manual-session-01/preparation.json)、[smoke](manual-session-01/smoke-01/results.json) |

后端直接用普通`uv run --frozen python -m pytest -v -s`入口，不使用外部隔离wrapper；最终TEST_ISOLATION越界尝试列表为空。原1.8公共防护仍在收集期/逐用例清环境、临时配置根及个人文件/库/SMTP网络阻断。防护反例在虚构子进程中故意触发的尝试不是读取现实个人材料，哨兵保持；详情保留在原始全量日志。

运行环境：Python3.14.5、SQLite3.50.4、Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0、Waitress3.0.2；前端Vue3.5.46、Router4.6.4、Vite8.3.8。实际锁指纹见runtime结果及交付manifest，未升级依赖。浏览器用本机正式稳定Edge无界面独立配置和真实HTTP/Cookie/CDP键盘；这是机器操作，不能代替A亲自操作。

运行环境只复制必要应用/迁移/构建源码，在新`.analysis/review-isolated-*`写虚构配置，原API注册/申请→T-02真实CLI→正式审核后运行。当前工具额外清除继承的应用/SMTP配置变量；新人工入口smoke核对当前工具启动。个人配置/数据库/既有凭据未读写，真实发信0；Mock收件箱、新生成工具口令及浏览器配置不入交付。1.8的真实QQ授权没有沿用。

## 逐项正式AC证据

正式原文：[epics故事1.9](../../../_bmad-output/planning-artifacts/epics.md)；实施前来源/逐项Given/When/Then计划见[preflight](preflight.md)。下表“通过”均限开发自检，不是独立评审或人工验收。

| AC | 已执行证据 | 开发结论与限制 |
| --- | --- | --- |
| 01 当前邮箱/公开流程 | `test_public_reset_all_old_sessions_dual_login_and_other_account`、`test_email_key_and_unknown_do_not_reset_original`、`test_real_status_paths_do_not_restore_qualification_or_change_identity`；Edge P01入口及旧址拒绝 | 自动/Mock通过。none/pending/rejected/active/revoked/重申/head均可办理本人找回，不以资格拒绝；只发当前账号邮箱，不泄露他人资料。 |
| 02 格式/时限/重发/次数 | `test_code_ascii_format`、`test_five_errors_commit_and_leading_zero`、`test_expiry_no_extension`、`test_resend_scope_rotation_and_failure_no_restore`；并发scope/重发/第五错矩阵 | 自动通过。600秒边界失效、60秒scope隔离、第五错落库、新代不同值、旧grant/码废弃；失败不恢复。 |
| 03 SMTP和事务外发送 | `test_unconfigured_and_prepared_callback_failure`、发送状态参数、`test_smtp_wait_other_write_and_new_generation_consumed_before_late_callback`，既有16项SMTP协议分支；Edge failed/unknown | Mock/协议模拟通过；等待期间第三连接合法写和新代消费能完成，晚回调不复活旧代。真实QQ未执行。 |
| 04 验证消费/一次grant | 主闭环、`test_verification_failure_rolls_back_code_and_grant`、同码竞争、截止参数；Edge真实验证响应丢失/刷新 | 自动/Edge通过。一次签发、原截止、只存摘要；丢响应不能重新消费原码取第二份能力。 |
| 05 密码策略 | `test_password_policy_raw_codepoints_and_reusable_grant`、`test_same_current_refused_and_historical_password_allowed`；前端策略用例及Edge相同密码纠正 | 通过。原值/码点、Nd/空白边界，相同/不合规不消费grant；历史密码可再次使用。 |
| 06 改密原子/回滚 | `test_completion_failure_rolls_back_everything_then_retry`三阶段、锁外哈希/锁内截止、新一轮重置胜出、数据库忙；换绑废grant故障 | 自动通过。各字段共同成功或完整回滚，锁内重验防覆盖，账号其余字段及其他人保持。 |
| 07 全部旧登录 | 主请求测试和两模式Edge matrix：两份独立旧Cookie各五接口401/SESSION_RESET、双入口新旧密码、另一账号会话、切回/pageshow及晚共享响应 | 通过。旧内容清除、P01准确重置提醒/关闭不回旧页，不自动登录、不采用免输继续。 |
| 08 换邮箱联动 | `test_real_email_change_invalidates_old_reset`（flow/grant）、`test_real_reset_before_old_email_change_rejects_and_email_change_fault_rolls_back_grant`、`test_real_change_and_reset_two_orders`；两模式实际P05→新邮箱找回 | 通过。旧址flow/grant失效，换绑不增auth_version；重置先完成则旧会话换绑401，失败共同回滚。 |
| 09 同码/同grant/登录竞争 | `test_simultaneous_single_winner`、受控重发/五错、`test_login_validated_old_hash_then_real_reset`两种先后、`test_new_reset_wins_while_old_reset_hash_is_in_flight` | 自动真实请求/连接通过；同grant不覆盖胜者，旧密码校验在途不能取得重置后有效新会话。第三连接核对消费/hash/版本。 |
| 10 绑定/CSRF/秘密 | `test_csrf_binding_strict_fields_cross_purpose_and_no_secret_storage`、各用码/凭据反例、日志断言、Edge storage/URL/no-store | 通过。拒绝额外account_id/role、跨用途/目标/代次、伪造/消费/到期证明和CSRF错误；权限反馈无共享数据。能力仅对应成功响应/当前页内存。 |
| 11 原身份/资格/角色 | 真实前置状态参数、原CLI head、1.6真实撤销/重申/未通过及P08有效共享对照；Edge真实换绑后撤销→找回仍403 | 当前入口通过，原ID/profile/申请/资格/角色/head保持。无真实登记或任免/交接，不称完整NFR-1已通过。 |
| 12 同页/UX/未知 | 前端16项、两模式Edge五组复合操作；1280×720/100%、1440×900及640×720、长邮箱/Tab/焦点/44px/截图；原context故障回归 | 当前开发操作通过。验证码验证未知与最终未知分别反馈且无自动重放，身份核实失败不误报，成功回P01。截图另经同一助手目视核对，非人工接受。 |
| 13 邮件/持久化/前序证据 | 上述自动、两模式、四类浏览器回归、同库重启、人工工具smoke | **开发/Mock部分通过；真实QQ收信→用码→双入口/全部旧登录闭环待验证，A本人检查待执行。此AC不记完整通过，故事不能done。** |

## 失败与修复历史

[failure-history.json](failure-history.json)保留初次只读路径猜测错误和四项旧基线断言失败、修正及重测。首轮459/4不会改成通过；最终464增加了一项明确的哈希在途竞争反例，不能把两轮数量简单相减当修复数量。没有发现并隐去的产品失败，也不为凑数生成评审问题。

## 交接及剩余义务

- [新聊天独立评审请求](../../reviews/1.9/new-review-request.md)、[顺序开发自检](../../reviews/1.9/self-check.md)、[交付manifest](../../reviews/1.9/delivery-01/manifest.json)：基线、完整新增源码、文件清单、SHA-256及补丁重放。
- [本人检查指南](manual-check-guide.md)每批最多三项；[人工记录](manual-acceptance.md)0/15，未代填结果。A的规格批准仅为D-166；没有人工接受或新发信决定。
- 真实QQ先明确本故事独立隔离环境、发件/收件地址、用途和预计数量，再等A明确确认；不索取秘密到聊天，不沿用1.8授权。当前发信0，不能用Mock代替实际收信。
- 1.7/2.1继续冻结；尚未引入的登记原归属/终态、日常任免/降级/交接及完整NFR-1/NFR-2按正式故事接续。没有服务器/登记表、角色任免接口、实验候选代码或AutoDL控制。
- 本故事新增0005仅在隔离库执行；个人库未升级。未来个人库维护另按停服、备份、明确目标和授权边界办理，不通过删除库绕过。

当前自检只是开发者同一助手顺序核对。按用户明确停止点，本轮不启动技能默认的三个子agent评审，不冒称独立评审；在review交由新聊天处理。最终文件/状态核对见[final-checks.json](final-checks.json)。
