# 跨课题组服务器资源使用登记与协调系统

**A已明确接受T-02，并批准完整规则拟文（D-147）；准备任务验收完成。** T-01及故事1.1—1.3已接受并上传，累计已验收业务故事23点；T-02单列准备任务，不计点。其余17条故事保持backlog，1.7/2.1冻结，不开始1.4或下一任务。接受首次工具观测为2026-11-23T17:56:34.4408937+08:00，不是用户点击/消息发送精确时刻。

本次基线与当前HEAD为 `c448a20bbc70f538f0e40d687d1456eaa6aa5fde`、main；T-02工作区尚未暂存、提交或推送。实现本机首次引导、0004唯一head/保护约束及正常模式检查；复用原账号、注册验证证据、本人申请和profile，一次短事务完成资料/active/admin/approved/head。已有归属拒绝覆盖；没有默认万能账号、网页提权、任命或交接业务。

当前已交付本人注册、登录/退出、身份摘要和本人申请。主管理员身份包含有效成员和管理员能力；**日常审核、成员管理、服务器/登记、任免和交接尚未交付**，建立head不代表这些操作已经可用。

- [T-02最终收口](evidence/acceptance/T-02/closeout.md)、[接受决定](evidence/acceptance/T-02/acceptance-decision.json)、[10项本人记录](evidence/acceptance/T-02/manual-acceptance.md)、[接受前四项条件汇总](evidence/acceptance/T-02/final-acceptance-summary.md)、[逐步操作指南](evidence/acceptance/T-02/operator-guide.md)。
- [首轮独立评审通过](evidence/reviews/T-02/round-01/report.md)、[准确Git提交清单](evidence/acceptance/T-02/commit-paths.txt)、[提交指导](evidence/acceptance/T-02/git-delivery.md)、[完整源码差异](evidence/reviews/T-02/accepted-delivery/source.patch)、[全部修改/新增文件](evidence/reviews/T-02/accepted-delivery/files.txt)及[最终原字节指纹](evidence/reviews/T-02/accepted-delivery/manifest.json)。原开发delivery-01/02和新评审请求保留原字节。
- [隔离演示结果](evidence/acceptance/T-02/runtime-03/results.json)：原API注册/登录/本人申请→真实本机交互命令→停止bootstrap→demo/重启/development→原密码/原ID/Edge角色与退出。没有审批fixture冒充成功引导，真实发信0，个人库未使用。
- [历史接受1.1](evidence/acceptance/1.1/closeout.md)、[1.2](evidence/acceptance/1.2/closeout.md)、[1.3](evidence/acceptance/1.3/closeout.md)及[T-01](evidence/acceptance/T-01/closeout.md)保持原记录，不改写首轮评审/失败历史。

当前后端266项、前端70项及构建通过；原注册、登录、申请Edge回归通过。首轮T-02工具文字断言/连接清理失败保留，修正后runtime-02/03通过；首轮独立评审通过/0待修改，A实际Edge158.0.4370.33正式64位，M-01—M-10已确认符合并在最终汇总后明确接受；原反馈与首次无head差异核对、随后实际引导证据均保留。数据库约束、短事务锁内重验、启动/正常受保护请求检查共同防护head，不仅靠slot主键。

个人数据库仍未升级或首次初始化；真实候选和现实核对未指定。已有QQ配置保留，不读取/输出授权码，不为本任务真实发信。需要操作个人库时，先确认具体数据库、迁移/备份、指定原账号、申请及核对依据，并等待A明确确认；不要把下方运维命令当作已经执行。规则主文已按A批准的[完整拟文](_bmad-output/implementation-artifacts/project-context-t02-acceptance-refresh-proposal.md)原字节保存；根AGENTS与PC-01—PC-16正文保持。审批前主文及旧开发提案保留，批准原话/摘要见接受决定。

## T-02隔离自动演示

从项目根执行（已有锁定依赖时）：

```powershell
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_bootstrap_runtime.py --output .analysis/t02-new-check
```

输出目录须为新目录。工具把当期源码和构建复制到.analysis下临时目录，仅该目录配置/数据库参与演示；MockSMTP准备虚构账号，停止bootstrap后运行真实CLI及正常模式。随机工具密码只在临时私有文件/子进程内存，输出不含密码；结束清理临时应用目录。它是开发自动验证，不等于A人工验收，也不用于个人库。

## 不使用个人数据的1.3人工前置

从项目根依次执行：

```powershell
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_membership_runtime.py --worker --port 8013
```

打开 [隔离登录页](http://127.0.0.1:8013/login)。工具经真实注册API创建虚构账号，强制临时库/MockSMTP/CSRF，另用明确标注的合法fixture准备未通过/通过/撤销状态；无网页自批准，不发真实邮件、不碰个人库。随机工具口令只存被忽略的 `.analysis/membership-test-login.json`，用本机编辑器查看，勿贴到聊天、证据或Git。先用`Apply_新`检查首次申请；其余账号与每批最多三项预期见[指南](evidence/acceptance/1.3/manual-check-guide.md)。Ctrl+C停止，重启重置前置。A本次11项本人检查及明确接受已记录，重启工具仅供以后隔离复现，不新增人工结果。

## 不使用个人数据的1.2人工检查

已有依赖时，从项目根执行：

```powershell
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_auth_runtime.py --worker --port 8012
```

打开[隔离登录页](http://127.0.0.1:8012/login)。工具强制临时库/MockSMTP/CSRF，经真实注册API创建`Login_甲`和`Login_乙`两个虚构none/member账号；仅工具测试密码为`FictionalAuth_甲`。不是生产默认账号，无成员或管理权，不发真实邮件、不触碰个人库；Ctrl+C停止，重启重新准备。邮箱、独立窗口、逐步预期及未执行人工记录见[指南](evidence/acceptance/1.2/manual-check-guide.md)。

## 第一次启动（Windows PowerShell）

先安装本机工具种子：Python 3.14.5、uv 0.13.9、Node 24.16.0（npm 11.13.0）。不需要安装BMAD才能运行应用。以下所有命令从项目根执行：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
uv sync --frozen --group dev
npm.cmd --prefix frontend ci
uv run python backend/manage.py configure-local
uv run python backend/manage.py init-db
npm.cmd --prefix frontend run build
uv run python backend/manage.py serve --mode bootstrap
```

打开 **http://127.0.0.1:8000/register**：先填写系统登录名、本人可收信邮箱和密码，再在同页填写验证码。注册成功自动回到 **/login**，明确提示邮箱已验证、须由本人登录且尚无成员资格。现在可用邮箱或系统登录名与同一当前密码登录，进入 **/account**“我的账号”摘要，再进入 **/membership**“成员资格”办理本人申请/查看结果；“退出登录”回登录页。已有注册账号可直接打开 **http://127.0.0.1:8000/login**，不必再次真实注册。登录、读取和退出不发邮件。未配置邮件时给出“邮件依赖未配置”，不会创建正式账号或假发码。

首页和`/setup`仍是运行准备，注册/登录/我的账号/成员资格入口均可深链接刷新；未知API/静态资源保持JSON404。终端按Ctrl+C停止。

`configure-local`仅首次使用，在已忽略的`instance/config.toml`生成两个独立随机秘密，不输出秘密、不覆盖旧文件；已有配置时跳过。`init-db`应用0001元数据、0002账号/注册、0003当前申请/最小已核对资料和0004唯一head/保护约束，只升级结构，不创建账号或head。0003/0004仅在隔离库验证升级，本轮未改个人库。本机原0001库已通过自动backup后升级，证据见[local-upgrade.json](evidence/acceptance/1.1/local-upgrade.json)。请先停止已有旧服务再串行运行迁移。构建产物`frontend/dist`被忽略，UI改后重新构建。

## 开发两终端

终端一从项目根执行：

```powershell
uv run python backend/manage.py dev --mode bootstrap
```

终端二从项目根执行：

```powershell
npm.cmd --prefix frontend run dev
```

只打开 **http://127.0.0.1:5173/**。Vite将相对`/api`代理到本机5000端口，Flask调试器关闭，所有进程只监听127.0.0.1。不要把Vite启动当成Waitress演示。若5000占用，终端一加`--port 5001`，终端二先设置`$env:BACKEND_PORT='5001'`；Vite默认5173严格占用检查，亦可`run dev -- --port 5174`，浏览器使用实际端口。演示可用`serve --mode bootstrap --port 8001`改端口。

## 配置与正常模式边界

后端先读固定的`instance/config.toml`，再读同名进程环境变量，代码内测试覆盖仅用于测试。`.env.example`是脱敏键名示例，**应用不自动读取.env**；TOML示例见[config.example.toml](config.example.toml)。`DATABASE_PATH`相对项目根解析，默认`instance/app.sqlite3`，不放前端目录或网络共享盘。必需秘密缺失、过短、相同或仍是占位符会拒绝。两个秘密需长期保留；改动会分别影响会话/未完成验证流程。

本轮起QQ SMTP适配已实现，配置仍只在本机`instance/config.toml`填写。QQ网页版先到设置中的账号/账号与安全，启用IMAP/SMTP或POP3/SMTP服务，按QQ当前身份核验流程生成授权码。只在本机保存，不发到聊天、截图、日志或Git。

确认QQ账号设置支持后，在本机配置末尾填写（同名键只能出现一次）：

```toml
SMTP_HOST = "smtp.qq.com"
SMTP_PORT = 465
SMTP_TLS_MODE = "ssl"
SMTP_USERNAME = "在本机填发件QQ邮箱"
SMTP_FROM = "在本机填相同发件QQ邮箱"
SMTP_APP_PASSWORD = "只在本机填QQ邮箱授权码"
SMTP_TIMEOUT_SECONDS = 15
```

465/SSL使用证书验证；也支持账号实际允许的STARTTLS配置，不使用明文SMTP。不要把QQ登录密码当授权码。配置后重启bootstrap服务；只显示配置是否齐备，未发送前不能声称真实可用。自动测试强制MockSMTP，不会使用此配置。

**真实发信另需确认收件地址和“故事1.1注册验证”用途后才进行。** 配置完成不等于授权助手发信；页面“获取注册验证码”和“重新获取验证码”都会发起真实SMTP。六十秒前服务器拒绝不发新码；合法生成新码即废旧，发送失败也不恢复。接受仅说明邮件服务接受，真正收信和用码完成另留证。

重发时需再次填写注册密码用于本次资料；直接输入已收验证码完成无需再填密码。返回修改资料/刷新会丢失页面流程能力，重新办理仍受同邮箱60秒限制。最终提交结果不明时先点“核对注册结果”，不自动重复注册。

`test`必须显式设置，工厂先分配临时文件库和模拟SMTP，忽略传入的真实数据库目标/发送通道且强制CSRF启用。`bootstrap`提供运行准备、CSRF、故事1.1注册、1.2登录/本人摘要/退出及1.3本人申请/结果/补正/重申；共享/管理能力在bootstrap保持关闭。T-02本机命令为`uv run --frozen python backend/manage.py bootstrap-head --mode bootstrap --login 指定系统登录名`，显示实际目标并交互核对版本/平台账号/课题组/脱敏来源，默认不确认。已有head拒绝覆盖。完成后停止bootstrap，用`serve --mode demo`正常启动并以原密码登录。无效/缺失head时development/demo退出1；demo还必须存在前端构建。个人库执行前须按T-02指南单独确认。

## 迁移和故障处理

停掉所有应用进程后，**单个终端串行**执行`uv run python backend/manage.py init-db`。迁移按连续编号校验SHA-256，校验已有脚本与SQLite user_version；后续旧库升级先用SQLite backup写同目录带UTC时刻的`.bak`，整批DDL/版本元数据在显式事务中共同提交或回滚。不要改已应用脚本、手工改版本或删库来“修好启动”。当前迁移链为0001/0002/0003/0004；测试里的0005未来迁移探针只在临时目录，不属于应用迁移。

结构不一致、脚本失败或库损坏时，保存原库/备份和错误，停止正常服务并核对迁移。恢复须在停服后先备份当前状态，将已有备份恢复到另一本机路径，用该路径运行校验并核对当期业务关系后再切换DATABASE_PATH。T-02另验证了隔离账号/申请/profile/head的backup与另路径恢复；个人库及未来登记完整恢复仍待对应范围验收，尚无全业务恢复命令。

编号迁移由根`.gitattributes`的`/backend/migrations/*.sql text eol=lf`固定Git提交规范化与后续检出为LF，覆盖后续同目录SQL，不改全局`core.autocrlf`。迁移仍严格计算原始字节SHA-256，SQL内容、空白或注释被改动也会拒绝。请编辑器保存SQL为UTF-8/LF；属性不会立即改写已存在的CRLF工作区文件，`.gitattributes`必须与源码一起交付。当前0001本来就是LF，现有本机库保存相同摘要，无需改SQL或库。将来如遇已有CRLF工作区，先保存本地改动并核对原始LF文件/库摘要，再重新检出对应的已核验版本；不要直接批量转换历史脚本、运行`git add --renormalize .`或改库摘要掩盖异常。仅凭本属性不能保证兼容历史上用CRLF摘要初始化的数据库；本次未发现该类库，也未自动转换任何库。

真实Git隔离仓库回归入口：`uv run --frozen python -m pytest backend/tests/test_git_checkout.py backend/tests/test_migrations.py -v -s`。它实际执行Git入库过滤和`checkout-index`，验证旧库跨检出、后续CRLF迁移转LF、原始摘要不变及真实修改拒绝；不对主项目暂存或提交。首轮“需修改”、[fix-001修复](evidence/reviews/T-01/fix-001/report.md)、[第二轮复审通过](evidence/reviews/T-01/round-02/report.md)及[A人工接受](evidence/acceptance/T-01/manual-acceptance.md)分别保留，不将后续通过倒改为首轮通过。

## 实际验证与人工验收

```powershell
uv run --frozen python -m pytest -v -s
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
# 每次指定新的输出目录，失败证据不覆盖
uv run --frozen python scripts/verify_membership_runtime.py --output .analysis/membership-new-check
uv run --frozen python scripts/verify_auth_runtime.py --output .analysis/auth-new-check
uv run --frozen python scripts/verify_registration_runtime.py --output .analysis/registration-new-check
uv run --frozen python scripts/verify_runtime.py --clean --output .analysis/clean-new-check
```

注册验证脚本仅在隔离进程中强制MockSMTP、固定虚构码和临时数据，不连接真实SMTP；正式应用没有测试收件API或固定验证码。使用已安装稳定Edge的独立无界面配置，验证页面和键盘，并实际丢弃最终响应再核对已保存结果。该自检不能代替A亲自操作或真实QQ收信。

最新结果、失败与重测入口为[1.1最终收口](evidence/acceptance/1.1/closeout.md)及[第二轮复验](evidence/reviews/1.1/round-02/report.md)，[原开发报告](evidence/acceptance/1.1/report.md)保留原时点结果。原T-01的38项后端/4项前端、两轮评审、人工接受均保留在[原收口](evidence/acceptance/T-01/closeout.md)，不重写历史。Windows若阻止`pytest.exe`，用相同锁定pytest的`python -m pytest`入口，不更改系统策略。

真实QQ收信并用码完成记录见[真实邮件结果](evidence/acceptance/1.1/real-mail-summary.md)。A的[逐批人工记录](evidence/acceptance/1.1/manual-acceptance.md)包括精确1280×720/100%、1440px参考及640窄窗、两步键盘、长地址、到期/五错、刷新/重发/旧新码、失败/未知及结果不明后核对；已按实际反馈验收并明确接受。异常检查使用[独立test/MockSMTP验收工具](evidence/acceptance/1.1/manual-tools/README.md)，其模拟收件箱不会向真实邮箱投递，不属于正式产品页面。原不完整尝试和补验分别留证，无需无理由重复真实收信或已通过项目。完整NFR-1、E1-R1—R4及1.8/1.9各自真实邮件按后续故事接续；NFR-2不适用1.1。T-02已按本轮范围接受；课程CONCERNS、实验门禁及外部价值验证继续保留。

## 原规划阶段资料（历史背景）

本仓库用于 BMAD 课程作业。题目为“跨课题组服务器资源使用登记与协调系统”。产品简报与PRD均已由本人批准，UX及架构文档已定稿；业务实现和验收留待后续阶段。

## 规划阶段进度记录

- Git、Node.js、npm、Python 和 uv 已验证可用。
- BMad Core 和 BMad Method 均已安装，版本固定为 **6.12.1**。
- 已集成 Codex，安装了 29 个技能。
- BMAD 的聊天语言和文档语言均为中文。
- 本地 Git 仓库已初始化，主分支为 `main`。
- 当前采用逐步确认的操作方式，不启动并行子 agent。
- 产品简报已于 2026-11-20 由本人最终确认，状态为 `approved`。
- PRD已于2026-11-21由本人最终批准，状态为 `final`；收口规则已纳入，已顺序核对输入及检查文稿，没有独立或并行评审。
- UX两份主文已于2026-11-21整理为`final`，包含12种页面、权限与异常、共用组件，以及本人选定的深蓝/蓝紫配色和左侧文字导航；按D-066补充两页静态参考并顺序完成完整性、权限异常及视觉检查。UX中确认的两项业务补充已按D-045、D-052回写PRD。文档定稿和检查不代表已做用户测试或业务验收。
- 已辨认三个业务方向、十二类候选完整目标，正式史诗和故事尚未拆分，课程数量未记为最终达标；他人使用价值、管理员参与及持续更新意愿仍未验证。
- 架构采用Vue3、Flask分层单体、sqlite3/SQLite、签名Cookie加当前权限核验、本机统一提供及QQ SMTP。七条实质ADR、数据/接口/测试/运行契约已形成；按D-080授权补齐验证码重发失败规则并同步PRD/UX，D-082为用户密码实质修改，工时最新按D-086三周多且不确定记录。全部顺序执行，无独立或并行评审。

环境历史记录见 [evidence/environment.txt](evidence/environment.txt)，本轮版本观察在架构目录。PRD及架构的应用验证条件是计划，不是通过结果；尚未实现业务代码或开展应用验收。架构阶段只在临时数据库核对SQLite机制，未替代NFR；历史环境与当前PATH可能不同。

## 架构设计

| 材料 | 路径 |
| --- | --- |
| 架构交付入口 | [架构README](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/README.md) |
| 主文与七条ADR | [ARCHITECTURE-SPINE.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md) |
| 数据、权限、事务、邮件和接口 | [technical-contract.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md) |
| 测试与两项NFR | [verification-plan.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md) |
| 后续本地启动合同 | [local-runbook.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/local-runbook.md) |
| 顺序检查报告 | [validation-report.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/validation-report.md) |

## UX与静态参考

| 材料 | 路径 |
| --- | --- |
| UX交付与检查入口 | [UX README](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/README.md) |
| 统一视觉规则 | [DESIGN.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md) |
| 页面、流程、权限与状态 | [EXPERIENCE.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md) |
| 选定服务器详情静态参考 | [server-detail.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/server-detail.html) |
| 确认与降级提醒静态参考 | [dialog-states.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/dialog-states.html) |
| 管理主页面静态参考 | [management-home.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/management-home.html) |
| 成员资格页静态参考 | [membership.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/membership.html) |
| 三项顺序检查报告 | [validation-report.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/validation-report.md) |

静态参考数据为虚构，用户选图、文稿或渲染检查不等于原型操作、用户测试或功能验收。真实参与、邮件、工时及技术细化等事项见EXPERIENCE末节。

## PRD与过程材料

| 材料 | 路径 |
| --- | --- |
| 已批准的PRD | [prd.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md) |
| 选项影响、证据及十二目标承载分析 | [addendum.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/addendum.md) |
| 逐轮过程记录 | [.memlog.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/.memlog.md) |
| 记忆审计及四份输入核对入口 | [memlog-audit.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/memlog-audit.md) |
| 七维质量检查 | [review-rubric.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/review-rubric.md) |
| 顺序结构与文字检查 | [editorial-review.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/editorial-review.md) |

## 产品简报与过程材料

| 材料 | 路径 |
| --- | --- |
| 已确认产品简报 | [brief.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/brief.md) |
| 事实细节、范围比较与课程评估 | [addendum.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/addendum.md) |
| 逐轮事实、假设与决定 | [.memlog.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/.memlog.md) |
| 人工判断与关键取舍 | [decision-log.md](decision-log.md) |
| 顺序文档检查与记录审计 | [editorial-review.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/editorial-review.md) |

## 目录说明

| 路径 | 用途 |
| --- | --- |
| `_bmad/` | BMAD 安装文件、配置、脚本和工作流目录 |
| `.agents/skills/` | Codex 使用的 BMAD 技能入口 |
| `_bmad-output/` | 产品简报及后续 BMAD 产物的输出目录 |
| `evidence/` | 实际环境检查和后续验证证据 |
| `BMAD作业_单人逐步操作手册.md` | 本地提供的课程操作指南，不代表其中的任务已完成 |

## 复现 BMAD 开发环境

1. 准备 Git、Node.js（包含 npm/npx）、Python 和 uv，已验证版本见环境记录。
2. 在项目根目录运行指定版本的安装命令：

   ```powershell
   npx.cmd bmad-method@6.12.1 install
   ```

3. 核对安装目录；选择官方 BMad Method 模块和 Codex 集成。聊天与文档语言选中文，不安装额外社区模块和旧版兼容技能。
4. 安装完成后，让 Codex 读取 `.agents/skills/bmad-help/SKILL.md`，核对安装记录和实际工作流入口。

`_bmad/config.user.toml` 和 `_bmad/custom/config.user.toml` 属于本机个人配置，已被 Git 忽略。重建环境时应重新填写称呼和语言等个人选项。

教师讲义 `BMAD讲义+作业.pptx` 和临时分析目录 `.analysis/` 仅保留在本机。项目范围确定并完成实现后，再补充应用启动、测试和验收方法。
