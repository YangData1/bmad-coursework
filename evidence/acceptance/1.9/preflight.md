# 故事1.9实施前核对与验证计划

2026-11-24，阶段：规则、真实基线和代码调查完成，执行规格draft，原生故事仍backlog。本文是正式故事的执行映射；不替代批准原文，不表示已实现、已测试或已验收。

## 基线与范围

- 用户提供和Git直接读取的完整HEAD均为`6b94dc1c8b49bc0a25c614372a746819417661df`，分支`main`。开始时工作区和索引均干净。
- 当前冲刺跟踪为1.1—1.6、1.8共7条done，T-01/T-02已接受，不计点；累计业务50点。1.9为8点，尚未接受，不增加累计点数。1.7/2.1保持backlog及实验冻结，不生成候选代码。
- 规则主文中的旧进度快照以其自身“实际状态以当前跟踪和接受证据为准”接续，不改根AGENTS.md或规则主文。epics中的“未开始”也是规划时点，不据此否定前置接受记录。
- 当前只有本故事的核对材料及draft规格变更。没有产品修改、迁移执行、数据库读写、应用发信、业务测试、服务启停或Git暂存/提交/推送。只读核对未读取个人配置、数据库或既有凭据；技能渲染只按安装入口执行一次。

## 权威来源及已读范围

| 来源 | 读取与本故事约束 |
| --- | --- |
| [根入口](../../../AGENTS.md)、[规则主文](../../../_bmad-output/project-context.md) | 两者完整读取；适用PC-01/02/06/08—11/13—16及DOD。维护这两份规则须另外展示完整拟文并获批，本次不修改。 |
| [正式epics](../../../_bmad-output/planning-artifacts/epics.md) | 完整读取故事1.9正式区，13项AC；1.8正式区及1.6找回不恢复资格、未来联动段。历史story-1.9-proposal只作来源定位，不作生效规格。 |
| [PRD](../../../_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md) | FR-13/1/2/3、BR索引及NFR-1原文；[验证码修订M3](../../../_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-verification-resend.md)接续合法新代替旧、失败不恢复。 |
| [架构](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md) | 分层职责、不变量及AD-1—7适用段；既定SQLite、签名Cookie/auth_version、短事务和QQ SMTP路线保持。 |
| [技术契约](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md) | §1—6：reset_grants、输入、当前会话、事务、验证码三用途及反馈；首次输出省略的对象表随后单独补读。 |
| [验证方案](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md)、[运行合同](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/local-runbook.md) | 测试隔离、真实独立连接、第三连接核对、故障/SMTP/Edge证据及编号迁移维护边界；实际命令另核README和源码。 |
| [DESIGN](../../../_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md)、[EXPERIENCE](../../../_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md) | 正式tokens、P01/P03、F2、共用状态、旧页/弹窗/键盘/窗口；长输出省略的交互段随后定向补读。 |
| [决定记录](../../../decision-log.md) | D-082/083/098原文确认密码、六位码及正式故事；相关早期决定通过现行原始契约接续，不重新选择。D-165及1.8接受收口核对当前50点。 |
| [1.8规格](../../../_bmad-output/implementation-artifacts/spec-1-8-email-change.md)、[收口](../1.8/closeout.md)、[1.6收口](../1.6/closeout.md) | 延续Code Map、任务、实现记录及真实接受；补齐1.8明确留给1.9的旧grant失效、1.6留给1.9的找回不恢复资格。旧报告/失败/接受记录不复制、不改写。 |
| [公共测试隔离](../../../backend/tests/conftest.py)、[隔离修复复验](../../reviews/1.8/round-02/report.md) | 当前conftest在收集期清环境、替换配置根、阻断个人文件/库/真实SMTP和网络。新测试直接沿普通入口，不另加会误读个人配置的正常模式工厂。 |

史诗1缓存头部及mtime核对有效，没有更新于缓存的规划文件；已读缓存，并依用户要求直接核对原始契约。最新同史诗done规格为1.8，其Code Map、任务、实施记录、Spec Change Log和Verification已读取。来源及保护文件原字节指纹另见[preflight.json](preflight.json)。

## 正式验收标准的逐项执行映射

下面保留Given/When/Then结构，原文完整细节仍以epics的AC-1.9-01—13为准。所有“验证”均为待执行计划，当前结果为空。

| 正式AC | Given / When | Then及计划证据 |
| --- | --- | --- |
| 01 当前邮箱及公共本人流程 | Given none/active/revoked及待审/未通过原账号；When匿名从P01进入P03，以当前邮箱申请找回。 | Then只定位该稳定账号，向当前地址发本用途码，不要求旧密码或active；无效/未知/旧邮箱不能重置原账号，错误无他人资料。请求测试覆盖规范化及前序换绑后的旧址边界，Edge覆盖入口。 |
| 02 码、时间、重发与次数 | Given当前reset_password流程；When六位前导零、非法格式、600秒前/边界、前五次错误、旧代/已用码、60秒前/边界及跨会话并发发码。 | Then只接受当前正确未失效码，第五错落库；过早不旋转/泄露token，合法重发废码和旧未完成grant，新数值异于上一代，失败不恢复。注入时钟和真实文件库核对；重发/验证、第五错/正确码各测可控次序。 |
| 03 邮件结果与锁外发送 | Given准备事务已提交；When接受、明确拒绝、提交未知、接受后回写失败、QUIT错误或旧代晚回调。 | Thenprepared/accepted/unknown当前正确码可验证，failed拒绝，unknown文字准确、不自动重发；晚回调仅改自身发送字段。SMTP等待时另一合法写事务可完成，原密码/版本/资格保持。复用MockSMTP及协议测试，不把accepted算实际收信。 |
| 04 一次重置能力 | Given当前正确码与邮箱/登录版本；When验证或丢失验证响应后再次提交原码。 | Then挑战立即消费且仅签发一次grant；摘要落库、绑定账号/用途/目标/代次/版本，截止不晚于挑战。过期/已用码不再发能力；刷新及响应丢失须重新办理。验证/签发中段故障共同回滚，Edge记录剩余时间和失去能力后的反馈。 |
| 05 密码策略 | Given未消费且未到期grant；When相同、7/8/128/129码点、纯Nd含全角、全空白、中文/emoji/空格/符号及大小写候选。 | Then后端和前端按码点及批准规则处理，原始值不trim/正规化/裁切；只禁止等于当前密码，不消费无效/相同请求的grant。执行两次重置证明历史密码只要异于当前即可再用，不建历史库。 |
| 06 原子改密与回滚 | Given有效grant及合规不同密码；When完成或在消费、hash/版本写入、废旧能力后提交前分别注入异常。 | Then消费grant、改密码、auth_version+1及废旧同用途能力共同成功或完整回滚。比较/生成scrypt在锁外，取锁后重验hash/版本/grant/截止。第三连接核对各表和其他账号不变，失败后原合法流程仍可继续；补锁等待到期503与连接释放。 |
| 07 旧密码/全部旧登录 | Given同账号至少两个独立登录会话、另一个账号会话；When成功重置，再以邮箱/登录名测新旧密码，使用所有旧Cookie请求已交付本人/共享/管理接口。 | Then旧密码均拒绝、新密码同原ID，全部旧会话401 SESSION_RESET，其他账号保持。Edge独立配置验证旧页清内容、回P01重置提醒、关闭不回旧页、晚响应不回填，不能显示免输密码继续或误报撤销。 |
| 08 换邮箱与旧grant | Given旧邮箱A的待验证flow或已签发grant、真实1.8换到B；When使用旧能力、从B找回；另测重置先完成再提交旧换邮箱能力。 | ThenA能力不能改原账号，B才是当前找回地址；换绑同事务作废旧grant且auth_version不因换绑递增，重置先完成则旧会话换绑被拒。独立连接控制两种次序、第三连接核对；换绑作废grant失败也回滚地址/消费/版本。 |
| 09 并发与登录竞争 | Given独立请求/连接；When同一码双验证、同grant不同密码双提交、旧密码锁外验证后重置、验证后新重发/再重置。 | Then同码只签发一个grant，同grant只一方改密且不覆盖胜者；旧版本能力失效。Barrier/Event记录真实重叠及两种可控先后，登录必须经真实接口。重置先提交时挂起登录拒绝；登录先完成的旧Cookie在随后重置后也拒绝。 |
| 10 绑定、CSRF与秘密 | Given注册/换邮箱/他人/其他目标或代次证明，伪造/到期/已用grant、account_id/role及缺失/错误CSRF；When请求三类找回写接口。 | Then严格白名单、绑定和CSRF拒绝，不修改账号，不返回hash/他人资料。库仅摘要；Cookie/URL/浏览器持久存储/日志不存密码/码/grant/SMTP授权信息；必要的明文能力仅通过对应成功响应交给当前页内存。检查no-store及晚响应处理。 |
| 11 身份、资格与归属 | Given未申请/pending/rejected/active、经1.6真实撤销及重申未获批账号、T-02合法head；When各自合法找回并登录。 | ThenID/登录名/当前邮箱/profile/申请/资格/管理角色/head保持，revoked或重申未获批无共享权。P08以确实存在数据及active正向对照逐项核对零泄露；不用直接改库假造正常撤销/审核闭环，不预建登记。 |
| 12 页面、错误和不明结果 | GivenP03同页验证/新密码、长邮箱、稳定Edge；When键盘办理、输入错误、发送未知、验证或最终响应丢失及旧页核实失败。 | Then标签/焦点/Tab/44px控件/对比/目标/剩余有效时间正确；1280×720/100%、1440px及窄窗真实操作。加载防重复，明确成功回P01不自动登录，不增确认弹窗。验证丢响应不能重签grant，最终未知可去现有登录核对可用凭据，不重放秘密或假报失败；核实失败只重试。 |
| 13 邮件、两模式及持久化 | Given前序依赖、两份旧登录和有效共享对照；When自动/并发/回滚测试、demo及development实际Edge、重启；真实QQ另待授权执行。 | Then新密码、版本、能力状态持久化，两模式找回闭环及1.6/1.8联动可复现。记录实际锁/运行/Edge版本、响应/落库、各轮失败和重测。真实收信/用码/双入口和旧Cookie闭环未完成时明确待验证，不能由Mock、截图或文档替代。 |

## 顺序实施与复用边界

1. 新增`0005_password_reset.sql`，不修改0001—0004。reset_grants保存唯一token摘要、稳定account_id、原email_version/auth_version、唯一challenge_id、expires_at、consumed_at及作废时刻；外键和基本约束兜底。原用途/目标/代次通过关联的challenge/flow核对。只在隔离库验证空库初始化、0004升级备份、重复升级及失败回滚，不升级个人库。
2. 新增`api/services/data/password_reset.py`，统一使用`/api/auth/password-reset/{start,verify,complete}`。公共发码按规范化邮箱查当前原账号，锁内重读；用途scope、challenge和邮件复用`email_verification.py`。正确码消费及grant签发同事务；重发废旧同用途能力。错误计数先提交再返回。输入白名单不接受指定他人account_id或角色。
3. 最终改密锁外校验/比较/生成哈希，锁内复核grant、关联flow/challenge、邮箱/登录版本、原hash及当前时刻；最外层服务独占提交/回滚。成功更新hash和auth_version，消费当前grant并作废该账号旧reset能力。登录已有hash/auth_version锁后复核保持，并以真实重置竞争验证，不另引入会话表/JWT。
4. 扩展`data/email_change.py:close_old_capabilities`，将旧email_version的未完成grant作废纳入既有换绑事务；保持换邮箱不递增auth_version。两种先后和中段失败同时回归1.8。
5. 新增`password-reset.js`及`PasswordResetView.vue`，连接P01找回入口、Vue路由和Flask页面白名单。同P03内完成邮箱验证及设置新密码，复用`FormField`、`StatusNotice`、现有tokens、api/身份代次。复核已有SESSION_RESET小窗口及生命周期；必须明确“密码已重置，请用新密码登录”。成功回P01需核对现有登录页自动跳转规则，保持其他账号会话边界。
6. 按上表新增后端/前端测试、隔离runtime/Edge及人工工具。原API注册/申请/审核→T-02真实CLI建立head，1.6真实撤销、1.8真实换绑均走现有业务路径。当前一般admin的合法隔离角色前置仅用于权限反例，不开发或冒称真实任免/交接。
7. 适用自动测试、构建及两模式Edge通过后，顺序自检并停review；输出逐AC证据、未验证清单、每批最多三项人工指南和新聊天独立评审请求。独立评审、本人操作及接受字段不代填；不自动运行技能的并行评审、暂存或done步骤。

## 测试与证据执行边界

- 普通后端入口：`uv run --frozen python -m pytest -v -s`。公共conftest的收集期/逐用例防护保持；检查最终TEST_ISOLATION输出。新增正常模式测试也只能使用空临时配置根和虚构数据。不得隐式读当前根instance/config.toml、个人库或真实网络。
- 前端：`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`。新runtime脚本完成后才标其可执行；随后在新输出目录运行demo/development两模式及重启，适用回归包含1.1注册/IDNA、1.2登录及context切回、1.3/1.4申请审核、1.5共享查询、1.6撤销、1.8换邮箱。具体运行项按实际改动和失败决定，不机械反复重跑。
- 所有浏览器配置、隔离数据库、临时配置、新生成测试口令与Mock收件箱只在被忽略的`.analysis`/临时目录。证据不收录明文密码/码/能力/授权码/完整秘密请求，不复制个人配置或既有验收库。使用源码副本时仅复制应用、迁移和必要前端构建，不复制旧故事证据。
- 真实QQ目前未指定本故事环境/发件/收件地址，也未授权。1.8的地址选择和一封邮件授权仅属于1.8，不能沿用作1.9发信许可。后续先展示独立环境、明确地址、找回用途及预计数量，等A明确确认；秘密只在本机填写，不进聊天、Git或证据。
- 当前尚无测试结果。此前误猜迁移名`0002_accounts_and_registration.sql`导致一次只读路径不存在；随后`rg --files backend/migrations`确认实际为`0002_registration.sql`并读到。未执行错误迁移命令、未产生业务失败；后续失败/修复/重测追加记录，不把工具查找错误冒充产品缺陷。
- 交付以真实基线生成完整源码补丁，明确包含新增文件；独立临时目录重放并核对内容，附清单、原字节SHA-256及保护文件摘要。排除manifest自身、个人数据、依赖/构建/缓存，避免递归ZIP或重复大封存。仅只读Git。

## 保留事项及当前停止点

真实QQ收信及用码闭环、A本人检查和最终接受均未发生。1.7、服务器登记各终态、日常任免/降级/交接及完整NFR-1/NFR-2继续按正式故事接续；本故事不提前开发或计通过。个人工时/等待/消息数等缺测不补造，decision-log只追加实际决定。

已安装[bmad-build入口](../../../.agents/skills/bmad-build/SKILL.md)成功渲染的step-02在CHECKPOINT 1要求：规格无未决问题时展示文件，并“HALT and give the user a choice”，包括“Approve and continue”“Approve and stop”“Review spec”。因此本次完成可审阅的draft和逐AC计划后等待此检查点决定；这不是业务验收或真实发信授权。用户要求的顺序、无子agent、不暂存提交推送、review停止边界优先于技能后续的默认自动动作。
