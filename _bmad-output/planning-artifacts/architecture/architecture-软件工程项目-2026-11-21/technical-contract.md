# 数据、权限与状态技术契约

本文件是[架构主文](ARCHITECTURE-SPINE.md)的实现契约，承接AD-1—AD-7。表名、内部字段、HTTP错误和版本表示由执行者细化，用户已选的业务/技术方向不再重选。它用于后续故事保持一致，不是已创建的业务库或已实现接口。

## 1. 数据对象与关键约束

时刻统一为UTC毫秒整数；接口转换为带`Z`的ISO8601。ID为数据库生成的正整数，名称/邮箱不能用作外键。所有数据库连接启用`PRAGMA foreign_keys=ON`；已建立的账号、服务器及登记不通过级联删除清掉。

| 表 | 最小关键字段 | 约束及归属 |
| --- | --- | --- |
| accounts | id、login_name、login_key、email、email_key、email_version、password_hash、auth_version、membership_status、management_role、revocation_seq、demotion_seq、created_at | login_key和email_key分别非空唯一；membership为none/active/revoked；management为member/admin，admin必须active。accounts模块写密码/邮箱，membership写资格，administration写管理身份，均经完整业务操作 |
| membership_applications | account_id、proposed_platform_account、proposed_research_group、status、reason、version、reviewer_id、submitted_at、reviewed_at | account_id唯一且外键；status为pending/approved/rejected；未申请表示无行。拒绝理由必填；版本防管理员旧申请批准覆盖新内容。仅本人和有职责管理员读取，不直接从申请状态判成员权限 |
| verified_profiles | account_id、platform_account、platform_key、research_group、version、verified_by、verified_at | account_id主键外键，platform_key独立唯一；只有人工核对后写入。资格撤销保留该关联；重新申请草稿不覆盖已核对资料，获批或管理员核对变更才替换 |
| servers | id、full_name、name_key、description、enabled、version、updated_at | 完整名必填、name_key唯一，enabled为布尔；修正/停用/启用保持id，不保存实时GPU占用、SSH配置或自动控制信息 |
| registrations | id、account_id、server_id、estimate_kind、expected_end_at、change_note、version、created_at、updated_at、ended_at、end_kind、end_reason、ended_by | 两个外键；kind为at/unknown，at有预计、unknown为空。未结束要求ended_at/end_kind为空；结束方式self/server_disabled。部分唯一见下文；ended_by保留本人/管理员操作者 |
| administration_head | slot、account_id、version | slot主键且CHECK slot=1，account_id非空唯一外键；指向active/admin。角色统一从此推导，账号不另存head标记 |
| email_flows | id、purpose、subject_key、account_id、target_email、target_email_key、current_generation、resend_at、email_version、auth_version、created_at | purpose为register/change_email/reset_password；唯一scope为purpose+subject_key+目标邮箱键。注册subject由目标邮箱键确定，正式账号可空；找回/换邮箱subject为账号ID，并绑定相关版本。另有随机flow_token摘要限定本浏览器流程能力 |
| email_challenges | id、flow_id、generation、code_mac、created_at、expires_at、failed_attempts、consumed_at、invalidated_at、send_state、send_finished_at | flow+generation唯一，失败数0—5，send_state为prepared/accepted/failed/unknown；只校验当前generation。码明文不落库，状态与验证是否成功分开 |
| reset_grants | id、token_hash、account_id、email_version、auth_version、challenge_id、expires_at、consumed_at | token_hash唯一，绑定已成功消费的挑战；只能重置该账号，不提供普通登录/成员能力。到期不晚于原挑战到期 |
| schema_migrations | version、script_hash、applied_at | version主键；编号SQL按顺序且只执行一次，已有脚本校验值变化拒绝正常启动，不在运行请求中自动升级 |

上表不承诺独立历史查询、课题组管理或账号删除功能。课题组是已核对文本字段；保留已结束登记用于归属和状态正确性，前端不新增历史页面。事件计数只用于本人权限变化提醒，不是监控服务。

只约束未结束登记的核心数据库规则：

```sql
CREATE UNIQUE INDEX uq_registration_open_account_server
ON registrations(account_id, server_id)
WHERE ended_at IS NULL;
```

这不是只在服务器上建唯一索引，也不是`account_id,server_id,ended_at`普通唯一来代替部分约束；SQLite的NULL比较不能误用。业务服务仍要检查当前资格、服务器启用及给出已有登记反馈，不能只向用户暴露SQL错误。

主管理员至少一名由初始化+启动检查+正常操作防护保证，数据库增加以下兜底：阻止删除head行、阻止其指向无效管理员、阻止将当前head账号降级/撤销/删除。普通管理身份更新还受admin必须active约束。迁移维护只能停服执行，不能开放任意SQL管理接口。

## 2. 输入、键与时刻

| 输入 | 统一处理 |
| --- | --- |
| 登录名 | D-081：去首尾空白后2—32 Unicode码点，仅U+4E00—U+9FFF汉字、ASCII字母数字、下划线和短横线。显示原输入，login_key将ASCII英文字母小写；不含@/内部空格，不增加昵称字段 |
| 密码 | D-082：8—128 Unicode码点，大小写敏感，不自动trim/正规化/裁切，不得全为空白或全部为Unicode十进制数字（Nd，含全角数字）。允许中文/空格/符号，不强制类别组合。前后端长度用码点数，不能分别按字节或UTF-16单元计数 |
| 邮箱 | 使用同一后端解析器做格式检查、拒绝换行注入，去首尾空白，域名按IDNA与小写形成键，本地部分保持原样；不按服务商删除点、加号或猜测别名。地址验证发往用户提交的有效地址，换邮箱完成事务再次查键唯一；不限制必须QQ/学校域 |
| 平台账号/服务器完整名 | 去首尾空白、保留内部字符及大小写；平台名按原平台实际标识精确匹配，服务器保留完整名，不拆数字编号。唯一约束与查找使用同一键，未核验前不推断平台的大小写/别名规则 |
| 验证码 | D-083：六位ASCII数字字符串，保留前导零。后端secrets随机生成，HMAC含流程/用途/目标/代次，常量时间比较；不在日志/响应/浏览器持久存储显示真正码 |
| 日期时间 | D-084：输入完整日期和北京时间，前端明确`+08:00`转换成带时区值；后端解析并统一UTC，拒绝无时区或无效时刻。具体预计必须严格晚于事务内当前时刻，等于也拒绝 |
| 长文本 | 账号、服务器名和邮箱保持完整可查看；延期/审核原因非空白检查在后端执行。内部请求体上限是配置，不以临时截断正文隐瞒业务数据；需要新的用户字段长度限制时先确认，不擅自加回手机号/导师字段 |

邮箱、平台标识的规范化是执行约定，不宣称现实一个人只能持有一个邮箱。邮箱唯一、登录名唯一、平台关联唯一分别执行；不同邮箱注册仍可能提出相同平台账号，第二关联必须拒绝并引导系统外核对。

预计是否过期是派生值：未结束且kind=at且expected_end_at<=server_now才显示“已过预计时间，待本人更新”；unknown无过期标志。接口附server_now，Vue用单调计时维护当前页面提示，到时不写库、不改变updated_at。切回后重新核实时刻，系统时间异常不包装成真实任务状态。

## 3. 授权与会话

### 3.1 每个请求的检查

1. 验证Flask签名Cookie，解析最小`account_id, auth_version`，不信任请求体的本人ID、角色或资格。
2. 当前数据读取账号、资格、管理身份及head归属；Cookie版本与账号不同则旧登录失效。失效反馈只说明本人原因，不带共享数据。
3. 本人事务只需合法本人登录，成员共享与登记需active；管理动作需当前admin/head，任免与交接需当前head。对象所有权另查，只有本人能更新/结束登记。登录的密码比较在锁外完成后，再读取当前hash/auth_version仍一致才建立会话，不能给重置前已校验、重置后才完成的登录签发新版本凭据。
4. 所有修改类请求验证CSRF，包括公共注册/登录/发码/找回；使用Flask-WTF CSRFProtect统一保护JSON接口，Vue仅在内存保留CSRF token，通过请求头提交。登录建立前清理旧session并重新取得token，缺少/错误token拒绝且无写入。
5. 数据写操作在取得BEGIN IMMEDIATE之后重新读取登录版本及权限/目标状态，不能沿用排队前的快照。共享读在一个只读快照内完成当前资格检查及数据查询；撤销提交后才开始的新请求必须拒绝。Vue使用转义插值显示服务器名、课题组和原因，不对用户文本使用v-html；返回字段使用白名单，不把ORM/数据库整行或password_hash直接序列化。

资格撤销只允许目标当前为普通成员；管理人员离组必须先按FR-14/15处理，不因操作者是head就绕过管理人员边界。管理员自身本人登记同普通成员，不能通过管理角色任意更新他人计划。已撤销资格的目标资料仍可供当前active查看，不将“被查的人不是成员”和“查询者不是成员”混为一谈。

### 3.2 三种变化与页面

| 变化 | 后端状态 | 旧登录的新请求 | Vue反馈 |
| --- | --- | --- | --- |
| 撤销资格 | membership=revoked，revocation_seq递增；profile及登记保留 | 共享/登记拒绝；本人申请/账号事务保留 | 清共享内容，回登录页小窗口；仍有本人登录则可看成员资格，失效先登录原账号 |
| admin降member | management=member，demotion_seq递增；资格与auth_version保留 | 新管理请求拒绝；普通成员操作保留 | 清管理内容，回登录页提醒，按钮可免重输密码继续成员功能 |
| 密码重置 | 更新hash及auth_version，消费重置凭据 | 全部旧登录受保护请求拒绝，旧密码不可登录 | 清受保护内容，回登录页提醒用新密码登录；不恢复资格 |
| head移交后原人变admin | head归属指向目标；原management仍admin | 原人仍有admin/member；无head权 | 更新导航和角色即可，不类推D-056为第四种强制回登录 |

Cookie可携带`seen_revocation_seq,seen_demotion_seq`作为本人提醒的已见快照，不携带共享资料，也不决定权限。`GET /api/auth/context`在本人会话有效时给当前身份和必要提醒；提示确认接口只更新已见计数，不恢复权限。登录时记录当前计数，避免再次登录后反复提示已处理的旧事件。无效签名不返回账号详情，auth_version不匹配可返回明确SESSION_RESET原因。

Vue在应用启动、受保护路由进入、pageshow/切回、操作前核实身份。敏感区域核实期间不先显示旧内容；网络失败显示重试，不伪报资格撤销。共用接口客户端维护本地身份代次，失权后递增，忽略之前发起的共享/管理响应；退出/清理也丢弃旧Promise返回，防止稍后回填。已有共享数据不写localStorage/sessionStorage、URL、日志或service worker；共享和本人敏感响应`Cache-Control: no-store`。浏览器已有合法保存或截图不能追回，按NFR原边界说明，不声称绝对清除先前认知。

Cookie设HttpOnly、SameSite=Lax、Path=/；本机HTTP的Secure=false，只绑定127.0.0.1且不开跨域。未来HTTPS须Secure=true并重访来源配置。非permanent会话、不提供记住我；签名最大时效采用Flask默认31天作为内部种子，不保证关闭浏览器就一定清掉恢复会话。若要新增强制短时退出或锁账号，先确认用户影响。

## 4. 写入、版本和管理状态

写连接显式`autocommit=True`（Python3.14），用SQL开启/提交/回滚事务；不能在该模式下误以为`connection.commit()`一定结束显式SQL事务。连接timeout种子5秒，每请求独立连接，finally中rollback未结束事务并close。Python连接上下文不自动close，这已由本轮机制检查发现并核对。

| 操作 | 事务内顺序与结果 |
| --- | --- |
| 创建登记 | 查当前active、服务器enabled、同人同台未结束记录；已有返回REGISTRATION_EXISTS且不覆盖；否则核对预计未来/unknown并插入。部分唯一兜底，不能INSERT OR REPLACE |
| 更新计划 | 查本人及当前未结束/服务器enabled；先比expected_version，再按最新原预计决定延期说明是否必填；成功version+1、updated_at=now。冲突返回409，不刷新当前记录时间 |
| 本人结束 | 按请求中的登记ID查本人和资格；已结束返回ALREADY_ENDED且不改时间/原因；未结束设self结束及操作者。无旧版本强制条件，更新先完成也能随后结束；不按“此服务器当前记录”盲目结束新登记 |
| 停用服务器 | 查当前管理权及目标版本；enabled设false，同时关闭该台所有未结束记录、标server_disabled/原因/操作者并版本递增。已本人结束保持原因，资格已撤销者遗留记录也纳入本台关闭 |
| 重复停用/启用 | 若当前状态已是目标状态，只返回现状，不重复修改记录、原因、数量或更新时间；版本冲突只对实际变更核验。启用不改任何登记，不创建替代对象 |
| 改服务器资料 | 修改原ID，检查另一项完整名称重复；同项保留原名不误报。version预条件防止旧管理页覆盖后来修正/状态 |
| 审核申请 | 检查当前管理权、申请version及pending状态；平台关联唯一重验；通过共同写profile、active/member及申请approved，拒绝保存本人原因。旧申请不可审批，不能因重申自动恢复admin |
| 撤销资格 | 检查目标当前为member且非head；active→revoked，提醒序号递增，不结束登记、不删profile；重复撤销仅现状。成员未收尾不阻止撤销 |
| 核对关联变更 | 只管理者在现实核对后修改原profile及version，平台账号唯一；保留登记account_id。待核对前旧profile继续展示，无站内变更工单 |
| 任命/降级 | 当前head操作，目标资格active、角色预条件仍匹配。降级其他admin到member，保护head目标、递增demotion_seq；无资格目标不能任命。保留资格、资料和登记 |
| 主管理员交接 | 同事务查当前head/account版本、目标active/admin及head version；替换指向和version。第二个旧请求重验当前操作者不再head而拒绝；中途异常完整回滚 |

更新与结束同时到达：写事务取得次序决定先后，终态已结束。停用与登记同时到达：登记先提交则随后被停用关闭，停用先提交则登记拒绝；已停用后不得漏留可更新计划。读查询不持写事务、不因仅查看刷新时间。

资格/角色与写入竞争同理：某写操作在撤销提交前已取得事务，可按当时合法权限完成；撤销先提交或操作等待中已失权，后取得事务必须拒绝。定义以提交和事务顺序为准，不虚称能撤回此前合法完成的操作。

申请创建/补正仅当前未获有效资格且状态允许时执行；pending申请先查看，rejected或撤销后可按原流程重提，active成员不能通过自行重新提交把其管理员身份改成member。profile里被另一账号占用的平台键在提交/审批均拒绝，提示联系管理员但不返回占用者共享邮箱或申请细节。

锁等待到时的BUSY须回滚再返回503 DATABASE_BUSY；已确定未提交可以说明未保存。无权先返回401/403，不把唯一冲突作为泄露对象内容的渠道；409页面版本冲突和DATABASE_BUSY分开。网络中断无法确认提交时，前端先重新查保存结果，不自动重放动作。

## 5. 验证码及邮件生命周期

### 5.1 流程与重发

注册在正式账号存在前创建临时flow，已注册邮箱明确提示已注册并引导登录/找回。注册flow的邮件重发限制以目标邮箱+用途为范围，同一目标从不同浏览器发起也不能绕过60秒；flow_token为随机且仅对应本流程的能力，不是普通登录凭据。找回绑定实际账号及当前邮箱版本/登录版本，换邮箱绑定当前本人账号、原邮箱版本及目标邮箱。各用途互不通用。

合法开始/重发取得scope当前行并产生新的随机流程能力，前端只在当前页面内存保存；过早请求不能替换flow_token、计数或代次，也不得把既有token泄露给另一浏览器。刷新失去流程能力时可按原60秒规则重新获取，不凭邮箱地址直接读取现有码。新码随机生成时检查不同于紧邻旧代的数值（可用候选值对旧MAC上下文验证后重抽），避免新旧六位字符串偶然相同造成替代语义混淆；旧代token/代次始终拒绝。

合法发码短事务：核对scope、当前身份/条件和resend_at，生成六位码，current_generation+1，作废该flow旧挑战/未完成的同用途旧凭据，保存code_mac、now+10分钟和now+60秒，send_state=prepared，再提交。过早、格式无效或无权请求不替代原码，不生成新代次。

事务外用一次SMTP调用、总调用配置超时种子15秒（连接及IO各使用有界超时，不承诺严格墙钟15秒），不得自动重试可能已提交的邮件。QQ服务地址/TLS/端口与实际账号设置实施前核对；SSL上下文校验证书。邮件只包含本次验证码及用途/时限，不发送密码或他人共享资料。

之后短事务仅条件更新“本次flow+generation”发送状态；旧回调不能修改新代次或恢复旧码：

| SMTP结果 | 存储与反馈 |
| --- | --- |
| 明确接受 | accepted；提示已提交发送/请查收，不能提示邮箱已验证或保证投递 |
| 明确拒绝、认证错误、发送前连接确定失败 | failed并使本挑战无效；旧码不恢复，提示失败及原规则下重新获取 |
| 提交阶段断线/超时、进程中断后无法确认 | unknown；保留当前挑战时限和代次，提示发送结果未确认，可查收；不能假报发送失败或自动重发 |
| SMTP已接受但状态写入失败 | 返回/展示结果未确认；prepared视为可能已发送，不能据缺accepted拒绝真实收到的当前正确码，也不能顺延到期 |

SMTP已收到最终接受回复后，即使QUIT/连接清理失败也保留accepted，不把已接受再判为failed；只有能确认尚未接受的失败才作废本挑战。无最终回复的提交阶段失败记unknown。发送状态回写只能改变本挑战发送字段，不能覆盖已消费/已作废状态。

验证允许当前prepared/accepted/unknown挑战在未到期、未作废、未消费且错误次数不足5时提交；收信取得正确码才是证明。failed不能验证。并发验证时在短事务读当前代次，一次成功消费；失败数递增并提交，再返回错误，不能通过抛异常将计数一起回滚。第五次错误立即invalidated，之后即使输入正确也不接受。到10分钟边界已失效，不能因网络或浏览器倒计时慢而延期。

### 5.2 三用途完成点

| 用途 | 原子完成点 |
| --- | --- |
| 注册 | 最终正确验证时重查登录名/email键唯一、提交资料版本；创建正式账号（none/member）、消费挑战和关闭flow同事务。密码只暂存哈希，成功后回登录，不自动登录或授予资格。失败不创建第二账号 |
| 换邮箱 | 当前本人会话与email_version仍有效、目标键未被他人占用；更新当前邮箱及email_version、消费挑战、作废该账号旧邮箱相关未完成flow/grant同事务。原地址在该提交前始终生效，账号ID/auth_version/资格/角色/登记不变 |
| 找回密码 | 先正确验证并立即消费挑战，签发随机reset_grant，仅绑定该账号/用途/目标/当前email_version和auth_version，到期不晚于原挑战；后续设置新密码校验策略及不同于当前hash。消费grant、替换hash、auth_version+1及作废旧同用途凭据同事务；原密码相同拒绝不改密码，grant仍受原时限 |

若在验证码即将到期时完成找回第一步，下一步可能需要重新获取；页面按剩余有效时间如实提示，不偷偷新加延长窗口。验证码10分钟是校验有效期；一次重置能力沿用其截止作为内部约定。注册/换邮箱若唯一性已被竞争占用，不能先消费后留下半次账号变更；提示重复字段并保留原账号状态。密码哈希计算可在锁外完成，锁内再次对当前hash/版本核对，避免重置期间另一次改密覆盖。

reset_grant明文仅在当前页面内存短暂保存，经HTTPS/本机同源请求提交，数据库存摘要，不放URL或持久浏览器存储；页面刷新丢失时重新按原找回步骤获取，不恢复已用码。验证码校验成功响应丢失同样不能重用已消费码，只提示核对/重新办理，不假造第二个已授权grant。

非成员可办理本人找回/重申，取得码或grant都不授予共享访问。脱敏日志不含码、grant、密码、邮箱授权码和完整请求体；本地数据库保留摘要而非明文秘密。临时流程/过期grant可通过手动维护命令清理，不要求后台队列或定时服务；正式账号、已核对资料及登记不能同清。

## 6. 接口边界

以下是接口族及职责种子；具体URL尾部可在实现前一致调整，但身份、版本、错误及返回数据边界不可各故事自行改变。均相对`/api`，GET不改变业务状态，POST/PATCH需CSRF。共享结果不从公开SPA HTML预嵌。

| 接口族 | 功能及权限 |
| --- | --- |
| `/auth/csrf`、`/auth/context`、`/auth/notices/ack` | 建立请求防伪、取得当前本人身份/提示、确认已见提示；context不提供共享成员资料 |
| `/auth/register/*`、`/auth/login`、`/auth/logout` | 同页注册步骤、邮箱或登录名登录、退出；注册完成不自动登录 |
| `/auth/password-reset/*` | 发码、验证、提交一次重置凭据；只允许对应账号，不能用普通前端布尔值表示已验证 |
| `/me/account`、`/me/email-change/*` | 本人资料及换邮箱，任何有效本人登录可达，不要求active |
| `/me/membership-application` | 本人申请/状态/拒绝原因/补正及撤销后重申；不能在读取或提交时恢复资格 |
| `/servers`、`/servers/:id`、`/platform-accounts/lookup` | active读取清单/计划、已核对关联；查询无对应用真实空结果，不泄露他人申请草稿 |
| `/servers/:id/registrations`、`/registrations/:id`、`/registrations/:id/end` | active创建/本人更新/结束，update携带expected_version；end用指定ID不要求旧计划版本 |
| `/management/members/*` | admin/head查申请/成员、审核、核对关联及撤销普通成员资格，保留目标管理身份检查 |
| `/management/servers/*` | admin/head新增修正、停用/启用；状态变更与管理关闭同事务 |
| `/management/administrators/*`、`/management/head/transfer` | 仅head任免及移交；提交当前目标/归属版本，拒绝旧权限和无效目标 |

接口JSON固定含成功/失败标志、稳定code、message、data或field_errors、request_id；错误时不额外塞入未授权对象详情。成功的创建/更新返回已保存值与version，结束返回原对象终态；重复结束/启用返回ALREADY_ENDED/ALREADY_ENABLED，不额外改结果。无对应查找和空清单有明确空结构，失败绝不伪装为空。

401表示未登录/签名或版本失效，403表示当前资格/角色或对象边界不允许，409表示重复唯一/旧版本/目标状态冲突，422表示字段校验，503表示数据库忙或依赖当前不可用；SMTP未知可返回明确MAIL_STATUS_UNKNOWN而不伪报确定失败。前端按code决定D-056提示或字段旁反馈，不能将所有403都解释为撤销本人资格（普通成员直接越权也会403）。

SPA仅对页面路由返回入口，未知`/api/*`返回JSON404，缺静态文件404；不能让404/500或CSRF错误变成200首页。管理/共享错误响应遵守NFR-1，输入日志脱敏，所有真实验收在verification-plan留证。
