# 故事2.3独立代码评审：通过，保留既有测试债务

评审日期：2026-12-02，北京时间。真实基线：`dbc6d5b4e0498a600113b1c04c5bdac232155707`，main，`feat: create and verify own server usage registrations`。对象为该基线至当前未提交磁盘内容。

**结论：当前故事范围独立代码评审通过，0项待修产品或工具问题，0项待用户选择；既有D22-01仍为medium/defer，Git原六项仍未执行。** 这不是A人工验收或接受，也不是全系统FR/NFR完成。故事保持review，规格保持in-review，接受数量仍11条81点；本次没有开始2.4。

本聊天未参与2.3开发或修复。使用已安装bmad-code-review：读取SKILL、解析workflow/config，按步骤收集基线/规格、核查源码/边界/验证缺口/AC、分流并记录。按A明确要求由本聊天顺序完成，没有子agent；未声称执行默认的上下文隔离多评审者流程。用户明确边界优先：不凑最低发现数、不重复请求继续、不修代码、不回写规格/冲刺状态或自动done，记录只在本评审新目录。工作流on_complete解析为空。

## 范围及指纹

先完整读根AGENTS及project-context，再读独立评审请求；回查正式epics的2.3全部13项AC、依赖与约束、实施规格和start-and-plan、PRD的FR-3/4/7/8及身份维护/BR/NFR、M1原账号重申修订、架构AD-1—7及technical-contract/verification-plan/local-runbook、DESIGN/EXPERIENCE的P06/P07/P08/F3及状态/缓存/键盘契约。另读第二轮计划v1.1、首轮retrospective的R1—R3、D-201、2.2原评审与Git债务、2.3开发报告/批准/失败记录/人工指南。规则中的旧冻结和旧统计按当时历史处理，当前状态按实际接受与跟踪接续。

自行从真实commit与磁盘重建差异，没有只读开发摘要或把HEAD当本故事源码：

- 16个源码/测试/工具文件，8个新增；源码补丁1402行，新增1219、删除15行。含三份新增后端测试、前端新增测试、捕获/人工/Edge/runtime工具全文，以及原2.2驱动的文字断言适配。
- 4个文档，1个新增；文档补丁149行，新增107、删除3行。
- 210项源码、3项构建、20项变更、14项保护文件、182项开发证据逐字节SHA-256均匹配。独立重建的source.patch/documents.patch与交付补丁相同。
- commit存在且HEAD正确、main、暂存差异为空，索引摘要与开工及交付相同。评审前后源码/构建/保护文件/开发证据均无差异。规则、2.2原证据、实验A原证据没有本次改动。

证据：[初始核对](scope-audit.json)、[最终核对](scope-audit-final.json)、[完整源码差异](source.patch)、[文档差异](documents.patch)、[独立核验器](audit_scope.py)、[最终日志](scope-final.log)。它们核对原delivery/manifest、两份patch及evidence-manifest；不复制旧证据树、不递归封存或制作ZIP。评审新增文件均位于当前round-01。

## 六项重点及逐AC结论

| AC | 独立核查、实际验证及边界 |
| --- | --- |
| 01 多人及正确目标 | data/shared_open按server_id和ended_at筛选，owner来自稳定account_id。真实新增服务器→两名成员经2.2各创建→第三人无本人条仍读两行，另一服务器不混入；本人区和表格同原ID，“我”按账号标识。后端及两模式Edge实际通过。 |
| 02 当前资料同源 | 明确联查registrations/accounts/verified_profiles，不读申请草稿。逐行对照P08的当前课题组、平台账号、邮箱、资格提示一致；系统登录名不冒充平台账号。缺profile时503且不返回部分表，不报空。 |
| 03 时间及只读 | at在预计前1毫秒、恰到、超过/跨日读取，unknown无过期；单调时钟恰到及真实短期预计页面保持均验证。非北京浏览器America/Los_Angeles仍按北京显示，接口Z/库UTC毫秒；到时后原ID/version/updated_at/结束字段保持，不自动结束，不声称空闲。 |
| 04 筛选及空表 | 真正无登记目标显示“暂无未结束登记”。合法self/server_disabled终态和停用fixture只用于读取筛选，原终态保持；不算真实结束/停用/重新启用通过，留2.4/2.7/2.8。 |
| 05 被查者撤销与查询者失权 | 真实撤销→原账号重申pending→拒绝→找回仍无权→补正重审；另一有效成员持续看原遗留/邮箱及“成员已停用，实际使用情况未确认”。失权者新共享/登记请求拒绝，再获批仅member，原行保持且重复创建409；两种资格边界没有混用。 |
| 06 资料/邮箱/改密 | 真实1.7核对前后、1.8换邮箱验证完成前后、1.9改密及同库重启；P07/P08取当前已生效资料，未验证邮箱不公开，改密不改联系。原登记逐字段保持，新邮箱/登录名用新密码回同账号，“我”不丢。SMTP仅Mock。 |
| 07 NFR-1 | 实际8身份×12项，详见下节。每项都有有效共享数据和合法第三人对照；当前入口拒绝且共享登记/课题组/邮箱均零。未来角色周期及新增入口仍须接续。 |
| 08 授权快照/旧页 | require_scope在BEGIN只读事务内先于目标/本人/共享查询；真实撤销或重置提交的前后各执行。旧合法快照可完成，新请求分别403/401且无data。真实Edge的pageshow/focus/后退、明确失权后旧GET晚到均不回填；网络核实失败可重试且不误报撤销。 |
| 09 读写一致 | 真实创建/资料核对/邮箱完成与读取的两种先后均执行，共10组（含AC08）。默认日志下已有读快照时写COMMIT等待，释放读事务后完成；BEGIN未SELECT不算已经建立快照。独立连接/请求及第三连接核验，读无写SQL或BEGIN IMMEDIATE，返回一致旧/新资料；新读见提交结果。 |
| 10 加载/恢复/晚响应 | 前端真实createAuth交错测试及Edge覆盖同人同目标双核实、S→T晚响应、读取/身份网络异常、重试恢复；清旧共享表、未核实不放行创建、不把失败当空。创建成功后重新GET共享快照，重读失败不自动重放POST。R22-01原问题所涉路径本次实际回归通过。 |
| 11 白名单/只读/缓存 | serialize_shared显式字段集；member/head及合法admin前置可读，冒用他人ID创建403、原CSRF回归通过。他人表无编辑/结束控件，Vue插值转义，已有说明原样显示。全库dump及登记原行核对GET无业务写入；响应no-store，浏览器URL/localStorage/sessionStorage/CacheStorage/service worker未存共享资料。 |
| 12 表格/文字/键盘 | 实际Edge158.0.4370.45，两模式1280×720/100%、1440×900及900/640窄窗；键盘进入/返回、表格焦点/横向滚动、长名/邮箱/说明与状态文字通过。另实际读图核对demo的1280/640及development长联系截图，未见遮挡/省略导致认错对象；局部滚动不当整页溢出。截图只辅助已执行的浏览器操作，不能替代A本人验收。 |
| 13 完整联动/持久化 | 新虚构副本经原注册/申请/审核API及真实bootstrap CLI准备，正常demo/开发代理分别执行上述多人、身份、时间、异常/拒绝，并各自同库重启。4条原登记均version1、创建=更新时间、未结束，head不变，重启plans逐字段相同。未证明真实投递、外部联系或外部价值。 |

主要实现位置：`backend/app/data/usage_registrations.py:10`、`backend/app/services/usage_registrations.py:31/42`；`frontend/src/usage-registrations.js:32/35/48/57/69/143`、`frontend/src/views/ServerDetailView.vue:30/78`。追踪了未改的auth当前授权、数据库transaction/teardown、P08读源、响应头/错误处理、App生命周期/路由/API身份代次及公共测试隔离，不仅检查差异行。

实际证据：后端[可读复验日志](backend-focused-02.log)、前端[日志](frontend-01.log)、两模式[运行/数据库结果](runtime-01/results.json)，各模式`edge/result.json`、`edge/restart.json`及页面截图；[独立结构复核](verification-audit.json)关联每一组结果。运行器自带`independent_review=false`沿用工具原元数据，未篡改；本报告说明它是由当前独立评审聊天重新执行，不能拿工具的开发用语代替参与关系判断。

### NFR-1：实际内容与身份矩阵

后端每种身份先有两条真实登记及第三人合法读取，逐行核对P07/P08联系，使用两成员平台账号/课题组/邮箱及具体预计标记查漏。无权API同时要求正确401/403、无data、无共享标记；HTML外壳也查标记。浏览器先实际展示正向两行，再按每个身份打开P06/P07/P08并检查拒绝页和直接请求，旧Cookie与重申身份由真实业务形成；不是空库或只隐藏按钮。

| 身份 | API预期/实际 | 每身份覆盖 | 共享登记/课题组/邮箱 |
| --- | --- | --- | --- |
| 未登录 | 401/401 | 三页面、7 GET、2 POST/错误入口 | 每项0/0/0 |
| 已登录none | 403/403 | 同上 | 每项0/0/0 |
| 已登录pending | 403/403 | 同上 | 每项0/0/0 |
| 已登录rejected | 403/403 | 同上 | 每项0/0/0 |
| 撤销后原Cookie | 403/403 | 同上 | 每项0/0/0 |
| 原账号重申pending | 403/403 | 同上 | 每项0/0/0 |
| 原账号重申rejected | 403/403 | 同上 | 每项0/0/0 |
| 密码重置后的旧登录 | 401/401 | 同上 | 每项0/0/0 |

7 GET包含清单、目标详情、本人读取、平台账号查找、未知服务器和伪造active/role/account_id的错误请求；2 POST是现有/未知目标创建伪造身份。后端96项包含24次页面外壳读取及72次API；每个Edge模式96项包含24次实际页面拒绝及72次API，不把它们相加为新的身份规模。本人申请不混入共享资料；此前合法保存的信息不在追回承诺内。

[逐项后端记录](nfr1-independent.json)、[demo实际页面/API及正向数据](runtime-01/demo/edge/result.json)、[development对应证据](runtime-01/development/edge/result.json)。审阅源码及这些断言后，当前未发现未授权共享内容，不据测试数量推断全系统零风险。

### 快照与NFR-2分别核对

[10组独立读写记录](snapshots-independent.json)和[时序复算](snapshot-order-audit.json)：授权后的首次SELECT早于写COMMIT调用时，读取结束在其后且返回原快照；先提交组的写COMMIT先于首次读SELECT，新快照反映变更或拒绝。测试闸门只控制观测先后，没有生产全局锁；COMMIT trace是调用时刻，不伪称提交完成时刻，最终请求结果与新读另核对。每组读/写连接不同，第三连接也不同，读事务关闭有记录。

[NFR-2本次可读30轮](nfr2-independent.json)：A/B/C各10轮；两个独立会话/CSRF/连接、线程屏障，两请求时间区间重叠，第三连接核对。A一次201/一次409且保留胜者，B两409且原整行保持，C两201且各自归属/内容正确；无BUSY或未知响应计通过。已读原测试断言并复算记录中的连接、时序、状态及落库。完整623项执行过该用例，后因日志编码重跑以取得可读记录；不相加为60轮或拿10组读竞争代替。

## 实际执行与失败保留

所有命令工作目录均为项目根。后端沿公共conftest收集期隔离，临时文件库、真实迁移/外键/CSRF、MockSMTP；本次隔离汇总的个人文件/数据库/网络阻断尝试为空。Edge只使用新建`.analysis/review-isolated-*`副本和独立浏览器配置；运行器读取的随机测试口令仅来自本轮新虚构副本，不是个人凭据。没有运行本人manual工具或更改既有人工作业副本，已有manual-preflight只作材料核对。

| 实际命令（根目录） | 结果/证据 |
| --- | --- |
| `uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s` | exit0，623 passed，253.07s；[原始日志](backend-01.log)。中文编码损坏保留，末尾通过结果及工具退出可核对。 |
| `uv run --frozen python -m pytest backend/tests/test_shared_server_plans.py backend/tests/test_shared_server_plans_continuity.py backend/tests/test_shared_server_plans_snapshots.py backend/tests/test_usage_registrations_concurrency.py -q -s` | exit0，25 passed，18.63s；[日志](backend-focused-02.log)、[完整命令/时刻](backend-focused-02.json)。仅为补可读证据，25项包含在623内。 |
| `npm.cmd --prefix frontend test` | exit0，336 pass/0 fail；[日志](frontend-01.log)。 |
| `npm.cmd --prefix frontend run build` | exit0；[日志](build-01.log)。3构建文件与交付摘要仍相同。 |
| `uv run --frozen python scripts/verify_shared_server_plans_runtime.py --output evidence/reviews/2.3/round-01/runtime-01` | exit0，两模式及各自重启；[总日志](runtime-01.log)、[命令时刻](runtime-01.json)、[结果](runtime-01/results.json)。 |
| `uv run --frozen python scripts/verify_usage_registration_runtime.py --output evidence/reviews/2.3/round-01/prior-2-2-runtime-01` | exit0，2.2原创建/未知核对/失权/恢复及R22-01/02两模式、各自重启；[日志](prior-2-2-runtime-01.log)、[结果](prior-2-2-runtime-01/results.json)。新共享表接入后确有受影响路径，故实际复验。 |
| 本目录`audit_scope.py`、`audit_results.py` | 完成基线/完整差异/摘要和实际矩阵、读写时序、30轮复算；[最终范围](scope-audit-final.json)、[结果汇总](verification-audit.json)。 |

除首条日志直接重定向外，其余命令由本目录[run_check.py](run_check.py)顺序调用、直接保存UTF-8子进程字节，命令/退出码/开始结束时刻见同名JSON。这些时长是工具墙钟，不能折算个人有效分钟。实际环境为Python3.14.5、SQLite3.50.4、Edge158.0.4370.45；当前锁及包/构建与交付一致。最终[版本、索引及报告链接检查](closeout-check.json)核对实际已安装包版本、Node/npm/uv及索引，无缺失链接。

本次没有应用测试失败或产品修复。辅助读取误找路径/Windows通配符失败、首日志编码损坏及辅助打印UnicodeEncodeError详见[工具历史](tool-history.json)。保留首日志，再定向复验，未覆盖失败。开发原frontend-01等失败及后续复测、2.2首评/修复与实验历史原件均不修改。

## 既有D22-01、未执行及后续义务

**D22-01 / medium / defer（沿原ID，不新计缺陷）**：`backend/tests/test_git_checkout.py:49/151`将未来探针固定为`0006_probe.sql`，与现有0006重号，编号解析会拒绝；第51/55行helper会在临时仓库git add/checkout-index。此次仅只读核对源码和与基线相同的字节，没有实际执行该失败或修复。

原六项为：三种autocrlf真实检出现库验证、无保护负对照、输入CRLF归一化/真实内容改变拒绝、未来CRLF迁移升级。**本次全部未执行，不计通过。** 临时仓库暂存仍在本次禁止范围；原2.2无索引clean/smudge补验仅是历史机制证据，本次未重跑，也不替代原六项。2.3无新SQL、迁移/属性/过滤规则/该测试模块字节未变，隔离启动/实际迁移与共享读取通过；因此没有依据把此既有缺口升级为本故事新增运行故障，也没有理由默认关闭。后续在明确允许临时仓库暂存的任务中适配探针并实跑原六项。

真实更新/本人结束/服务器修正、停用共同关闭/启用不恢复、角色任免/降级/交接及E1-R4继续由2.4—2.8和史诗3接续，终态/admin/既有说明fixture不替代真实写操作。E1-R1未结束遗留、E1-R2当前资料/邮箱、E1-R3当前完整共享入口已按当期实际验证；全生命周期/全系统合并NFR结论尚未形成。

R1指南已分5批、每批最多3项，具目录/窗口/角色/动作/预期/停止反馈；R2有指纹/前置/限定启停材料，本次仅因实际编码问题定向补证据，并解释了2.2复验影响；R3新聊天入口、绝对目录、完整基线和回原开发聊天的交接清楚。可确认材料落实，A尚未反馈2.3使用体验；三项效果不提前关闭，留2.4闭环与第二轮回顾。

实验A继续观察至`2026-12-07T19:56:03+08:00`，未结算。本次没有确认1.7/2.1原产品缺陷或实施返工；不造0次最终统计、不改X/Y首评，不把测试/证据工具问题计作原产品返工，个人工时/等待缺测保持空。

## 分流及交接

[机器可读问题记录](findings.json)：0 decision_needed、0 patch、1沿原ID的defer；没有修复产品、修改规则/旧证据/故事状态或暂存提交推送，无远端Git操作。未操作个人库、读取个人凭据、真实发信或联系他人。没有代填A人工结果、明确接受或教师验收。

请将本报告路径及“独立评审通过，0待修；Git六项/D22-01继续保留”带回原2.3开发聊天。该聊天可据同指纹交付和本人指南接续A人工检查，仍需A实际操作与明确接受；本评审不宣告done或授权2.4。

排除影响记录（是核对结论，不凑成缺陷）：撤销被查者不等于查询者失权，代码/真实联动已分开；写COMMIT调用不等于提交完成，闸门/响应/新读共同验证；合法终态/角色fixture不等于未来业务交付；工具元数据和开发自检用语不替代本次独立参与关系；Git债务不因本次其余测试通过而消失。没有尚未证实的产品问题作为待修项。
