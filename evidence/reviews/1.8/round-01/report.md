# 故事1.8首轮独立代码评审

本轮未发现故事1.8新增的产品缺陷；记录 **1项P2既有测试隔离问题，未修复、defer**。因此不出具“全部验证无保留通过”的结论。该问题与本轮评审执行事件见下文，不能被387项通过或后续安全重跑覆盖。

本轮是新评审聊天中的独立、顺序审查，使用已安装的 `bmad-code-review`。没有启动子agent，没有修复产品代码或代填人工验收。故事保持原生review／规格in-review，累计已验收42点，本故事8点未计入；1.7/2.1继续冻结。

## 基线、范围与方法

- 实际HEAD／真实基线均为 `823de9ab3ca313d9bbb418d137f168154676326a`，main，未提交工作区，项目索引无暂存。
- 首先完整读取根AGENTS.md、项目规则主文及new-review-request.md，再读取正式故事1.8全文／12项AC、实施规格、PRD相关FR/BR/NFR、M3、架构、technical-contract、verification-plan、DESIGN/EXPERIENCE及相关运行契约；核对D-125批准顺序、D-159前序接受、D-160实施授权、当前冲刺和E1-R1—R4。
- [初始范围核验](scope-check.json)：233个交付文件、12个保护文件、2个派生文件，大小及SHA-256全部匹配；清单与真实工作区差异一致，没有漏审untracked源码。manifest自身按原方案不自哈希。
- `source.patch`共1816行／111909字节，21个源码文件，1553行新增、59行删除；SHA-256为 `b80d8d24dfd93d64b958e8224c4a2ece384103d84a851c71299209b448a9b479`。在系统临时目录从真实基线再次重放，21个文件按Git规范LF内容全部匹配。
- 按完整差异先审已跟踪改动，再审全部新增源码：应用装配／身份白名单／注册提取／输入、本人API／数据／服务／共用验证码、后端测试、P05组件／状态模块／CSS及前端测试、五份交付／运行／人工工具。完整文件清单保存在scope-check.json，另核对README及跟踪、决定、度量的实际差异。
- 沿被调用代码检查现有auth、CSRF、事务、QQ适配器、P08当前读源、前端auth/api/router及测试前置；核对注册旧行为是否被删除或改变。完成边界、验证缺口、AC四类顺序审查，没有按数量凑缺陷。
- 用户和项目规则覆盖技能默认的并行子agent、最低问题数、自动修复、自动done及下一故事步骤。技能解析和配置加载成功，on_complete为空。发现项及延期说明集中保存在本评审目录，送审规格、原证据和跟踪文件均保持原字节。

## S18-REVIEW-001：P2／medium，既有全量测试会隐式读取个人配置

**性质与处置：** verification-gap／既有隔离缺口，defer，open。不是故事1.8新增产品缺陷；相关测试与配置加载器在真实基线中已存在，未被本故事改动。建议维护公共测试隔离前置，使所有正常模式工厂调用都使用空的临时配置根，并屏蔽继承的SMTP设置。本轮仅记录，没有修改产品或既有测试。

**位置：** `backend/tests/test_registration.py:291`、`backend/tests/test_migrations.py:82`；实际读取发生于 `backend/app/config.py:35`、`:38`，覆盖参数在`:49`才合并。

**触发与后果：** `test_restart_preserves_identity_and_consumption`和`test_startup_refuses_bad_hash`从test临时库转入bootstrap工厂，只覆盖数据库和应用密钥，未把config.PROJECT_ROOT切到临时目录。只要根instance/config.toml存在，load_config就会先读取整个配置文件，未覆盖的邮件字段可进入新应用配置。test工厂自身的强隔离不能覆盖这两个正常模式调用。

**证据与复现：** 初次全量日志[backend-all-01.log](backend-all-01.log)包含上述两项真实执行；随后仅以Test-Path确认项目instance/config.toml存在，未再查看文件内容。[config_read_probe.py](config_read_probe.py)在全新临时目录写入明确虚构的邮件字段后执行相同配置加载路径，[结果](config-read-probe.json)确认fake_config_was_read及fake_mail_secret_retained_in_config均为true，数据库覆盖仍生效。复现命令：`uv run --frozen python evidence/reviews/1.8/round-01/config_read_probe.py`，无需使用个人配置、数据库或真实SMTP。

**本轮实际事件：** 评审执行前漏查了上述调用路径，初次全量复验经过个人配置读取路径；按发生隐式读取记录。这违反本次“不读取个人配置／凭据”的执行边界，不能因测试通过而抹去。配置内容未在工具输出中展示；未为确认其中是否有凭据而检查内容，因此不能声称首轮未读取凭据。两个调用的DATABASE_PATH均显式指向临时测试库，未操作个人数据库；其请求未进入真实发码，真实发信0。

**安全重跑：** 新增的[评审专用wrapper](isolated_pytest.py)只属于证据工具：每项测试使用空临时配置根，清理应用／SMTP环境配置，审计钩子拒绝打开真实项目instance目录及个人.env，禁用真实SMTP构造器。重新全量执行387项通过，[隔离结果](isolation-02.json)中个人文件访问尝试和真实SMTP构造尝试均为空。该重跑只证明本轮受保护执行成功，不代表既有测试已永久修复，也不撤销首轮事件。

## 本轮实际执行

| 执行 | 实际结果与边界 | 证据 |
| --- | --- | --- |
| 初次后端全量 `uv run --frozen python -m pytest -v -s` | 387通过，89.80秒；存在上述隐式配置读取，不作为无保留隔离证据 | [原日志](backend-all-01.log) |
| 受保护后端全量 `uv run --frozen python evidence/reviews/1.8/round-01/isolated_pytest.py` | 387通过，90.81秒；无skip；空临时配置根、真实个人文件及SMTP保护 | [安全重跑](backend-all-02-isolated.log)、[隔离结果](isolation-02.json) |
| `npm.cmd --prefix frontend test` | 180通过，0失败／skip | [前端日志](frontend-all-01.log) |
| `npm.cmd --prefix frontend run build` | 成功，47模块；JS index-aI3R7oca.js、CSS index-D592tjJQ.css | [构建日志](build-01.log) |
| `uv run --frozen python scripts/verify_email_change_runtime.py --output evidence/reviews/1.8/round-01/runtime-01` | demo、development两模式实际稳定Edge和同库重启均通过；新虚构副本、原API注册/登录/申请→T-02 CLI→正式审核/撤销/换绑，MockSMTP | [运行结果](runtime-01/results.json)、[demo Edge](runtime-01/demo/edge/results.json)、[development Edge](runtime-01/development/edge/results.json) |
| 个人配置边界的虚构复现 | 确认既有正常模式加载会保留未覆盖的虚构邮件字段；无个人文件或邮件操作 | [复现结果](config-read-probe.json) |
| 源码／交付核验与空白检查 | 原送审文件指纹未漂移；git diff --check成功，Git只有既有LF/CRLF提示 | [最终核验](final-checks.json) |

Python3.14.5／SQLite3.50.4；实际Edge为Edg/158.0.4370.33，headless原生CDP自动操作。1280×720／100%、1440×900及640×720均无整页水平溢出，测得相关控件46px。已目视核对本轮demo的1280截图及development的640截图，长地址换行完整、标签和焦点可见。这些不是A亲手验收。

运行脚本JSON的 `independent_review:false` 是复用脚本的固定字段，未改写原始输出；它不判定调用者所在聊天。本报告和review-session.json单独说明本轮独立评审执行来源，human_acceptance始终为空。

首轮PowerShell原生输出部分中文转码异常，原日志保留；用例ID、状态码、计数、连接ID及时间证据可读。安全重跑显式使用UTF-8，相关中文及JSON可读，runtime的原生UTF-8 JSON也可读。只读检索曾引用三个不存在的测试文件，已用rg --files定位并补读实际文件；一次在重跑尚未完成时查询结果文件，返回缺文件，完成后另读成功。均非产品测试失败。

## 逐AC独立核对

以下为本轮执行与源码审查结论，不复制开发报告的“通过”。后端以安全重跑日志为准；所有邮件成功分支均为模拟。

| AC | 结论与实际依据 |
| --- | --- |
| 01 验证前旧址 | 发码、错误、发送失败／未知不更新accounts；后端正常／无效输入用例及两模式P05、另一有效成员P08旧值对照通过。 |
| 02 同一身份及原子替换 | finish取锁后检查本人及版本；replace_email、consume、close_old_capabilities同事务。正常用例比较除email/key/version外全部账号字段；原会话及另会话仍是原ID；profile/head另核对保持。 |
| 03 格式／占用 | 同一email_address入口保留本地部分、规范域键；开始和完成均查占用，accounts唯一约束兜底。IDNA占用反例、注册↔换绑两种受控次序及第三连接检查通过；冲突不消费／不覆盖他人。 |
| 04 本人／用途绑定 | ID来自会话；锁后重验。none／active／正式revoked本人可办；匿名、CSRF、伪造字段、其他账号、注册用途、目标、代次、token及旧登录版本拒绝；等待期间版本变化拒绝且不写入。 |
| 05 时限／五错／消费 | 六位ASCII／001234、599999ms成功／600000ms失效、每次错误落库及第五错失效、消费后拒绝用例通过。HMAC含flow、purpose、subject、目标键、代次，常量时间比较；码不进业务库或响应。 |
| 06 重发 | 59999ms不变原流程，60000ms新代废旧且相邻码不同；失败不恢复。跨会话同scope竞争只能一代成功，重发／验证两序通过；刷新及取消只在内存清理，目标scope冷却测试通过。 |
| 07 邮件异常 | deliver在准备事务外执行且检查db.in_transaction；仅一次调用。failed拒验，prepared／unknown可验；未配置不建flow，回写异常为unknown；SMTP等待中其他独立连接写入及新代消费成功，晚回调仅改本代发送字段。共用QQ适配器接受后QUIT失败等模拟测试随全量回归通过；真实QQ未执行。 |
| 08 并发 | 同码／同账号两目标／两账号同目标均为独立线程、请求及连接，屏障重叠；结果200/409，第三连接只有一次版本改变和一次消费。另核对注册↔换绑唯一性竞争，不把受控两序或按钮禁用当全部并发证据。 |
| 09 回滚／旧能力 | 换址后、消费后、关闭旧能力后三处故障全部回滚accounts/flows/challenges；解除故障后同流程成功。已有旧邮箱版本flow关闭并拒绝，reset_grants尚未引入不计通过。 |
| 10 登录／联系／撤销 | 新邮箱和原登录名配原密码进入同一ID，旧邮箱拒绝；P08直接JOIN当前accounts邮箱。正式P10撤销→原会话换邮箱仍revoked→本人共享403／其他有效成员查新址及停用提示，两模式通过；head换址仍原ID与唯一归属。 |
| 11 P05／旧页／未知 | 同页当前与目标分区、键盘Tab／错误焦点／长地址／三窗口通过。最终响应丢失只POST一次后GET核对；发送未知单独反馈。真实auth状态测试、两模式退出后晚发码／晚完成、身份核实失败、刷新／后退无旧内容；敏感响应no-store，storage=0、URL无能力。 |
| 12 实收／持久化／证据 | Mock闭环、当前P08正向数据与pending/revoked的403零共享、两模式重启保持通过；**真实QQ收信及用真实码完成未执行，整项未完成**。测试隔离另保留001及首轮事件，不称所有验证无保留通过。 |

关键源码：`backend/app/services/email_change.py:28/59`、`backend/app/data/email_change.py:13/30/35/39`、`backend/app/services/email_verification.py:30/35/47/64/71`、`frontend/src/email-change.js:23/48/78/98/129/142`及`frontend/src/views/AccountView.vue:38`。测试的完整用例ID、并发连接／时刻／响应及第三连接结果均在安全后端日志；前端日志对应23项换邮箱用例。

## 原始失败历史及未执行事项

- 原开发S18-DEV-001两轮173通过／3失败及修后176通过，S18-DEV-002的176通过／3失败及修后179／最终180通过，runtime-01工具定位失败及runtime-02—04重测全部保留，见原[failure-history.json](../../../acceptance/1.8/failure-history.json)。这些不计本轮新发现的未关闭产品问题；本轮首轮隔离事件另记001，未用安全重跑覆盖。
- 本轮没有重新运行开发的完整审核Edge、精确context专项运行、IDNA专项浏览器工具或人工副本smoke。其原始证据已核对送审指纹；相应后端／前端自动回归随本轮全量执行。不把“核对原证据”写成本轮专项重跑。
- 真实QQ发信／实际收信／真实码换绑：本轮0次，继续待验证。以后须另明确隔离库绝对路径、收件地址、用途和数量并获A确认；本轮不索取秘密。
- A本人检查仍0/12，最终接受与accepted_at仍空；未开始人工验收，不标done、不计本故事8点，不结束冲刺。
- 1.7实际关联修正、1.9旧邮箱reset_grant／找回、史诗2真实登记归属与self/server_disabled终态及当前联系方式、史诗3真实任免／交接继续由对应故事接续。P06/P07、全系统NFR-1和登记三类30轮NFR-2未在本轮执行；现有profile／head保持及验证码竞争不能替代它们。
- 本轮只新增round-01评审材料及被忽略的构建／隔离临时产物，未改产品源码、原故事／状态／接受记录或受保护规则。项目Git索引／HEAD未变，无提交／推送。既有checkout回归在独立临时测试仓库使用git add／checkout-index构造LF夹具，不触碰项目索引，不产生commit。

最终问题列表见[findings.json](findings.json)：0项当前故事产品patch、0项决策问题、1项P2既有验证defer（未修复）；没有编造拒绝项或额外缺陷。后续交接应同时阅读本报告的隔离事件和未执行事项，不能仅引用测试数字。
