# 故事2.8规则、基线与实施计划

日期：2026-12-03，北京时间。当前为规格检查点前的调查与规划，尚未实现、测试或人工验收。规格为draft；原生2.8仍backlog。已接受16条120点，剩4条42点；本故事8点，本轮只处理2.8。

## 规则和基线

已完整读取根AGENTS.md、_bmad-output/project-context.md；依来源核对正式epics.md故事2.8全文（15项AC）、PRD角色/相关FR/BR/NFR、M2、架构职责/不变量及AD、technical-contract全文、verification-plan全文、local-runbook全文、DESIGN/EXPERIENCE全文，以及课程手册§10/11。已读第二轮sprint-2-plan-v1.1.md、首轮retrospective的R1—R3、sprint-status、epic-2-context及前一done规格2.7、2.7首评报告和实际锁等待补查。缓存史诗上下文晚于全部planning文件，格式有效；依本次用户明确要求仍回读原契约，不以缓存代替。

正式故事：[epics.md故事2.8](../../../_bmad-output/planning-artifacts/epics.md#故事28核实后重新启用原服务器并保持旧登记结束)。技术契约：[T](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md)；测试：[V](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md)；恢复：[R§5](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/local-runbook.md#5-日常数据与故障)。D-052、D-061、D-075、D-109及D-119分别明确原对象启用、普通确认、短事务、正式故事及8点规模；D-210确认前序2.7接受。不沿用规划文档历史的“未实现”作为当前前置状态。

工作目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。
完整HEAD：`f0019481dfc9ce5ebce3a5e920138982357058c4`。
标题：`feat: disable server and atomically close open registrations`。
分支：`main`；本地origin/main同指向。未联网刷新远端，不把本地引用当在线上传核验。
初始无已跟踪变动或暂存变动；未跟踪内容仅以下用户已允许保留并排除项：

- `evidence/acceptance/2.7/backend-target-01.log`
- `evidence/reviews/2.4/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-02/empty-npm-config/cache/`

未读取上述日志正文，未搬移/删除/复制它们。基线、完整初始状态、Git索引及受保护文件摘要见[baseline.json](baseline.json)。这些既有项有本次明确授权，不重复请求处理决定；课程允许main连续小提交，但本轮不执行任何暂存/提交/推送。

技能已按SKILL.md仅渲染一次，得到`_bmad/render/bmad-build/project-ad7df2caedf3/dbd125340f1603a1697d/workflow.md`；依次读取step-01及step-02，使用dispatch完整规格，当前等待CHECKPOINT 1。遵从用户顺序无子agent，后续开发自检不得冒充新聊天独立评审；不执行默认自动done。

## 实施顺序与具体范围

1. 后端：在`backend/app/api/servers.py`接入`POST /api/management/servers/<server_id>/enable`；service在唯一BEGIN IMMEDIATE后依次核当前management/会话、原ID、白名单及正整数expected_version。已enabled返回ALREADY_ENABLED且不写；否则核当前version，data只更新原行enabled=1、version+1、updated_at=服务端now。成功码SERVER_ENABLED，结果仅序列化原server。复用已有管理GET按原ID核对，不增事件历史或登记恢复入口。
2. 前端：新增`frontend/src/server-enabling.js`并接入P11；复用普通dialog、状态反馈、身份核实、目标/操作代次和焦点保护。确认列完整名称、现实核实职责、允许有效成员新登记、旧终态不恢复及实验本人另行处理；取消/Escape不发POST。目标/版本/身份未核实时禁写。明确拒绝和结果未知分开，未知仅GET核对当前事实、不自动重放、不替旧确认换新版本。核验不同管理模型之间的版本合并，防旧停用/修正/共享响应倒退、旧确认继续有效或晚收尾夺焦点。
3. 测试与运行：新增本故事后端/前端测试及两模式runtime/Edge；真实API/CLI建立虚构业务，独立连接竞争及第三连接逐字段核对。补全旧终态/新登记/身份维护及完整库备份恢复，完成后再形成逐AC报告、失败历史、人工预检/指南和新聊天评审材料，状态只到review。

现有`servers.name`去首尾空白、BINARY UNIQUE承担技术契约逻辑name_key的精确唯一，不另加列或修改0001—0008。`registrations`及部分唯一已完整具备；启用事务不得调用登记写入。复用database.transaction、require_scope、target/read/serialize；参考前序脚本的隔离机制与业务设施，不复制2.7证据到本故事冒充新结果。

## 正式15项AC验证计划

以下均为计划，尚无通过结论。完整断言以上游正式故事为准。

| AC | 前置、操作和预期 | 计划证据 |
| --- | --- | --- |
| 01 | 当前admin/head，真实停用S及当前版本；打开统一弹窗核完整目标/核实责任/影响，取消/关闭零POST，确认只原ID；目标未加载/失败/切换不误交 | 前端模型、两模式Edge键盘/请求计数 |
| 02 | S停用、T和其他身份/登记对照；启用只改S的enabled/version/updated_at一次，ID/名称/说明/数量与其他对象不变，GET无写 | API、完整业务快照前后逐字段 |
| 03 | 真实self和server_disabled，含已更新及撤销遗留；启用后旧条所有字段不改、不复制，当前计划为空；本人原ID核对仍原原因 | 真实停用/本人结束业务、第三连接、P07/原ID GET |
| 04 | 启用后active本人新N为不同ID；旧R更新拒绝/结束只现状不伤N；本人重复不覆盖，另一有效成员同台成功 | API新旧ID及逐字段、Edge新登记/共享 |
| 05 | 有真实共享登记/组别/邮箱，active及管理正向；匿名、none/pending/rejected、revoked/重申未通过、member、重置旧登录分别直请求；缺错CSRF/伪造恢复字段拒绝 | NFR-1新启用/管理GET及启用后共享/登记矩阵，零泄露/零本次写入/no-store |
| 06 | 两独立管理请求共文件库重叠启用；最多一次变化，后到/合法旧版本目标态只ALREADY_ENABLED；初始已启用均只现状，忙碌单列 | 独立客户端/连接/屏障/取锁轨迹及第三连接 |
| 07 | 真实停用→启用→新登记→再停用；第一次旧停用在启用后409，旧启用在再停用后409；当前版本明确确认才新变更，每次只关当时未结束 | 实际API生命周期，原self/管理关闭字段保持 |
| 08 | 同版真实修正/启用两种提交先后，后到实际变更409；刷新手动再执行，原资料/ID/终态及名称唯一保持 | 双独立管理连接、第三连接、P06/P07正确当前值 |
| 09 | 停用S、创建与启用重叠两序：创建先拒绝无条；启用先则创建N成功；当前版本再停用只关闭N，不自动重发被拒创建 | 真实请求重叠、事务轨迹、第三连接及他台对照 |
| 10 | 真正等待SQLite BEGIN写锁期间先失管理权/登录版本失效，取锁后拒绝；反序合法启用后变化不追溯停用 | 真实锁持有/等待轨迹及完整快照；角色仅隔离fixture，密码重置用真实1.9 API |
| 11 | 改enabled/version/time后、COMMIT前注入故障；全部回滚；锁超时503，连接ROLLBACK/close，不假成功/冲突 | 故障注入、忙碌、连接释放和第三连接 |
| 12 | 启用后旧self/管理关闭及新未结束N；真实撤销→重申待审→拒绝→补正→再审、关联核对、Mock换邮箱/找回；三类记录整行保持、当前资料正确、旧Cookie失效 | 原有真实API及同库重启，不用fixture冒充成员业务 |
| 13 | 读取失败/加载、已提交但丢响应、GET/POST悬挂、S→T→S、旧成功/失败晚到及身份失败；先原ID GET核当前事实，不重放、倒退/串台/复活 | 前端时序矩阵、两模式Edge拦截及落库对照 |
| 14 | 实际稳定Edge版本、1280×720 CSS/100%、1440参考及900/640窄窗；Tab/Escape/取消/确认、长文转义、背景隔离、当前操作与后续用户焦点保护 | 实际DOM/键盘/截图/no-store/无敏感持久存储；AI操作不等于A人工 |
| 15 | 两模式完整停用→取消→启用原S→新登记/共享→旧请求/重复→必要再次停用及重启；SQLite backup先备份现状，恢复另路径并启动验证 | 完整库全表比较、schema/校验/外键/关系/部分唯一/唯一head、原ID/终态及恢复副本业务拒绝/正向；原库不覆盖 |

## 备份恢复的执行边界

仅使用`.analysis/review-isolated-*`明确虚构库；记录源路径、backup路径、恢复路径及实际连接/关闭时序。SQLite backup输出单独文件，不复制写入中半文件；恢复前另备份源当前状态。恢复目标先不存在，保持原库及备份；恢复后用目标DATABASE_PATH在正常模式启动校验，并用原虚构账号读取/验证关系、三类登记、重复/新登记规则。比较全库数据（含账号/申请/profile/head/服务器/登记及schema迁移），不在公开报告输出密码哈希、验证码摘要/能力或虚构配置秘密；可用摘要和无敏感字段快照留证。

这是R§5已有完整业务恢复验收，不开发产品恢复页或个人库维护流程。不宣称AutoDL真实核实/资源已恢复、空闲或实验已运行。

## 实施后拟执行的命令与影响范围

工作目录均为项目根，以下为计划，当前未执行。实际运行需保留包装记录、独立空npm配置/缓存和应用环境清理，不读取个人npm/应用凭据。

```powershell
uv run --frozen python -m pytest backend/tests/test_server_enabling.py backend/tests/test_server_enabling_concurrency.py backend/tests/test_server_enabling_continuity.py -v -s
uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -v -s
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_server_enabling_runtime.py --output evidence/acceptance/2.8/runtime-01
```

先针对性，再适用全套和实际Edge。重跑共享管理模块/前端P11的修正、停用以及P07创建/更新/结束相关用例；源码同字节且无新疑虑的完整旧故事证据可引用指纹，不机械重复全部旧脚本。NFR-2三类各十轮正式标准保持；本故事并发不代替其30轮。如适用全套包含原用例则报告当次实际结果，否则明确同版本引用。

Git原六项继续未执行，不计通过；涉及临时仓库git add/checkout-index且D22-01固定0006_probe与当前迁移重号仍open，不据摘要或旧无索引探针称已验证。历史旧迁移用例是否适用按实际当前收集/运行判定，不照搬前序失败时的排除。故障/产品失败/测试或工具错误均保留原轮日志，修复后新轮重测；首次调查误读两个迁移猜测路径，已用rg核对正确0007_server_initial_state/0008_usage_registrations，不据缺失路径推定缺失能力。

## R1—R3与交接

R1：每批最多3项，标明绝对目录、终端/浏览器窗口、虚构账号角色、完整命令/点击、预期和不符反馈位置。R2：发人工步骤前实际核对本故事源码/构建/环境指纹、角色前置及限定启停；补查说明改动影响、为何复验及复用的同版本证据。R3：交付给出同一项目目录的新空白独立评审聊天提示、参与关系、准确读取入口及完成后返回本开发聊天的位置，不重做实验A双目录。

交付包括真实基线、全部源码差异、新增全文及原字节SHA-256，构建/锁/规则/迁移/索引指纹；不复制旧故事材料，不生成ZIP或递归封存。逐AC技术证据、适用/排除/未执行及人工操作分开。最终规格in-review/原生review，人工结果及独立评审留空，不标done、不自动关闭史诗2，不开始3.1。

O26-01仍open/root-cause-unknown；若复现，记录context错误/request_id及身份/焦点时序，不能把本轮可控通过称根因已解。Git六项/D22-01、史诗3真实任免/交接/E1-R4、全系统与外部价值/课程验收继续追踪。R1—R3仍in-progress；实验A观察至2026-12-07T19:56:03+08:00，不提前结算。个人工时/等待及缺失消息时间不补造。
