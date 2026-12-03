# 故事2.5新聊天独立首评

**结论：需修改。新增1项 medium / P2 产品问题 R25-01，未修复、未关闭；既有 D22-01 继续 medium / defer、未关闭。**

2026-12-03，北京时间。本评审聊天未参与2.5开发或修复；使用已安装 `bmad-code-review`，按用户及项目规则顺序执行，不启动子agent。现有730项后端、423项前端及构建通过，不能覆盖新增独立反例的失败。故事保持原生 `review` / 规格 `in-review`，人工验收及接受留空。

## 评审对象与完整性

- 真实基线、当前HEAD：`a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a`；本地分支 `main`。评审对象为未提交工作区，未查询远程，不用HEAD代替实际源码。
- 先完整读取根 `AGENTS.md`、`_bmad-output/project-context.md`，再读取 `evidence/acceptance/2.5/independent-review-request.md`、preflight、规格批准、delivery清单及实际代码。
- 完整源码差异 `evidence/acceptance/2.5/delivery/source.patch` 共1454行，17个变更源码文件，其中12个新增文件全文；SHA256 `d46964481b734bba76e2c1ad2fd38d56b70f65cab79c7fc9950793093165ee08`。按四段完整读取，核对实际五个产品文件、新测试及全部新脚本。另核对 `documents.patch` 与实际文档差异；历史混合行尾造成的字符串不等已排除，所有重建行内容一致，见 [行尾审计](document-patch-line-ending-audit.json)。没有漏掉未跟踪新增源码。
- 231个源码/配置/锁文件、3个构建文件、15个保护文件均与原交付摘要一致；305个原交付证据文件摘要保持。没有无法解释的初始变动。构建重新执行后仍为同一产物摘要。
- Git索引SHA256仍为 `9191ffba65035cccd3b0ebbaf0ea78f62cdc401d1ba8ff6a5c33bd805b2b8b21`，cached diff为空；未暂存、提交、推送或切换分支。2.4既有npm缓存保留并排除；本轮npm使用 `.analysis/independent-2-5-empty-npm/` 空用户/全局配置和独立缓存。
- 本轮只新增本目录评审证据，并在规格非冻结区及既有deferred-work中记录发现。规格批准冻结块保持，不改产品、规则、迁移、依赖或冲刺状态；原交付manifest不重写。技术检查前状态见 [delivery-verification.json](delivery-verification.json)，最终状态见 [final-evidence-audit.json](final-evidence-audit.json)。

正式依据：`epics.md:2966` 起故事2.5的14项AC及相邻2.4接续；PRD角色、FR-4—7、BR-1/5/11/13/18/21/26/29及NFR；架构主文职责、不变量、AD-1—7；technical-contract全篇，尤其§2—4/6；verification-plan、local-runbook；DESIGN tokens与正文、EXPERIENCE P07/表单/状态/身份变化/F4；D-024/034/075/084/085/105/106/204；已批准规格及start-and-plan。正式epics中的“未实施/未执行”是规划原时点，当前状态另查证据，不据旧文字撤销已批准要求。

技能适配：已执行工作流/配置解析，prepend/append/persistent facts均为空。四个视角（通用缺陷、边界路径、验证缺口、AC审计）由同一独立评审聊天顺序完成，不称四名独立评审者。用户已明确评审范围与只记录处置，不另询问已确定的目标/规格/修复选择；不采用技能默认子agent、问题数量下限、自动修复、自动标done或下一故事步骤。

## R25-01：废弃目标的未返回更新请求继续阻塞新目标

**medium / P2；patch；open。关联 AC-2.5-10/13/14、PC-08/13/14，及本次重点5。**

位置：`frontend/src/usage-registrations.js:299` 的 `clear()` 及303—308的目标失效分支。清理base/context/uncertain后仍保留 `busy=true`；302行继续把busy映射到 `usage.state.updating`。310—312行因此不能初始化新目标草稿；31/188/287行及详情页124/136行继续禁止创建、结束、更新和核对。busy只在旧 `checkResult` / `save` 的finally（359/392行）解除。

**实际触发与结果：** S上发起PATCH，或PATCH结果不明后发起原ID GET，将该响应保持在途；经Vue参数路由切换至T，T的当前身份、服务器与共享内容均已正常加载。若T已有本人登记，更新表单不出现，结束/核对禁用；若T无本人登记，创建/核对禁用。页面还显示“正在核对或保存本人计划”。只有释放S的旧响应后才恢复。`api.js`使用fetch且没有超时/取消，故不能保证旧Promise会有界结束；持续pending时此详情组件中没有恢复入口。这里没有把受控观察的1.2秒冒称实测无限等待，持续阻塞由状态路径及缺少有界释放共同确认。离开详情卸载组件或整页重载可绕开，但新目标本身已ready，仍不应依赖旧目标的结果。

**复现证据：**

1. [独立模型探针](pending-operation-probe.mjs)：PATCH/GET × 新目标已有登记/空，共4项正确行为断言全部失败；[原始失败日志](independent-pending-01.log)、[实际命令/退出1](independent-pending-01-command.json)。快照均为 `target=4,status=ready,context=null,busy=true,updating=true,base=null`；释放旧响应后恢复为true。没有修改产品让测试失败。
2. [独立Edge脚本](pending-target-edge.mjs)及 [隔离运行器](runtime_probe.py)：demo构建同源、development代理各4场景，8/8实际复现；Edge `158.0.4370.45`，1280×720 CSS像素/100%。[demo结果](pending-edge-01/demo/result.json)、[development结果](pending-edge-01/development/result.json)。`probeCompleted=true`和运行退出0表示复现程序完成，`productMeetsTargetIndependence=false`明确表示产品未通过。
3. [demo已登记目标截图](pending-edge-01/demo/owner/PATCH-existing-blocked.png)、[demo空目标截图](pending-edge-01/demo/owner/GET-empty-blocked.png)。观察发生在旧响应仍被持有时，随后释放并确认恢复。临时库由原注册/审核/CLI/服务器API建立，真实邮件及AutoDL操作均0。

**现有验证为什么未捕获：** 已读取并搜索全部前端测试及使用点。`frontend/tests/update-registrations.test.js:112—116`先resolve/reject并await旧task，才断言新条可用；`scripts/verify_update_registration_late_edge.mjs:38—53`同样先释放旧响应，再检查新N。它们保护“晚响应完成后可恢复”，没有检查“旧响应未返回时新目标能独立操作”。本轮现有423项全部通过而独立4项失败，证明该缺口有实际影响。此验证缺口与产品问题为同一根因，合并为1项，不重复计数。

**交回开发的修复要求（未执行）：** 失效操作应释放其对当前目标的busy/互斥占用，并用操作归属/代次保护新操作，不能让旧finally解除后来新请求的锁。继续保留原ID核对、同目标未知结果不重放及旧成功/异常响应不回填。补上“保持旧PATCH/GET未返回就操作T”的已有/空目标断言，同时验证后来旧成功/失败不会干扰T进行中的新操作。修后另轮保留增量、失败历史、源码/构建指纹及复验，不在本轮修产品。

## 实际执行与逐AC核对

所有命令从项目根目录执行，使用已有锁定 `.venv`，没有重新安装依赖。完整命令、工作目录、起止时刻及退出码见各 `*-command.json`；汇总/独立事务轨迹核对见 [technical-evidence-audit.json](technical-evidence-audit.json)。Python3.14.5 / SQLite3.50.4；实际Edge158.0.4370.45。公共pytest隔离在收集期屏蔽个人配置/库/网络，最终 `TEST_ISOLATION` blocked列表为空。隔离自测中的sentinel/被拦截访问是测试临时虚构对象，不是访问个人库。

复用的主流程运行器在JSON中固定写入 `independent_review=false`，本轮保持其原始输出；该程序本身不作评审。这里的“本评审重新执行”以本目录新命令/日志/时刻及独立新探针为依据，不把原开发输出改写成另一名评审者的结论。

| 本轮执行 | 实际结果 | 证据 |
| --- | --- | --- |
| `python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s` | 730通过，307.14秒；包括新增管理者本人正向2项。Git六项未执行 | [backend-all-01.log](backend-all-01.log) |
| `npm.cmd --prefix frontend test` | 现有423通过，0失败/跳过 | [frontend-all-01.log](frontend-all-01.log) |
| 独立新模型反例4项 | 0通过、4失败，均为R25-01 | [independent-pending-01.log](independent-pending-01.log) |
| `npm.cmd --prefix frontend run build` | 通过，产物与交付摘要一致 | [build-01.log](build-01.log) |
| 独立新Edge反例 | 两模式共8场景均复现R25-01；响应释放后可恢复 | [pending-edge-01/](pending-edge-01/) |
| 现有2.5主流程运行器由本评审重新执行 | 两模式主流程、第三连接逐字段、各自同库重启通过 | [runtime-main-01/results.json](runtime-main-01/results.json)及两模式edge/result/restart.json |

| 正式AC | 独立检查结果及实际依据 |
| --- | --- |
| 01 同页原行保存 | 当前范围符合。真实创建后PATCH原行；version+1/服务端updated_at，ID/归属/创建/终态和他人保持；本轮主流程本人及共享重读、两模式重启。 |
| 02 严格未来/时区 | 符合。规则测试含等于/过去/无时区/无效/缺值/矛盾；真实锁等待后恰到拒绝且整行不变。Edge将浏览器时区改洛杉矶，输入仍是完整北京时间、输出Z、库存UTC毫秒；原预计过期可合法更新。 |
| 03 说明条件 | 符合。六组原新预计×空/Unicode空白/长文本：延长、at→unknown必填；提前、unknown→未来、合法原值不变不强制。Edge四种实际切换及缺说明拒绝、长文本转义。 |
| 04 先版本/旧页冲突 | 符合。20→18后旧19先409 VERSION_CONFLICT、无字段错误，整行及updated_at保持；刷新后18→19才需说明。真实两个独立连接重叠，胜者提交、后者回滚，第三连接保持胜者。 |
| 05 当前权限/CSRF | 符合。8种无资格/无效登录×原ID/不存在ID×PATCH/GET共32项零泄露，有真实共享数据及active正向对照；member/admin/head不能改他人，admin/head本人可改；伪造身份/归属/结束字段、缺/错CSRF拒绝。权限在业务字段/版本反馈前。 |
| 06 真实更新/结束两序 | 符合并补2.4 AC08技术联动。实际同文件库、两个客户端/请求/连接，以写后提交前事件保持第一个事务，第二个已进入BEGIN IMMEDIATE等待，再释放。更新先：UPDATED→ENDED，最终self/version3保留新计划；结束先：结束成功→旧更新拒绝，第二事务ROLLBACK，最终self/version2保留原计划。第三连接检查终态/原因/操作者/时刻/归属、他人及共享移除；本评审另从日志核对第二BEGIN早于第一COMMIT。不是单连接顺序调用或直接改库冒充。 |
| 07 旧R/新N | 当前边界符合。真实结束R再创建N，旧R更新/重复结束不伤N、不重开终态。server_disabled仅合法隔离前置；未把它当真实停用/启用闭环。 |
| 08 等待期间失权 | 当前边界符合。真实撤销/找回先完成后旧更新拒绝、整行保持；合法更新先提交后撤销保留；锁后时间复核通过。停用仅合法状态前置，真实停用/角色操作待未来。旧身份清内容及成功/异常晚响应由现有模型全套、本轮Edge撤销及原同指纹证据核对。 |
| 09 共享/派生时间 | 符合。本人/共享的新预计、说明、更新时间一致；新短期预计到时出现提示但数据库逐字段保持；unknown不过期；只读不刷新version/updated_at，读取失败不假空。 |
| 10 未知/切目标 | **不通过：R25-01。** 当前目标已有的未知原ID读取、不推断历史/不重放、冲突不静默套版保护通过；未返回旧请求的busy仍会阻塞新目标，现有晚响应通过记录不能覆盖此反例。 |
| 11 回滚/503 | 符合。写后提交前注入故障整行共同回滚；独立连接持锁超时503 DATABASE_BUSY，非版本冲突；字段/版本拒绝无写入，连接finally显式回滚/关闭；没有替换插入或全局Python锁。 |
| 12 身份维护保持 | 当前身份链符合。实际更新及self旧条→撤销→重申/拒绝/补正/重审→核对关联/Mock换邮箱/找回→新密码登录/后续更新/重启。原ID、最新计划及终态不被身份维护改写，共享取当前资料，旧Cookie失效。真实服务器维护/角色链仍待后续。 |
| 13 同页UX/键盘 | 常规路径技术检查符合，**异常恢复受R25-01影响，不能整体通过。** 本轮Edge实际Tab/焦点、1280/1440/900/640、长文本/XSS、摘要/草稿分离，另查看常规和阻塞截图；no-store、无持久存储检查保持。A人工操作没有执行。 |
| 14 完整闭环/持久化 | 本轮两模式创建→共享→四类更新→共享→结束、新N、原ID未知/撤销及重启实际通过；真实并发及身份链通过。**由于R25-01未关闭，不给整故事通过。** 后续关闭与角色链不提前计入。 |

新增入口NFR-1：上述32个无权请求均零共享登记/课题组/邮箱，另有active真实数据对照。NFR-2本轮完整后端套件实际重跑三类各10轮、共30轮并全部通过；有独立连接/屏障和第三连接落库，并非以更新竞争代替创建竞争。本轮730与原开发728+后补2的叙述分别成立，不回写开发历史。

## 回归、历史与未执行

创建/共享/结束：本轮后端全套与前端全套覆盖原入口及2.4 R24-01；本轮2.5 Edge闭环也真实执行这三条业务路径和两模式重启。开发阶段 `related-runtime-01` 的三个原专项Edge脚本及 `late-runtime-02` 的两模式各20个晚响应场景，本轮读取脚本/实际result/restart/日志并核对同产品摘要，**没有独立重跑这些专项脚本**。这不影响新增R25-01反例，原专项通过的声明只适用于其实际断言。

原F25-01产品恢复遗漏、T25-01控制台编码、T25-02重复let变量、T25-03Vue同步等待、T25-04行尾检查的首失败/修复/重测均已核对；305个原交付文件摘要保持。不覆盖39通过/4失败、原Edge首失败或默认git diff --check退出2，不将开发自检冒称评审结论。R25-01为本轮新增发现，不回写原历史或提前结算实验返工。

本评审自身过程记录：首条读取误带不存在的无关路径，退出1，未修改文件，之后以正确入口继续；首次patch重建字符串比较对README/progress报不等，经逐行重建及原字节摘要核对确认为混合行尾，见初始delivery-verification与行尾审计。两者均非产品问题；保留原观测，不包装为通过或另凑缺陷。独立4项红测和8项Edge复现是产品失败证据，不能当作工具异常排除。

**D22-01 / medium / defer / 未关闭（既有，非2.5新增）**：`backend/tests/test_git_checkout.py:49/151` 固定0006_probe与现有0006迁移重号；本故事未改迁移/过滤及该测试，故不推导新增运行问题，也不宣称原六项若运行必然全通过。内部会在临时仓库git add/checkout-index，所以本轮整模块六项明确未执行。源码/迁移原字节及索引核对不替代真实检出。后续仍须在明确允许隔离仓库暂存的任务中适配探针并运行原六项。本次未执行该已知失败、未修复、未关闭。

未执行/后续义务：A本人15项操作及明确接受、真实服务器修正/停用/启用及管理关闭事务、真实角色任免/交接/E1-R4、全系统最终合并NFR与完整业务备份恢复，继续对应故事。fixture只说明当前边界；本评审没有开发未来功能。没有操作个人库/个人凭据、真实邮件或AutoDL；本轮隔离服务均由运行器限定进程回收，临时测试库与生成的虚构凭据只用于本轮环境，不动原本人预检环境。

累计已接受13条94点、剩7条68点保持；2.5的8点尚未接受。R1—R3保持in-progress。实验A观察截止仍为北京时间 **2026-12-07 19:56:03**，本轮不提前结算、不改X/Y历史或推算个人工时。

## 交接

分流：0项decision-needed、1项patch（R25-01，只记录）、1项既有defer（D22-01，未关闭）。只在规格非冻结区写Review Findings和deferred-work接续，不调整原生状态。完整机器记录见 [findings.json](findings.json) 与 [final-evidence-audit.json](final-evidence-audit.json)。

返回原开发聊天修复R25-01并另轮提交复验材料；本轮没有任何产品修复。关闭问题后再由原开发聊天安排A本人验收与明确接受；不自动标done，不暂存/提交/推送，不开始2.6。
