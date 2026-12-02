# 故事2.3开发自检报告：送review，待独立评审与人工验收

日期：2026-12-02，北京时间。本故事已完成当前适用范围的开发自检，原生停在review、实施规格in-review；本聊天未执行独立评审，A本人检查与明确接受均为空，累计接受仍11条81点。本故事5点尚未加入已接受点数。没有开始2.4。

## 结果与真实范围

P07本人区之后新增各成员未结束计划表，另一有效成员无需先登记即可查看。服务器、本人条目、共享计划及当前已核对联系资料在同一只读快照中授权并读取；联系信息按稳定账号ID连接当前账号邮箱和verified_profiles，不读取申请草稿，不因被查者资格撤销隐藏遗留。响应显式白名单，缺资料报503而不是静默漏行。

具体预计、无法预计、到时提示和最后更新时间沿正式契约；页面到时和GET均不改登记。本人按account_id标“我”，其他行只读；真实空表只表达“暂无未结束登记”。创建保存后重新GET取得完整共享快照；身份核实/切目标清共享内容，旧响应不能回填，读取失败有重试。

没有新增业务表、迁移、依赖、公共接口或未来写操作；0001—0008、规则、锁及Git债务模块原字节保持。P06/P08、账号/资料/资格业务均沿已交付路径，无第二套共享登记或通讯录。既有说明、终态和普通admin仅作明确合法的隔离测试前置，不冒充未来更新/结束/停用/任命已交付。

## 基线、批准与材料

- 完整真实HEAD/基线：`dbc6d5b4e0498a600113b1c04c5bdac232155707`，main，标题`feat: create and verify own server usage registrations`。初始工作区干净；本地origin/main同HEAD，未做远端操作。
- [开工基线](preflight-baseline.json)保存索引及14项保护指纹；196项2.2已接受源码逐字节一致。HEAD不是本故事未提交工作区的指纹。
- A真实回复“批准并继续”；[批准记录](spec-approval.json)保存首次记录工具观测`2026-12-02T12:00:33.359359+08:00`，不是消息准确时刻或个人工时。磁盘规格无外部改动，批准冻结块未改。
- [实施规格](../../../_bmad-output/implementation-artifacts/spec-2-3-shared-server-plans.md)、[开工/13项AC验证计划及R1—R3](start-and-plan.md)；正式故事/PRD/技术/UX契约保持原件。
- [完整交付指纹](delivery/manifest.json)、[完整源码差异（含新增全文）](delivery/source.patch)、[文档差异](delivery/documents.patch)、[本故事证据指纹](delivery/evidence-manifest.json)。仅生成本故事材料，不复制旧故事证据、没有ZIP或递归大封存。可读差异统一LF，清单按磁盘原字节SHA-256；索引保持开工值。

## 实际命令与结果

全部从项目根执行。命令输出的墙钟耗时仅为工具运行信息，不用于推算个人工时。

| 命令/入口 | 实际结果及证据 |
| --- | --- |
| `uv run --frozen python -m pytest backend/tests/test_shared_server_plans.py backend/tests/test_shared_server_plans_continuity.py backend/tests/test_shared_server_plans_snapshots.py -v -s` | 初次23 passed；[focused-01](backend-focused-01.log)。后来新增1项既有说明/读取故障恢复，在完整回归中执行，共本故事24项。 |
| `uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s` | exit0，623 passed；[完整回归](backend-regression-01.log)。含24项当前故事、真实前序联动、原创建三类30轮；公共TEST_ISOLATION阻断尝试列表为空。Git原六项未执行，见下节，不用“全量全部通过”掩盖排除。 |
| `npm.cmd --prefix frontend test` | 初次335通过/1失败；修正新增测试前置/期望后336通过/0失败；[首轮](frontend-01.log)、[复测](frontend-02.log)。原R22-01真实createAuth交错测试继续运行。 |
| `npm.cmd --prefix frontend run build` | exit0；[构建](build-01.log)。构建文件另按交付指纹核对，没有仅展示旧产物。 |
| `uv run --frozen python scripts/verify_shared_server_plans_runtime.py --output evidence/acceptance/2.3/runtime-01` | exit0，首轮两模式Edge/真实业务/各自重启通过；[日志](runtime-01.log)、[结果](runtime-01/results.json)。 |
| 同入口，输出`evidence/acceptance/2.3/runtime-02` | exit0，补既有说明转义断言后的两模式及各自重启通过；[日志](runtime-02.log)、[最终结果](runtime-02/results.json)。产品源码/构建未因该补查改变；不把两轮相加为更大验收规模。 |
| `uv run --frozen python scripts/verify_usage_registration_runtime.py --output evidence/acceptance/2.3/prior-2-2-runtime-01` | exit0；[日志](prior-2-2-runtime-01.log)、[结果](prior-2-2-runtime-01/results.json)。本次实际重跑原2.2创建、未知核对、R22-01/02、拒绝入口、两模式及各自重启；仅驱动中的错误文字断言适配新共享读取提示，不移除原断言。 |
| `scripts/shared_server_plans_manual.py`的prepare/start/status/stop/start/status/stop/status | 全部exit0；[机器预检](manual-preflight.json)及对应manual-*.log。指纹一致、新库无登记、同库重启保持、最后已停止；不算A操作。 |
| `uv run --frozen python evidence/acceptance/2.3/audit_evidence.py` | exit0；[核查日志](audit-evidence-01.log)、[结构化汇总](verification-summary.json)。抽取并核对实际NFR、快照、版本/保护、批准冻结块及人工环境。 |

实际Python/SQLite及后端包版本、锁/构建摘要见delivery/manifest及runtime-02/results。实际Node24.16.0、npm11.13.0、uv0.13.9；稳定Edge为`158.0.4370.45`。浏览器使用全新独立无界面Edge配置，经CDP真实键盘/页面/网络操作；不是A本人操作或仅截图检查。两模式分别为构建同源和Vite开发代理，后端均使用当前隔离应用。

## 逐项AC/NFR开发证据

以下“符合”只指本故事适用范围的开发自检，不表示独立评审、人工接受或全系统完成。源码测试名均在新增test_shared_server_plans系列和shared-server-plans.test.js中，实际执行输出见上表。

| AC | 实际覆盖、证据与限制 |
| --- | --- |
| 01 正确目标/多人/第三人 | `test_real_multi_member_target_no_own_and_whitelist_read_only`：真实API登记S两条、T另条，第三人无本人条仍读取完整S。runtime-02两模式由管理员真实新增目标、两独立浏览器经2.2创建、第三人清单键盘进入/返回；本人区与表同原ID，我标记正确。符合。 |
| 02 不串人/当前资料 | `assert_contact`逐行比P07/P08；草稿隔离及真实当前关联/邮箱前后见continuity与Edge。已有说明从原记录读取；补查以明确合法说明fixture验证完整换行/脚本转义，不算2.5更新操作。符合。 |
| 03 时间/到时/unknown | 后端注入预计前1毫秒/恰到/超过，前端单调时钟恰到断言；Edge真实创建短期预计，未到无提示、到时仍未结束，原ID/version/updated_at/结束字段保持；unknown不过期。浏览器设America/Los_Angeles仍显示完整北京时间，库存UTC毫秒、输出Z。符合。 |
| 04 未结束/空/停用 | 合法self/server_disabled及停用fixture筛选结果为空，终态整行保持；Edge查看真实无登记目标只显示“暂无未结束登记”。真实结束/停用及启用后不恢复仍由2.4/2.7/2.8补验，未记通过。适用读取符合。 |
| 05 撤销遗留/重申 | 真实登记→1.6撤销→原账号登录/重申pending/拒绝/Mock找回仍无权→补正重审；另一有效成员始终可见原条/当前联系和停用提示。获批只member、原ID及整行保持、重复创建409。后端continuity及两模式Edge均执行，E1-R1当前未结束段符合。 |
| 06 关联/邮箱/密码 | 真实1.7核对前后、1.8验证完成前旧邮箱/完成后新邮箱、1.9改密后联系保持；P07/P08一致、原登记逐字段不变，原本人标识不因邮箱/名称变化丢失；新邮箱/登录名入口和重启有实际核对。E1-R2当前未结束段符合，未来终态保持继续后续。 |
| 07 NFR-1 | 有两条真实共享登记及可核对组/邮箱/预计标记、合法第三人正向对照。8类无权身份各覆盖3页+7GET+2创建/错误入口，共96项矩阵；后端[nfr1-api.json](nfr1-api.json)及两种Edge各自result.json都逐项为登记0/课题组0/邮箱0。本人申请不混入共享，不因无数据得到零。当前入口符合，未来新增接口/角色周期继续补。 |
| 08 快照授权/旧页 | [10组快照结果](snapshot-results.json)含真实撤销/重置提交前后建立读取快照；授权和数据同事务，新请求401/403，旧合法快照按先后完成。Edge对撤销/重置分别让旧合法GET晚到，页面清理后不能回填；pageshow/focus/后退/路由均核实，核实失败可重试且不误报撤销。符合。 |
| 09 读写一致 | 真实创建/1.7核对/1.8邮箱完成两种先后均通过。默认SQLite日志下已有读快照使写COMMIT等待，测试闸门释放后共同完成；BEGIN后未SELECT不谎称已建立快照。每次结果为一致旧/新快照，写入后新读见新值，GET无BEGIN IMMEDIATE/业务写入；独立会话/连接与第三连接核对记录齐全。符合，不替代NFR-2。 |
| 10 加载/失败/切目标 | 前端15项新增测试包含不完整响应/缺联系/重复或错归属、真实createAuth核实交错、读取失败及成功创建后重读失败恢复；既有目标/保存晚响应测试继续运行。Edge复现加载隐藏、详情和身份网络故障恢复、同目标两次context交错明确重试、S晚响应不填T且未核实不放行创建。符合。 |
| 11 只读/白名单/缓存 | 响应集合精确断言；member/head及明确合法admin前置均可读，冒用ID创建403、原CSRF回归保持，他人无编辑/结束。全库dump/登记整行保持，GET不改业务时间/资格/角色/head/清单。特殊名称/课题组/说明按Vue插值，no-store；Edge确认URL/持久存储/CacheStorage/service worker无共享资料，测试日志不含真实秘密。符合。 |
| 12 文字/表格/键盘 | 两模式实际Edge记录1280×720/100%、1440×900、900/640宽，第三人键盘清单进入/返回、表格滚动区焦点/ArrowRight，长完整文字换行、局部宽表且整页不横向溢出。最终截图已读图核对；相关文字与warning对比≥4.5，焦点≥3，数值见result.json。本人区优先及我标记清楚。符合开发自检，A尚未亲手操作。 |
| 13 完整真实联动/持久化 | runtime-02两模式新虚构副本均由原注册/申请/审核/CLI及管理员新增服务器、真实P07多人创建、第三人读取、真实身份维护/权限/时间/恢复、同库重启完成；数据库4原条均version1、创建=更新时间、未结束，原head不变。重启共享结果逐字段同最终表。符合当前自检，无真实联络/SMTP/外部反馈。 |

### NFR-2接续及快照真实性

本次适用后端回归实际执行原三类各10轮共30轮，见[nfr2-regression.json](nfr2-regression.json)。它们在623项内，不与2.2旧30轮相加，也不拿10组读写快照代替。创建写规则、唯一约束和迁移没有改动，原测试仍检查两独立客户端/连接同库屏障、请求重叠及第三连接的响应/数量/归属/内容，三类均通过。

新读竞争测试用两个线程池各自独立请求/连接，事件仅控制可观察先后，不通过生产全局锁伪造并发。trace记录BEGIN模式/SQL动词/单调时序、连接和线程，不导出验证码/密码能力。默认日志下写入SQL已执行、COMMIT调用进入但尚未完成时，读仍返回原快照；释放读快照后写提交，新读返回新值。此处不宣称两个写事务同时持锁，也不承诺旧页自动实时发现他人变更。

## 排除、失败和剩余义务

Git原六项`backend/tests/test_git_checkout.py`本次未执行；D22-01继续medium/defer，固定0006_probe重号未修。原模块内部会在临时仓库git add/checkout-index，本任务禁止暂存，因此明确排除。共享读取没有新增SQL或改变过滤规则，14项保护指纹保持，不据债务推断本故事读取失败，也不默认六项通过。原2.2无索引过滤补验只作历史机制证据，本次未冒称重新执行；未来适配编号及允许范围内的真实索引检出义务仍在。

[失败历史](failure-history.json)保留：预检ZoneInfo缺tzdata的工具失败；前端首轮335/1的测试期望修正及336/0复测；证据汇总辅助命令遗漏UTF-8导致GBK读取失败及修正。没有删除首轮日志、把工具失败当产品通过，或把测试适配算作实验A原故事产品返工。

未来真实更新/结束、服务器修正/停用/启用、角色任免/降级/交接及E1-R4未开发未验证，终态fixture不替代它们。真实SMTP投递、现实平台可用性/性能、外部联系、外部价值及教师验收均不由本次虚构自检证明。A人工15项和正式接受待后续，独立评审待新聊天。

## 三条改进与交接

R1：[本人指南](manual-check-guide.md)按5批每批最多3项写清目录/窗口角色、动作/完整命令、预期/停点及反馈；未预填结果。R2：先核源码/构建、角色前置、空登记及限定启停，同版本自动证据覆盖快照/直请求，人工不需假造重复结论；实际补查解释范围并保留旧证据。R3：[新聊天独立评审请求](independent-review-request.md)给主项目绝对目录、空白聊天/未参与关系、完整差异/指纹、返回本开发聊天的准确步骤，不重做X/Y目录。行动仍in-progress，效果等A真实反馈，2.4闭环及第二轮回顾再检查。

实验A仍观察至北京时间`2026-12-07T19:56:03+08:00`，未结算；本次无已证实1.7/2.1原产品缺陷返工，不将新故事测试/工具修正回填原实验首评、返工或工时。所有旧实验及2.2首评/修复/人工历史保持。

使用bmad-build完成批准规格和顺序实施；按用户明确要求由本聊天直接开发/自检，没有子agent。技能默认并行评审/凑发现数/自动done不执行，新聊天承担独立评审。本聊天保留review，未暂存、提交或推送Git，未操作个人库/凭据/真实邮件。
