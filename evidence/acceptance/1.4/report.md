# 故事1.4开发交付报告

故事1.4已完成开发自检，送review；**新聊天独立评审、A本人检查及最终接受均未执行**，不计8点完成。累计已验收业务故事仍23点。T-01/T-02不计点，1.5及以后未开始，1.7/2.1继续冻结。

## 基线、输入及前置

工作目录为`D:/UserData/Documents/ChatGPT/软件工程项目`，main；调用开始Git工作区干净，HEAD及本地origin/main均为`289a9a443a31e95a308a2eacaad70b3f2e02b939`。没有网络刷新、暂存、提交或推送。本次代码在未提交工作区，不能把该HEAD当作包含1.4实现的提交。完整范围以[送审manifest](../../reviews/1.4/delivery-01/manifest.json)、[源码差异](../../reviews/1.4/delivery-01/source.patch)及[全部文件](../../reviews/1.4/delivery-01/files.txt)核对，包括全部未跟踪新增文件。

技能入口`.agents/skills/bmad-build/SKILL.md`，按要求仅运行一次render_skill，实际加载`_bmad/render/bmad-build/project-ad7df2caedf3/dbd125340f1603a1697d/workflow.md`。顺序读取并执行规划/实现/自检及交接；用户明确要求覆盖默认子agent、重复批准、自动done和提交步骤。没有启动子agent，也没有把本聊天自检写成新聊天独立评审。

已完整读取根AGENTS与项目规则主文，按来源核对epics故事1.4全部11项AC及1.3真实审核接续、最新PRD/重申请及验证码修订、架构/technical-contract/verification-plan/local-runbook、DESIGN/EXPERIENCE、当前冲刺/准备/status、README、T-01/T-02及1.1—1.3收口和实际源码、metrics-protocol。正式规格及规则正文未改。历史规划中的“尚未开始”不代替当前接受记录：T-01、1.1、1.2、1.3、T-02均已明确接受，前置满足。

[preflight.json](preflight.json)为18:16:17 +08:00首次可靠落盘观测，之前读取未计时，非用户工时；当时新规格已建立，所以该JSON里的status含本次规格，不将其冒充最初干净状态。实际聊天ID为`01a207e5-2cca-73b0-9e91-5d0e1678f49d`。

个人库实际只读核对：`instance/app.sqlite3`存在，仅有迁移1、2，尚无head表/主管理员；只读连接前后文件字节一致。本次未升级、引导或修改个人库。当前0003/0004已具备审核全部字段和约束，不需新增迁移；0001—0004原字节/摘要、SQL LF、两锁文件及依赖路线保持。

## 交付行为

管理导航→P09独立选择→P10同页选申请/核对/处理。显示系统账号/稳定ID、已验证邮箱、申请平台账号/课题组、状态/版本、当前资格及当前已核对资料。普通审核页内提交，未通过原因必填；没有额外审批确认、证明上传或账号重输。正式UX列出的撤销、停用、任免等确认动作不在本故事实现。

新增接口族`/api/management/members/applications`，列表/目标GET及`/:account_id/review` POST；服务端在同只读快照授权和查询，在BEGIN IMMEDIATE后重验当前auth_version/active/admin或head、目标pending/版本、普通账号状态及平台键独立唯一。通过三对象同事务：profile核对人/时刻/版本、accounts active/member、申请approved/审核人/时刻/版本。未通过保留none/revoked和原profile，只保存rejected及私有原因。通过不改邮箱、密码、auth_version、head或其他账号；旧请求不能覆盖补正后的新版本。没有网页自批准、默认万能账号或直接SQL演示正常获批。

申请人原会话切回后P04/P05取得实际结果。复用原IDNA、context补核实、身份代次/旧响应丢弃及成员资格旧提示清理。管理内容在核实期间隐藏，失权清理；补齐契约已有的本人身份提醒/CSRF ack，小窗口仅解释当前权限变化，确认不恢复管理权，降级可免密码继续成员功能。未新增任免、撤销或改密业务；这些变化只在隔离异常fixture检查，真实业务留后续。

## 实际验证结果

| 执行 | 实际结果 | 原件 |
| --- | --- | --- |
| 全量后端 | 最终301通过、0失败/跳过；Python3.14.5、SQLite3.50.4，真实迁移/外键/CSRF及独立临时文件库 | [backend-final-03.log](backend-final-03.log) |
| 全量前端 | 最终91通过、0失败/跳过，含真实响应式清空顺序反例、目标切换/旧响应、未知和身份提醒 | [frontend-final-04.log](frontend-final-04.log) |
| Vue构建 | Vite8.3.8成功，锁未变 | [build-final-04.log](build-final-04.log) |
| 当前审核正常模式 | demo构建同源、development/Vite代理各完整执行；稳定Edge158.0.4370.33，4个独立浏览器配置；1280×720/100%、1440×720、640×720 | [runtime-06/results.json](runtime-06/results.json)、[demo浏览器](runtime-06/demo/edge/results.json)、[development浏览器](runtime-06/development/edge/results.json) |
| 真实跨角色链路 | 每模式5个原API注册/登录/申请账号，停止bootstrap后真实本机bootstrap-head CLI；真实通过、拒绝→本人原因→补正v3→旧审409→再次通过v4，第三连接及重启保持 | runtime-06两模式bootstrap-head.log与before/after三对象/head |
| 键盘/异常/旧页 | P09→P10、选目标、Home/ArrowDown选择结果、Tab/Enter提交/字段焦点，长资料完整/无整页横溢、控件≥44px；未知先GET三对象、列表失败非空；提醒焦点循环/继续成员；退出后深链接及history.back | runtime-06两模式edge结果/截图；具体断言见scripts/review-edge-probe.mjs |
| 原注册 | 两步/字段/键盘/未知结果核对、原账号消费关闭及重启/Vite前置检查通过 | [registration-regression-01](registration-regression-01/runtime-results.json) |
| IDNA输入 | 7组合法页面提交并完成注册、4种域分隔符及混合标签；6组明显非法前端拒绝/3组非法标签后端422；第三连接7账号/消费/关闭一致 | [idna-regression-01](idna-regression-01/result.json)，复用历史探针仅更换输出，不算独立评审 |
| 登录切走切回 | Waitress/Vite各5个精确context时序：成功、未知登录、未知退出、新读失败、再次挂起；均不重放POST、无需刷新恢复 | [auth-context-regression-02](auth-context-regression-02/waitress/result.json)及vite/result.json |
| 本人申请 | Waitress完整/开发代理smoke，原申请/状态/补正/撤销fixture/隐私/失败/旧响应等通过 | [membership-regression-01](membership-regression-01/runtime-results.json)；fixture不作本故事正常审核证据 |

新增后端35项相对原266项。三组同步屏障真实双请求/独立连接：同一申请双通过、同一申请通过/拒绝、两申请争同平台；同时检查响应、胜者三对象、败者pending/none及第三连接。真实拒绝后旧审核与本人补正用两个独立请求控制两种先后。锁等待时受控改变角色/资格/auth_version/申请版本/平台占用，后取锁请求正确拒绝。通过在profile/资格/申请三阶段及拒绝结果后注入故障，全部回滚；忙碌503与冲突409区分。这些是技术测试，不冒称A手工故障操作，也不替代NFR-2三十轮登记测试。

## 逐项AC证据

| AC | 开发实际结果与证据 | 仍需人工/后续 |
| --- | --- | --- |
| 01 管理入口/目标 | runtime-06 P09→P10及目标ID/邮箱/当前版本；空列表、读取失败与恢复；无未来可用入口；test_real_approval_rejection_correction_reapproval_original_sessions | A核对页面层级/目标 |
| 02 核对后通过 | 两模式真实UI通过，原会话P04/P05 active/member；DB reviewer/verified_by及同一时刻、账号不变/head不变；后端原字段逐项比较 | 虚构隔离核对不代表现实管理员参与 |
| 03 未通过原因 | 空/Unicode空白422且无写；真实长原因拒绝/本人读取/转义，其他申请人/普通成员403；重申拒绝保留旧profile | A本人读原因与补正 |
| 04 原账号再次获批 | 撤销是明确fixture，之后真实本人重申/审核，通过仅active/member，拒绝仍revoked；自己原平台允许，原profile按分支保留/更新，重获批无旧撤销提示 | 1.6真实撤销；史诗2原登记/唯一性继续待执行，不预建表 |
| 05 平台事务内唯一 | 两pending真实草稿同平台后并发审核最多一份关联；提交后被占用/等待锁后占用拒绝；败者pending/none，原关联不变，无占用者私有资料 | 现实关系仍由人核对 |
| 06 当前授权 | head真实CLI；普通admin合法fixture正向；匿名/none/pending/rejected/active/旧版本/CSRF拒绝无详情无写入；等待期间失权拒绝；runtime-06降级fixture后原Cookie403 | 3.x真实角色变更按E1-R4补验，非本故事已实现任免 |
| 07 旧版本/竞争 | 同申请双审含相反决定、真实拒绝→本人补正与旧审两序；旧版409/已处理当前版409；head历史申请不可重审降角色；第三连接完整核对 | 已有真实1.4替代1.3相应审核fixture义务 |
| 08 原子性 | 三阶段通过/一阶段拒绝故障500后整库快照保持，恢复原操作后成功；邮箱/hash/auth_version/head/其他账号保持 | 无个人库写入 |
| 09 失败/未知 | 错误/CSRF/无权/版本/平台/忙碌分code；runtime-06真实提交后仅向前端丢响应，POST一次，先GET申请/资格/profile；当前结果不推断该超时请求必然成功；失权丢旧响应 | A普通错误/恢复检查 |
| 10 真实联动 | 两模式原API准备→T-02真实交互CLI→两独立申请人原会话真实通过/拒绝/补正/重审；v1/v2旧审不能覆盖v3，最终v4；本人不见他人原因 | 未使用approved/rejected fixture代替正常审核；A实际操作未执行 |
| 11 UX/持久化/证据 | runtime-06真实Edge版本、三种窗口/100%、键盘/焦点/长文本/no-store/无持久浏览器存储、重启DB三对象/head相同；源差异含新增文件/锁及指纹 | A人工、独立评审未执行；截图不能代替其本人操作 |

1.3接续：AC-03/04的真实通过/拒绝/补正、AC-06锁内平台查重、AC-08审核与补正竞争、AC-11两端真实审核已执行；原修复的pending提示清理通过真实审核再验。1.3 AC-05及本条AC-04涉及真实撤销/登记的部分仍待1.6/史诗2。E1-R1—R4按正式故事继续；没有借无共享入口证明完整NFR-1，NFR-2不适用。

## 失败、自检修复与真实性

[failure-history.json](failure-history.json)保留按轮次原件。三项实际开发产品问题：身份核实临时清空误丢目标；提醒路由重复核实使checking不收口；提醒窗口Tab越出窗口。分别修复并重测，第一项有89通过/1失败→修后通过反例，后两项有实际Edge失败截图/日志及runtime-04/06复验。它们不当作新聊天评审结论，也不计done后返工。

工具问题另列：首次后端中文JSON转义断言；运行helper本地process遮蔽Node全局变量；历史登录回归文案断言早于T-02。原失败不删除，修工具不改业务预期。初次技能入口误查到不存在的用户目录后，已按安装目录正确读取；未绕过render_skill或读取不存在工作流。不存在的中间日志读取也未被当作测试结果。

## 交付、未执行及下一环节

[开发自检](../../reviews/1.4/self-check.md)、[新评审完整请求](../../reviews/1.4/new-review-request.md)、[三项一批人工指南](manual-check-guide.md)、[空白人工记录](manual-acceptance.md)。人工前置已实际复制到.analysis独立目录、经原API和真实CLI准备；无网页自批准，口令只在副本私有文件，证据仅保存脱敏前置。

个人库、现实加入/管理员核对、真实SMTP、老师验收、外部价值、新聊天独立评审及A接受未执行。后续1.5/1.6/1.7/2.1/角色业务未实现，冻结保持。不修改批准规则，规格in-review/原生review；不自动暂存提交推送。

证据采用当前源码差异/文档差异/CSV差异、必要日志/截图、逐文件大小和SHA-256，无新ZIP/全源码快照/历史递归包。最终实际总大小及补丁重放结果见delivery摘要与manifest；manifest自身不自散列，files.txt包含所有派生文件。会话1个，消息数/个人有效分钟/等待/准确聊天起止缺测留空。
