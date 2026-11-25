---
title: '故事1.9：通过邮箱验证重设密码并使全部旧登录失效'
type: feature
created: '2026-11-24'
status: done
route: dispatch
review_loop_iteration: 0
baseline_commit: 6b94dc1c8b49bc0a25c614372a746819417661df
story_key: 1-9-通过邮箱验证重设密码并使全部旧登录失效
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="实施规格待确认；正式故事及批准来源具有权威">

## Intent

P01进入P03，当前邮箱验证后设置新密码，回P01本人登录；全部旧登录失效。正式AC-1.9-01—13及来源、逐项Given/When/Then验证计划见[实施前核对](../../evidence/acceptance/1.9/preflight.md)。

## Boundaries & Constraints

保持原ID、资格、角色、邮箱及关联。密码沿8—128码点契约，只禁止等于当前密码，不trim、正规化、裁切或强制组合。复用验证码及邮件机制，锁外哈希、锁内复核。

仅隔离库/虚构配置/MockSMTP；沿公共测试隔离。真实QQ另列地址、用途、数量后确认。顺序无子agent，不暂存提交推送；自检后review，人工接受留空。1.7/2.1冻结，未来登记及角色联动待验证。

## I/O & Edge-Case Matrix

| 场景 | 条件 | 结果 |
| --- | --- | --- |
| 验证 | 当前邮箱、合法码 | 消费码/签发grant同事务，沿原截止 |
| 改密 | 合规且异于当前 | 消费grant/改hash/版本递增/废旧能力共同提交 |
| 拒绝 | 相同密码或不合规 | 不消费grant，可在截止前纠正 |
| 旧能力 | 重发/换邮箱/重置 | 用途、账号、目标、代次及版本隔离 |
| 竞争/故障 | 重叠请求/中段异常 | 至多一次成功或完整回滚 |
| 旧页/未知 | 失效/丢响应 | 清内容、按原因提醒；不重放，不假报失败 |

</frozen-after-approval>

## Code Map

- `backend/app/services/{email_verification,registration_inputs,auth}.py`：复用码、密码规则、当前授权及登录竞争复核；`data/database.py`唯一事务边界。
- `backend/app/data/email_change.py`：接续换绑同事务废旧grant；现有0001—0004不改。
- `frontend/src/{api,auth,registration}.js`：复用CSRF、身份代次、密码校验；`scripts/verify_review_runtime.py`复用隔离副本/原API/CLI。

## Tasks & Acceptance

- [x] `backend/migrations/0005_password_reset.sql`：增加一次凭据及约束，验证空库/旧库升级和回滚。
- [x] `backend/app/{api,services,data}/password_reset.py`、`app/__init__.py`：公共发码/验证/改密，复用邮件及事务。
- [x] `backend/app/data/email_change.py`：换绑同步作废旧grant，保持auth_version。
- [x] `frontend/src/password-reset.js`、`views/PasswordResetView.vue`及`router.js`、`views/LoginView.vue`：同页两步、截止/错误/未知反馈和回P01；复核既有旧页清理。
- [x] `backend/tests/test_password_reset*.py`、`frontend/tests/password-reset.test.js`及相关既有测试：覆盖矩阵、并发/回滚和真实撤销/换邮箱联动。
- [x] `scripts/verify_password_reset_runtime.py`、`verify_password_reset_edge.mjs`、`password_reset_manual.py`、`capture_password_reset_delivery.py`：两模式Edge、独立会话、重启、人工入口及完整差异/指纹。
- [x] `evidence/{acceptance,reviews}/1.9/`、README及跟踪：逐AC证据、失败/重测、每批最多三项指南和新聊天评审请求。

Given正式前置与虚构对照，When执行13项AC，Then逐项核对响应、落库及页面；真实邮件未授权/未执行保持待验证，不计完整NFR通过。

## Implementation Notes

2026-11-24：A明确回复“1. **同意规格，继续实施**”。磁盘规格与preflight摘要一致，批准后转ready-for-dev并进入in-progress；冻结块原字节内容保持。顺序自行实施，用户要求覆盖技能的子agent、暂存和自动评审/done步骤；本决定不是人工验收或真实邮件授权。

## Design Notes

一次grant通过challenge/flow关联复核用途、账号、目标、代次和原版本；新增invalidated_at落实重发及换邮箱同事务作废。一次内存提示使成功/结果不明确实能进入P01，不隐式注销另一账号会话。

## Spec Change Log

## Review Triage Log

- 2026-11-25T18:17:41+08:00 原评审独立复验：S19-R1-001已关闭，待修改产品问题0项。本轮前端202项、构建、未修改的原反例、两模式扩展及原找回两模式/重启回归通过；后端未变未重跑，首轮464归属保持。首轮需修改及open/失败原件不改，最新关闭见[evidence/reviews/1.9/round-02/report.md](../../evidence/reviews/1.9/round-02/report.md)。review/in-review、真实QQ待验证、人工0/15/接受空、50点及1.7/2.1冻结保持。

- S19-R1-001：原新聊天首轮P2/medium/patch，AC-01/12公共P03受旧Cookie重复提醒中断。已按原契约修复当前浏览器清理并开发复测，原findings保持open，等待原评审独立复验；报告及完整差异见[fix-001](../../evidence/reviews/1.9/fix-001/report.md)。

## Verification

`uv run --frozen python -m pytest -v -s`；`npm.cmd --prefix frontend test`；`npm.cmd --prefix frontend run build`。运行脚本完成后验证两模式Edge及适用回归。测试、独立评审、本人检查和接受分别记录。


2026-11-25T00:01:12.583135+08:00 开发自检交付：最终464后端/196前端、构建、runtime-01两模式实际Edge及同库重启、原审核/换邮箱/context/IDNA和新人工副本smoke通过。首次全量459通过/4项旧迁移基线断言失配，修正/针对复测/最终复测原件保留；完整逐AC与范围见evidence/acceptance/1.9/report.md。按用户停止点进入review/in-review，不运行子agent评审，不标done；真实QQ待安排/发信0，A检查0/15/接受空，累计已接受50点及冻结1.7/2.1保持。


2026-11-25T00:54:50.453777+08:00 接续用户转交的首轮需修改反馈，在本故事既有授权内修复S19-R1-001：仅前端auth.js新增确认重置提醒时的既有logout清理/结果核对及busy保护，新增六项反例修前196通过/6失败、修后202通过/构建，原评审反例、两模式扩展步骤切回/同账号真实60秒后再找回、最终顺序原找回/context/换邮箱与新人工副本smoke通过。首次扩展工具等待错误、文档补丁拒绝及两脚本约1.18秒重叠/后续顺序重跑均保留。后端源码不变，464未重跑；原首轮报告/74份材料不改，不自行关闭001。review/in-review、A检查0/15/接受空、真实QQ待验证/发信0、50点及1.7/2.1冻结保持；不新增人工决定、子agent或Git写入。入口evidence/reviews/1.9/fix-001/recheck-request.md。


2026-11-25T18:25:11.368647+08:00 A转交round-02独立复验通过/001关闭并明确开始逐批本人检查（D-167），当前待修改产品问题0。机器核对28份已评审源码/13保护文件、修后虚构副本02的代码/构建/初始业务及本次smoke通过；03目录留本次记录。第一批M-01—M-03待A实际反馈，人工0/15/接受空、review/50点、真实邮件0及冻结1.7/2.1保持；最终汇总后等待明确接受，不因独立评审或机器检查标done。


2026-11-25T18:35:45.460017+08:00 本人第一批M-01—M-03获A“全都符合”反馈，记录3/15，未扩展到后续项。隔离库只读复核原ID2版本/资格保持、一次错误落库及grant未消费；M-04—M-06继续待本人反馈。接受空、review/50点、真实邮件0及冻结1.7/2.1保持。


2026-11-25T18:43:49.296144+08:00 本人第二批M-04—M-06获A“都符合预期”，累计6/15；只读虚构库原ID2登录版本2/grant已消费，乙尚未换绑/撤销/改密，原head/profile/申请保持。M-07—M-09待本人反馈，接受空/review/50点，真实邮件0，不开始其他故事或Git写入。


2026-11-25T18:53:47.252757+08:00 本人第三批M-07—M-09获A“都符合预期”，累计9/15；指定虚构库只读核对乙原ID3/当前新邮箱/版本2，旧邮箱grant未消费且在原截止前作废，新邮箱grant消费，仍revoked/member，head/profile/申请保持。M-10—M-12继续待实际反馈，实际到期未观察不填通过。证据见evidence/acceptance/1.9/manual-session-03/batch-03-feedback.json；接受空、review/in-review、50点、真实邮件0及冻结1.7/2.1保持。


2026-11-25T19:47:43.576372+08:00 第四批M-10—M-12获A概括符合反馈，但本人未记录等待起止，且指定虚构库只读状态仅failed挑战/未验证/未换长邮箱、Mock仍failed，与整批预期存在差异。保留原反馈与核对，不认定产品缺陷；A明确要求重发本批并重做。当前完整通过仍9/15，M-13—M-15不提前。详见evidence/acceptance/1.9/manual-session-03/batch-04-feedback.json及batch-04-retry-01-issued.json；review/接受空/真实邮件0/50点和冻结1.7/2.1保持。


2026-11-25T20:09:24.995075+08:00 M-10—M-12重做获A“全部符合预期”，本人累计12/15；只读虚构库验证unknown消费/长邮箱真实换绑及重新验证、Mock恢复accepted、ID5沿原10分钟截止未改密，前次差异已由新状态解除并保留原件。M-11本人具体观察时间未提供，机器字段与人工反馈分列，不代填时刻或声称到期POST。下一批先仅M-13三步本人故障操作，辅助脚本内存检查不计本人结果；M-14/M-15尚未指导。入口evidence/acceptance/1.9/manual-session-03/batch-04-retry-01-feedback.json及batch-05-issued.json。review/in-review、接受空、真实邮件0/50点和冻结1.7/2.1保持。


2026-11-25T20:20:00.172953+08:00 A明确确认M-13a/b/c已实际完成且提示/计数符合，累计本人13/15；安装粘贴保护/中文引号语法错误、先仅按安装理解及后续实际进度澄清均保留，不冒称助手观测浏览器。只读虚构库ID4原身份/当前长邮箱/none/member保持，仅一次改密版本到2；前grant未消费作废、后grant消费，head/profile/申请保持。最后M-14/M-15待本人反馈，review/接受空/真实邮件0/50点和冻结1.7/2.1保持。入口evidence/acceptance/1.9/manual-session-03/batch-05-feedback.json及batch-06-issued.json。


2026-11-25T20:29:42.065817+08:00 M-14/M-15获A“都符合预期”，Mock本人检查累计15/15；只读隔离库主管原ID1/唯一head保持、版本2及grant已消费，甲active、乙revoked/当前邮箱及原profile/申请保持。浏览器双旧Cookie/双入口和本人同库重启来自A反馈，精确重启时间未提供不补造。真实QQ尚未授权/0封，准备全新隔离库和单封找回计划后另待明确确认；完整最终汇总与接受仍未发生。详见evidence/acceptance/1.9/manual-session-03/batch-06-feedback.json。review/in-review、50点及冻结1.7/2.1保持。


2026-11-25T20:36:52.353658+08:00 本故事真实QQ专用新库与辅助工具准备完毕，A本轮提供一个地址，拟发收同址/单封重设本人密码验证码，尚未取得发送确认。28已评审源码/13保护文件、复制源码与构建一致；准备只用Mock，辅助守卫在检查副库验证无批准拒绝/CSRF/其他用途目标拒绝/单封持久预算/独占预留竞争/Waitress Mock启动通过，正式QQ待验证库仍无找回flow/grant，实际SMTP0。授权码未来仅本人getpass隐藏输入/进程内存。说明evidence/acceptance/1.9/real-mail-session-01/pre-send-plan.md；不生成本故事send-approval，等待实际地址/数据库/用途/数量明确确认。Mock本人15/15，review/in-review、接受空/50点/冻结1.7/2.1保持。


2026-11-25T20:41:11.162009+08:00 A在具体环境/发收地址/用途/数量展示后明确“确认”，D-168授权本故事新隔离库的一次真实QQ找回SMTP尝试；send-approval匹配本轮计划摘要，启动不发信。先指导本人本机隐藏输入授权码/启动8029/准备两份甲旧登录及主管对照，实际邮件0及本人真实结果空；Mock15/15、review/in-review、接受空/50点与冻结1.7/2.1保持。授权码不写文件或证据，不读取个人配置或旧凭据。


2026-11-25T21:04:02.402394+08:00 QQ准备批获A“符合预期”：8029专用服务、两独立甲旧登录及主管/共享有效对照已本人准备；GET/只读新库核对正常，尚无找回flow/grant/预算、SMTP0。依据D-168已有单封授权继续发码/真实收信/用码与改密批，不重复确认；真实结果仍待反馈。见evidence/acceptance/1.9/real-mail-session-01/setup-feedback.json及send-batch-01-issued.json。review/in-review、接受空/50点及冻结1.7/2.1保持。


2026-11-25T21:09:54.247780+08:00 QQ本轮单封实际SMTP1/accepted，A对真实收信/用码/设置新密码明确回P01批反馈“符合预期”；只读原ID2版本2、单代挑战/grant已消费、head/profile/申请不变。收信事实来自本人反馈，原发送时点收件未确认记录保留，不记录秘密或补收件时间。两旧登录/双入口/专用库重启及停服待最后本人批；额度已用不新增发送。review/in-review、接受空/50点与冻结1.7/2.1保持。入口evidence/acceptance/1.9/real-mail-session-01/receipt-and-reset-feedback.json及final-batch-issued.json。


2026-11-25T21:21:43.869742+08:00 QQ最后旧登录/双入口/其他人对照/本人同库重启获A“都符合预期”；初观测仍监听，A澄清尚未最终停止并执行Ctrl+C，后观测8029无监听，停服历史保留。只读原ID2/auth_version2/当前邮箱版本2/active/member，单代挑战/grant消费及flow关闭，原head/profile/申请保持，实际SMTP1/accepted且预算保持。真实QQ完整本人闭环与Mock15/15已齐；进入最终汇总等待明确接受，review/in-review、accepted_at空/50点与冻结1.7/2.1保持，不开始其他故事或Git写入。入口evidence/acceptance/1.9/real-mail-session-01/final-batch-feedback.json。


2026-11-25T21:26:31.156417+08:00 最终汇总准备：Mock15项及真实QQ1次完整本人闭环已齐，001独立关闭，28源码/13保护文件及286份历史评审材料原字节一致。仅逐AC/汇总/指纹，无产品修改或重跑套件；原完整源码补丁与增补辅助代码分别重放，不递归ZIP。汇总生成第一次因f-string物理换行语法错误未执行/未写文件，纠正后完成，机械错误另记，不计产品缺陷。M-11观察时间和停服差异/澄清保持。evidence/acceptance/1.9/final-acceptance-summary.md供A作最后决定，review/in-review/accepted_at空、50点与冻结1.7/2.1保持。


2026-11-25T21:35:02.019292+08:00 A在最终汇总后明确“接受故事1.9”（D-169），首次显式时钟工具观测2026-11-25T21:32:10+08:00，非消息/点击精确时刻。Mock本人15/15和本轮真实QQ1次完整闭环、001原评审独立关闭/0待改齐备，接受前28源码/13保护/620文件/373评审材料指纹一致。仅同步本规格和原生done，本故事8点、累计58点，8done/12backlog、史诗1in-progress，原68/94分配与v1基线保持。原汇总、失败/修复/复验/本人差异与重做/停服澄清原件保持，M-11观察时刻与个人统计缺测不补；不改产品/规则/库，不重跑套件、不新增邮件或Git暂存提交推送，不开始其他故事/实验，1.7/2.1冻结。evidence/acceptance/1.9/acceptance-decision.json及closeout.md为接受收口入口。
