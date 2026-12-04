# 故事2.8独立代码评审（首轮）

2026-12-04，北京时间。本轮为未参与2.8开发、修复和开发自检的新评审聊天；使用已安装的bmad-code-review，按A明确要求和PC/DOD顺序执行，无子agent。**结论：本故事技术评审通过，有保留项；新增待修产品缺陷0项。** D22-01仍medium/defer/open，Git原六项未执行；O26-01仍open/root-cause-unknown。结论仅适用于本报告的代码指纹与已执行范围，不表示人工接受、全系统完成或发布/迁移门禁通过。

故事保持原生review、规格in-review；A人工检查/明确接受未填写，接受量保持16条120点、剩4条42点。不关闭史诗2、不开始3.1。未修复产品代码，未改原证据、规格、冲刺或规则，未暂存、提交、推送。

## 1. 真实范围与指纹

- 项目根：`D:\UserData\Documents\ChatGPT\软件工程项目`。
- 基线及本轮HEAD：`f0019481dfc9ce5ebce3a5e920138982357058c4`，main；未提交工作区。未联网刷新远端，不据本地引用宣称上传已核验。
- 完整源码差异1840行，20个源码/测试/脚本文件；文档差异6个文件。核对全部新增文件全文，未仅审HEAD或普通git diff。用基线文件及当前全部新增文件重新构造两个patch，逐字一致。
- [交付核验](delivery-audit.json)：268个源码文件、3个构建文件、26个变更文件、451个原交付证据文件的原字节大小和SHA-256全部匹配；无遗漏新增源码。15项受保护文件（含规则、锁、全部0001—0008迁移）匹配。
- Git索引SHA-256：`48b772761b3c92201805965b98381b3f73da27ca213cb3af1263630a5b9dc8b3`；暂存差异为空。结束复核见delivery-audit-final.json。
- 重建产物与送审字节相同：`index-CdXkm2Uf.js`、`index-BiVbxO4w.css`及index.html均匹配。每项独立命令记录开始/结束时全部源码和构建指纹，均相等，见各`*-command.json`。

原交付入口：[manifest](../../../acceptance/2.8/delivery/manifest.json)、[source.patch](../../../acceptance/2.8/delivery/source.patch)、[documents.patch](../../../acceptance/2.8/delivery/documents.patch)、[evidence-manifest](../../../acceptance/2.8/delivery/evidence-manifest.json)。本轮新增材料均在本目录；未复制旧证据、未生成ZIP。

以下既有本地项只识别路径并排除，未读未脱敏日志正文，未搬移或删除：`evidence/acceptance/2.7/backend-target-01.log`、`evidence/reviews/2.4/round-01/empty-npm-config/cache/`、`evidence/reviews/2.6/round-01/empty-npm-config/cache/`、`evidence/reviews/2.6/round-02/empty-npm-config/cache/`。

## 2. 规格和契约

先完整读取根AGENTS.md、_bmad-output/project-context.md及independent-review-request.md；再读取正式epics.md故事2.8全文（15项AC、边界、实现约束与完成条件），规格spec-2-8-reenable-server.md、start-and-plan.md、report.md及failure-history.json。

依据包括：PRD角色表、FR-1—FR-15适用部分、BR与两项NFR；M2原服务器重新启用修订；架构职责/不变量/AD-1—AD-7；technical-contract数据/权限/事务/接口；verification-plan隔离、NFR、竞争、故障及证据；local-runbook运行/恢复；DESIGN及EXPERIENCE的P11/P06/P07、状态/确认/键盘/F6。另核对D-052/061/075/109/119/211、第二轮计划v1.1、首轮retrospective的R1—R3、当前sprint-status、课程手册§11、前序评审的D22-01/O26-01及本轮人工指南/预检记录。

实施规格不能覆盖正式AC；原规划中的“未实施/全部未执行”为当时历史表述，当前状态依据现行跟踪与本轮执行证据。真实角色任免/交接不是本故事前置，也未被本轮fixture替代。

## 3. 本轮独立实际执行

所有命令从项目根运行，使用既有.venv及锁定依赖，顺序执行；没有安装或升级依赖。包装器为[run_check.py](run_check.py)，清除应用/SMTP环境，npm使用本目录空user/global配置及.analysis独立缓存。

| 验证 | 本轮实际结果 | 新证据 |
| --- | --- | --- |
| 适用后端全套 | **890/890通过**；明确排除test_git_checkout.py的原六项，无其他排除 | [日志](backend-full-01.log)、backend-full-01-command.json |
| 前端全套 | **517/517通过**，0失败/跳过 | [日志](frontend-01.log)、frontend-01-command.json |
| Vite构建 | 退出0，生成产物与交付相同 | [日志](build-01.log)、build-01-command.json |
| 2.8实际Edge生命周期 | demo构建同源、development Vite代理均通过 | [汇总](runtime-01/results.json)、runtime-01.log及runtime-01-command.json |
| 重启、另路径恢复及恢复后业务 | 两模式源库重启、恢复副本启动/旧终态/重复拒绝/结束后新建通过，原库不改 | runtime-01/{demo,development}/backup-restoration.json、edge/restart.json、edge/restored.json、restored-business.log |
| 原交付与本轮运行快照独立审计 | 均逐字段/摘要核对通过 | [原交付审计](runtime-02-audit.json)、[本轮审计](runtime-01-audit.json)、[审计脚本](audit_runtime.py) |

具体命令及前后指纹见[verification-summary.json](verification-summary.json)。后端本轮为完整890项，不将开发阶段888+补查2改写成其当时完整跑过890。日志解析再次确认：NFR-2 A/B/C各10轮；启用/修正/创建6项独立请求竞争，两个BEGIN均早于首个提交/回滚；真实SQLite等待2项，真实1.9改密竞争两序2项。第三连接和请求关闭断言均通过。隔离审计`personal_file_or_database_or_network_attempts_blocked=[]`。

环境：Python3.14.5、SQLite3.50.4、Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0、Waitress3.0.2、pytest9.2.0、Node24.16.0；Windows安装稳定Edge **158.0.4370.45**，headless原生CDP。两模式均实际使用1280×720 CSS/100%基线、1440参考及900/640宽度；DOM/键盘断言与截图并用。另人工读图复核本轮demo的confirmation-1280、development的confirmation-640：长目标、版本、核实责任、旧登记/实验边界及两按钮可查看，未见遮盖或横向溢出。全页截图高度不是视口高度，AI浏览器检查不是A人工或完整无障碍认证。

复用的runtime驱动在results.json中固定输出`independent_review=false`，本轮未改驱动或该原始字段；独立性依据本新聊天参与关系、本目录新命令及新日志，不据该常量或开发摘要推定。

## 4. 七项重点及正式AC核对

| 重点/AC | 代码核对与实际证据 | 判断 |
| --- | --- | --- |
| 当前权限、原ID、版本、确认取消与重复；01/05/06/10 | backend/app/services/servers.py:146在transaction后require_scope、target，再校验唯一expected_version；当前enabled合法重复只返回现状，停用态实际变更才比version。api/servers.py:54仍受全局CSRF。51项本故事测试与全套矩阵核匿名/未申/待审/拒绝/撤销/重申两态/成员/重置旧登录；admin/head有正向对照。Edge取消/Escape零POST、确认固定原ID/原版本、重复无改动。 | 符合；角色改变仅隔离前置，史诗3另验 |
| 启用仅原清单、旧字段完全保持；02/03 | data/servers.py:47仅UPDATE原行enabled/version/updated_at，无登记写操作。全业务快照只servers键改变，且只有一行的这三字段不同；6条旧登记整行保持，涵盖self、已更新计划、多人/撤销遗留及管理者本人。P07不列旧终态，原ID结果仍原原因/时刻。 | 符合，无恢复/复制/重写旧条 |
| 真实生命周期、唯一及多人共享；04/09/12 | 后端和Edge使用真实创建/更新/本人结束/停用→启用→新N；旧R更新REGISTRATION_ENDED、结束ALREADY_ENDED，N整行不改；同人重复REGISTRATION_EXISTS、另一成员同台成功。部分唯一索引仍只约束ended_at IS NULL。实际撤销→重申→拒绝→补正→再获批、关联、Mock换邮箱/找回及重启保持三类登记。 | 符合；新N是独立ID/独立业务 |
| 跨周期、并发、冲突及回滚；06—11 | 旧停用在新启用后409、旧启用在再停用后409；修正/启用和创建/启用两种取锁先后均真实独立连接重叠，第三连接核结果。等待失权/版本变化后拒绝；改密先则SESSION_RESET，启用先则保持。原行更新后/提交前故障共同回滚，忙碌503 DATABASE_BUSY，连接关闭。 | 符合；未用顺序调用冒充并发 |
| 目标、悬挂/晚响应、未知、失权及焦点；13/14 | server-enabling.js:48/99/136及同页operation/epoch/最高已知版本合并，切换使旧操作失效；不自动替旧确认换新版本。ServersView.vue:111起保护操作归属及用户后续焦点活动；dialog内容另核当前权限。每模式8项GET/POST×旧成功失败×切T/回S均保持新目标内容/busy/焦点；旧停用晚于新启用不倒退。真提交丢响应、身份核实网络失败后仅原ID GET核当前事实，不自动重放；失权/真实改密清页。 | 符合；可控恢复不等于O26根因解决 |
| 完整备份、另路径恢复及重启；15 | runtime驱动在停止源服务后SQLite backup现状至单独文件，再恢复至第三路径；完整schema和10表摘要/外键/integrity/部分唯一/head校验一致。恢复副本正常启动、原账号读取、两旧原因保持、已有登记拒绝，结束后新建不同ID成功；随后再次核源库完整摘要保持。 | 符合；不是只检查文件复制成功 |
| O26、Git六项/D22及未来联动 | 见§6。原观察及未执行项如实保持，无自动关闭；故事状态和人工记录保持。 | 有保留项，不作全系统结论 |

补充调用链核对：require_scope读取当前会话auth_version、active、角色和head；事务使用显式BEGIN IMMEDIATE/COMMIT/ROLLBACK及teardown关闭，无子操作提前提交。共享读取授权和查询处于同一只读事务，当前邮箱/课题组按原已核对关系展示。响应字段白名单、no-store、Vue转义及无敏感持久浏览器存储维持。实际AutoDL操作、实验启动/释放和资源空闲均未宣称发生。

## 5. 原失败/修复/重测充分性

| 原事件 | 核对到的失败与修复 | 本轮判断 |
| --- | --- | --- |
| DEV28-T01 | 首轮48通过/1失败；创建先拒绝，旧helper未在异常前放行第二请求。现helper在取首锁后、业务yield前安排重叠。 | 本轮6项真实重叠及第三连接通过；测试设施修复成立 |
| DEV28-F01 | 原frontend-01实际模板仍渲染失权确认目标；当前启用/停用dialog加当前authenticated/management和非核实中保护。 | 517项含原模板拒绝断言，Edge失权清页通过；修复成立 |
| DEV28-F02 | 原correction-regression-01诊断显示清单刷新触发observeServer过早换摘要版本、锁住旧草稿；当前仅操作核对/保存时跨模型通知，普通列表保持草稿/原版本到服务端409。 | 新前端断言通过；原第三轮两模式结果与当前指纹一致，原失败不归零、不并入O26 |
| DEV28-T02 | 原第二轮failure-diagnostics-4明确为/account、已登录管理员；原脚本再次login等待登录框。当前差异只删重复login，继续沿原Cookie管理核验。 | 调用关系及原第三轮通过相符，未降低后续失权断言 |

原四项失败及修复/重测原件保留，451项证据指纹核验保证未被本轮覆盖。本轮未重跑完整2.6修正/原焦点/2.7停用旧浏览器脚本；采用其当前同版本原结果，加本轮全套前后端及2.8两模式实际跨操作/焦点/生命周期验证，不把引用记为新实跑。完整2.2—2.5旧浏览器脚本也未重跑；P07与登记服务同字节部分按reused-evidence.json核对引用。

本评审另有三个工具问题，均见[tool-failures.md](tool-failures.md)：tzdata缺失导致包装器在测试前失败；PowerShell不支持Bash路径展开；前端测试已退出0后包装器显示日志时GBK编码失败。仅改评审自用脚本，原命令/日志保留。前端517通过以原日志和子进程退出码为据，未隐藏包装器退出1，也未无理由覆盖重跑。

## 6. 保留项、未执行与未来联动

**D22-01 / medium / defer / open（基线已存在，非本故事引入）。**已读backend/tests/test_git_checkout.py全文件；第49/151行附近固定0006_probe.sql与现有0006_servers及连续0001—0008迁移链重号，migrations.scripts按连续编号会拒绝。原六项仍未执行，未运行临时仓库git add/checkout-index，也未把它们计入890项通过。当前原字节/索引/重建匹配只能证明当前送审副本一致，不能证明真实Git clean/checkout后的迁移及旧库启动/未来升级可用。需后续明确允许隔离索引操作的任务适配探针、运行六项并留证；本故事技术评审通过或以后A接受均不能自动关闭该债务，相关交付/迁移门禁仍未覆盖。

**O26-01 / open / root-cause-unknown。**原2.6 runtime-04 development焦点后context核实失败及草稿被清现象保留；原failure.json无底层context请求状态、解析错误、request_id或完整focus/visibility/身份代次时间线。本轮有真实可控context网络失败/恢复，未观察到因此越权或写错目标，但不能确定原现象是网络、代理、解析或产品竞态，更不能用本轮通过或DEV28-F02/T02已定位的不同原因销项。剩余影响是未量化的间歇核实失败、清除未保存草稿的可用性风险。再现时留上述请求及事件证据，不记录凭据、不自动重放；本报告未将未明原因包装成已证明新增缺陷。

**R1—R3继续in-progress。**人工指南每批最多三项，含绝对目录/窗口/虚构角色/具体命令动作/预期和停点；有当前源码/构建/角色/限定启停预检及独立聊天交接入口。本轮只核对这些材料，不启动或改写A待验副本，不预填A步骤效果/满意度，不关闭行动。

**未执行/后续：**A本人M01—M15及明确接受；个人库维护/恢复、个人配置/凭据、真实邮件、AutoDL；真实任命/降级/交接及E1-R4（史诗3）；未来入口合并的完整FR/NFR、干净Git检出/课程门禁、现实外部价值均不由本轮宣称完成。角色fixture只用于本故事授权边界；不冒充真实任免。恢复副本的development主流程走Vite代理，恢复后的浏览器读取按该模式后端本机地址执行；这不冒称另跑了一套恢复副本Vite全生命周期。

实验A仍按原安排观察至**2026-12-07 19:56:03北京时间**，不提前结算、不重开X/Y、不补造返工数、个人分钟/等待或消息精确时间。

## 7. 分流与交回

顺序完成缺陷搜索、边界/竞态、验证缺口、正式AC四个视角；由同一独立评审聊天执行，不冒称四个独立agent。没有数量下限，没有未经证实的猜测列为缺陷。

分流：**0项decision_needed、0项新增patch；沿用1项既有defer（D22-01），另保留O26-01观察。**未生成虚构的Rejected条目。依用户指令覆盖技能默认并行、最低问题数、修复/自动done与下一故事菜单：只保存本报告及评审新证据，不改规格或冲刺状态。

请将本报告路径和“技术评审通过，有保留项；新增待修产品缺陷0项，Git六项/D22-01及O26-01保持”带回原2.8开发聊天。A人工验收和明确接受仍是后续步骤，本报告不代为办理。
