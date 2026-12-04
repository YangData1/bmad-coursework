# 故事3.2独立代码评审：需修改

2026-12-04，北京时间。本轮为未参与本故事开发、修复和开发自检的新评审聊天，使用已安装的 `bmad-code-review`，顺序执行、未启动子agent。**确认1项新增产品问题：R32-01，P2 / medium / patch / open。暂不建议进入本人接受。** 本轮只评审和记录，未修复产品、改故事状态或代填人工验收。

独立执行的原有自动验证全部通过：后端最终适用全套999项、前端572项、构建、两模式各16组降级Edge矩阵及各自重启、34组任命焦点回归，以及密码重置两模式/重启。新增模型和实际DOM探针另在两模式复现旧ack阻塞新操作。原测试通过不能抵消该发现；探针退出0表示复现成功，不能计作产品契约通过。

## R32-01：旧提醒ack悬挂，阻塞新核实后的提醒确认与成员继续

- **位置：** `frontend/src/auth.js:117`，相关136、138、156行；消费方 `frontend/src/views/LoginView.vue:30` 的 `continueOwn`，以及同一文件的 `closeNotice`。
- **真实触发：** M用原成员会话登录；H经正式接口任命→降级；M看到第一份降级提醒并点击继续。仅延迟该ack的传输响应，服务端已处理，页面Promise仍未结束。H正式再任命→再降级，M切回重新核实，第二份提醒已可见，当前成员登录仍有效。此时点击第二份提醒的“以普通成员身份继续”。
- **实际结果：** 新确认没有发送POST，页面仍为 `/login`，模态提醒保持打开，按钮可点击却没有进展。两个模式均观测 `posts=1, dialog=true, button_enabled=true`；释放旧响应后，再点击新提醒才变成 `posts=2` 并进入 `/servers`。
- **根因：** `acknowledging`是跨操作的单一布尔量，旧请求第136行置true，只能在该Promise的finally释放。新 `check` / `suspend` 虽已更换operation并核实新快照，却不解除旧标记；第117行因此挡住当前合法操作。`api.js`的fetch也没有会在这里释放标记的应用超时。新提醒关闭入口同样调用此方法；本轮实际DOM直接复现的是继续按钮。
- **影响：** AC-3.2-06的免密码继续、AC-15的旧操作隔离/失败恢复及AC-16的提醒可操作性不完整，AC-14跨周期提醒需补此恢复边界。UE State/Interaction及PC-08/13要求的恢复路径也受影响。没有观察到越权或数据库破坏，但有效成员被旧请求困在模态窗口；整页重载是额外绕行，不能把它当既有重试路径已满足。
- **证据：** [模型观察](notice-pending-model-01.log)、[demo实际结果](notice-pending-edge-01/demo/results.json)、[development实际结果](notice-pending-edge-01/development/results.json)、[demo截图](notice-pending-edge-01/demo/own/new-notice-blocked.png)、[development截图](notice-pending-edge-01/development/own/new-notice-blocked.png)。全部使用全新虚构库、真实任命/降级API和独立浏览器会话；没有SQL角色fixture或个人库。脚本为本目录 `notice-pending-probe.mjs`、`notice-pending-edge.mjs`、`notice-pending-runtime.py`。
- **现有验证为什么没发现：** 已读取 `frontend/tests/auth-notice-snapshot.test.js` 和 `scripts/verify_administration_demotion_edge.mjs` 的旧ack场景，并搜索全部前端测试及scripts中的 `acknowledge` / `notices/ack` / `noticeSnapshot` 引用。现有用例在新context后先释放旧响应，再测试新提醒；它们能防晚响应吞事件/抢焦点，但不验证旧Promise仍悬挂时新操作能否完成。因此不另拆一项“测试缺口”凑数，作为同一根因的验证遗漏记录。
- **交回要求：** 由原开发聊天处理旧ack在途状态与当前身份/提醒操作的生命周期，使新核实后的合法操作不依赖旧Promise结束；保留同次防重复、所见签名快照、旧响应/旧finally隔离和焦点保护，不自动重放旧ack或任免POST。补模型和真实DOM用例，在旧请求仍悬挂时即验证新提醒确认/关闭与成员继续，再让旧请求晚成功/晚失败，核对不污染或解除新操作状态、不抢焦点。修后回本评审聊天独立复验。本轮未修复或关闭。

完整结构化问题清单见 [findings.json](findings.json)。0项decision-needed，1项新增patch；既有D22-01继续defer/open，O26-01继续观察，不新增重复编号。

## 真实基线、完整差异与指纹

项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。当前HEAD、分支和提交标题均与请求一致：`323820e704002d5b372215d0295cd0c61606a21c` / `main` / `feat: appoint active members as administrators`。3.2为该基线上的未提交工作区；暂存差异为空，未联网核验远端服务。

已独立从Git基线和当前跟踪/未跟踪文件重建差异，包含新增文件全文，并逐一核对开发交付的 `source.patch` / `documents.patch`，文本完全一致。22份源码变更，其中10份新增；另5份文档变更，合计27份。完整差异1643行，增加1193、删除61。源码范围包括后端API/data/service/auth、三份新增后端测试、前端模型/三份Vue页面/相关测试和全部新增/修改验证、人工准备及封存脚本；并非只看开发摘要。

实际核对：297份源码、3份构建、27份变更、410份开发证据、15份保护文件及17份既有排除文件，大小/SHA-256均匹配；开发证据目录除自指纹清单本身外无漏列文件。根AGENTS、规则主文、0001—0008迁移、依赖锁及冻结意图均保持。Git索引SHA-256始终为 `d4ac459df101a3643aa1b6964df42234109727f66fb314059a39c86779315564`。

证据：[初步范围核对](scope-audit.json)、[结束时范围核对](final-scope-audit.json)。其中含完整变更路径、重建的临时完整diff位置和各组核验计数。构建重新执行后3份产物仍与送审原字节相同；所有产品/交付文档及开发证据保持原字节。本轮新增内容仅在本 `round-01` 评审目录，运行配置、npm缓存及临时虚构副本在忽略的 `.analysis` 下；既有四组日志/缓存继续排除且保持，不删除失败。

## 实际来源与契约核对

按用户指定顺序完整读取根 `AGENTS.md`、`_bmad-output/project-context.md`，再读 `evidence/acceptance/3.2/independent-review-request.md`。随后读取：

1. 正式 `_bmad-output/planning-artifacts/epics.md` 故事3.2全部17项AC、数据边界、实现/完成约束，及3.1任命契约和注明D-112的批准后细化；原 `decision-log.md` D-112。
2. 完整 `spec-3-2-demote-administrator.md`、冻结块批准记录、`epic-3-context.md`、`sprint-2-plan-v1.1.md`、首轮回顾R1—R3、当前sprint状态和进展、3.1原评审R31-01及round-02独立关闭依据。
3. PRD角色表、FR-1/8/13/14/15、登记/维护相关需求、BR-21—25/31及NFR-1/2；原账号重申修订。架构AD-1—6，technical-contract的数据/授权/提醒/事务/接口，verification-plan和local-runbook相关合同。
4. 正式DESIGN tokens/组件、EXPERIENCE的P01/P06/P09/P12、身份状态、确认/取消、失败/未知、键盘焦点和F7；开发report、before-state、manifest、matrix-audit、verification-summary和failure-history以及原日志/命令记录。

D-112没有被简化为只比active/admin：后端取BEGIN IMMEDIATE后先验证操作者当前auth_version/active/head，再验证head版本和原目标ID/资格/角色/非head及revocation_seq/demotion_seq。两个序号职责保持：实际降级只增加demotion_seq，撤销才增加revocation_seq，任命不增加计数或head.version。前端提交五字段原快照，冲突后要求重新核对和明确确认，不自动套新快照重放。实际角色周期与资格撤销/再获批测试支持这一点；未来真实交接归属周期尚未执行。

## 逐AC判断

“已验证”仅指本轮技术检查列出的适用断言，不代表A人工验收、故事接受或全系统最终完成。

| AC | 本轮判断及主要证据 |
| --- | --- |
| 01 | 目标原ID/完整账号平台关联/前后角色/保留影响、取消无POST、确认原目标：代码、模型和两模式实际DOM支持。 |
| 02 | 后端全表快照及Edge第三连接只允许原角色和demotion_seq+1；资格、登录版本、密码/资料/申请/head/登记不变。 |
| 03 | head本人、普通成员、无资格/缺失目标、旧head版本及两序号拒绝；409/404零写、唯一head保护支持。 |
| 04 | 11类当前身份、真实共享正向、角色读取/降级、伪造/CSRF/额外字段；无权零详情，active成员共享仍许可。 |
| 05 | 真实任命→降级后原Cookie七类管理写入及管理读取拒绝，独立核对业务零写；交接未交付路由只404，不算3.3授权通过。 |
| 06 | 通常旧管理内容/导航清理→P01→免密码P06通过；旧ack仍悬挂时新提醒不能继续，R32-01，不能完整通过。 |
| 07 | 原未结束/self/server_disabled三类记录保持；降级原会话实际更新/结束/新建、共享读取和他人记录拒绝通过。 |
| 08 | 同/不同目标、两先后共4组独立请求/连接重叠，事务轨迹及第三连接核对支持一次事件/不同目标分别成功。 |
| 09 | 七类管理写入各两序共14组：合法先提交保留，降级先提交则等待写入锁后403零写；停用及共同关闭不半保存。 |
| 10 | 本人创建/更新/结束各两序共6组，active/member仍按原唯一/版本/原ID规则成功；角色最终member。 |
| 11 | 正式任命admin不可直接撤销→降级→另行撤销→重申/拒绝/补正/获批仅member，原归属/终态保持。 |
| 12 | 真实关联/Mock换邮箱/找回维护、原ID及登记保持；只有改密废旧登录，撤销另走资格分支。受影响密码重置两模式/重启另复验。 |
| 13 | 两阶段故障共同回滚、独立持锁503、修后合法重试，连接关闭及唯一外层提交支持。 |
| 14 | 真实角色/资格周期旧任免409、旧ack只确认所见、再任admin不误报member通过；新增周期中提醒恢复缺口R32-01需补验。 |
| 15 | P12悬挂/丢响应按原ID核对、切目标、晚GET/POST成功失败、失权清理和不抢焦点通过；提醒ack悬挂仍阻塞新操作，R32-01，不能完整通过。 |
| 16 | 实际稳定Edge的长文本、1280/1440/900/640宽度、Tab循环/Escape/取消、安全焦点及no-store白名单有证据；新提醒按钮无进展违反可操作性，R32-01。 |
| 17 | 两模式正常完整流程/各自重启、原会话成员操作和持久化通过；结合R32-01不能认定全部17AC满足。真实交接/完整F7及最终全系统仍待后续。 |

并发证据并非顺序循环：已读共享文件库、两个客户端/线程/连接、Barrier、实际BEGIN重叠、commit/rollback和第三连接helper。20组写入两序含真实锁等待；另4个等待角色/登录周期用例在进入事务前显式挂起，再通过真实API改变状态后放行，用于补旧快照拒绝，不把它们单独冒称另一组真实锁竞争。

## 本轮实际执行与版本

所有验证从项目根运行，使用本目录 `run_check.py` 清除外部应用/SMTP配置，npm使用空user/global配置和独立缓存。8次验证命令按顺序执行，无并行验证进程；每项同名 `*-command.json` 保存完整命令、cwd、起止工具时刻、退出码和运行前源码指纹，均退出0。工具墙钟不是A工时。

| 实际执行 | 结果 | 证据 |
| --- | --- | --- |
| `python -m pytest backend/tests --ignore=backend/tests/test_git_checkout.py -q` | 最终适用999项一次全套实际通过，881.78秒；Git原六项未执行。含NFR-2三类各10轮，不以角色竞争替代。 | backend-all-01.log / backend-all-01-command.json |
| `npm --prefix frontend test` | 572通过、0失败/跳过。 | frontend-all-01.log |
| `npm --prefix frontend run build` | 构建成功，产物与送审指纹一致。 | build-01.log、final-scope-audit.json |
| `verify_administration_demotion_runtime.py --output 本轮/runtime-01` | demo/development各16组、各自同库重启均通过；真实任命/降级、原Cookie、本人写入、第三连接及实际DOM。 | runtime-01/results.json及两模式edge结果 |
| 新模型探针 | 成功复现R32-01；不是增加一项产品通过。 | notice-pending-model-01.log |
| 新实际DOM探针 | 两模式均复现R32-01，释放旧响应后可恢复。 | notice-pending-edge-01/{demo,development}/results.json |
| `verify_administration_focus_runtime.py --output 本轮/focus-regression-01` | 原R31-01的34组焦点矩阵通过，未重开或覆盖旧问题/证据。 | focus-regression-01/results.json |
| `verify_password_reset_runtime.py --output 本轮/password-reset-regression-01` | 两模式、两个旧登录/正式撤销/换邮箱/不明结果及重启通过，真实邮件0。 | password-reset-regression-01/results.json |

版本：Python3.14.5、SQLite3.50.4、pytest9.2.0、Flask3.1.3、Flask-WTF1.3.0、Werkzeug3.1.8、Waitress3.0.2、Node24.16.0、npm11.13.0、Vite8.3.8；实际Windows稳定Edge为 `Edg/158.0.4370.45`。Edge以headless原生CDP驱动真实Vue/DOM，1280×720 CSS/100%、1440和900/640宽度；不是本人交互或静态截图代替操作。汇总见 [verification.json](verification.json)、[versions.json](versions.json)。

## 开发995、最终64与去重999的实际关系

核对原日志、命令、最终收集nodeid及执行开始指纹，结论见 [count-audit.json](count-audit.json)：

- 开发 `backend-all-01.log` 是当时的995项一次全套实际执行；随后3份专项测试有增强，后端产品字节保持。
- 开发 `backend-final-03.log` 是最终64项降级专项，覆盖原60项并增加4项：等待操作者改密、目标角色周期、目标撤销三参数，以及等待中的旧任命跨真实任命/降级周期。
- `backend-collect-final.log` 只是999项收集，没有执行测试正文。去重算式为 `995 + (64 - 60) = 999`；64不是全新64，不能算1059，也不能说开发后来跑了一次999全套。
- 本轮独立的 `backend-all-01.log` 则确实运行最终999项一次全套，单独列出，不能倒写开发历史。没有为增加数字另重跑64专项。
- 原开发NFR-2日志逐条核对为A/B/C各10轮，均有同文件库、独立连接轨迹/第三连接及passed。开发版本差异另见 [development-version-audit.json](development-version-audit.json)：部分前端/脚本继续补改，不能把所有早期成功都称最终源码；本轮已按最终指纹重跑前端、构建及相关运行。

开发首轮32项setup error、571通过/1失败的焦点探针、临时缺探针的571成功、日期输入/异步等待和汇总工具失败均保留，不回写通过。评审工具自身的诊断及更正见 [tool-failures.md](tool-failures.md)。

## 未执行、既有风险与后续义务

1. **Git六项未执行，D22-01仍medium/defer/open。** 已读 `backend/tests/test_git_checkout.py`，其helper确实执行临时仓库的git add/checkout-index，受本次禁止。固定 `0006_probe.sql` 与当前0006—0008链重号仍存在，未修。源文件/索引摘要相等不证明真实检出后的原库启动/迁移可用；六项及未来迁移探针门禁不能默认放行，需在另行明确允许相应隔离Git操作的任务中适配并实测。本轮无新增迁移、无新增其他测试排除。
2. **O26-01仍open/root-cause-unknown。** 已读历史独立评审对原context失败证据不足的记录。受控失败恢复和本轮成功均不能解释旧间歇异常，仍有未量化的核实失败/草稿清理可用性风险；重现时继续捕获context网络/HTTP/解析、request_id和窗口生命周期时间线，不记录凭据、不自动重放业务写入。它与本轮确定性复现的R32-01分开，不自动关闭。
3. **真实交接未执行。** 3.3的原唯一head交接、归属版本/回任周期、真实交接后的旧head等待请求、交接两序/故障回滚、双方登记及导航/第四种提醒边界仍待3.3；E1-R4交接余段、完整F7、最终全系统FR/NFR/交付复现与运行维护义务继续。本轮当前head不变的检查不替代交接。
4. **人工未执行。** A本人仍0/15、接受空；未启动或重准备既有人工副本，未读其口令或操作个人库/配置/凭据，真实SMTP/收信、真实管理员参与、外部价值和AutoDL均未执行。技术Edge不代填本人结果，故事保持review/规格in-review，3.3仍backlog，累计接受18条136点不变。
5. **R1—R3继续。** 已核对三项一批指南、版本前置/补查范围和新聊天返回原开发聊天约定；本人效果、满意度和零重做未证实，不自动关闭。修后需由原开发聊天按R2核对最终版本/构建和新前置，再安排每批最多三项；本轮不先行发人工验收步骤。
6. **实验A继续原观察。** 截止北京时间2026-12-07 19:56:03，不提前结算、不重做X/Y、不补缺测工时/等待/准确消息时刻，不把本轮结果自动折算返工数。

## 技能执行与交回

已执行已安装技能的配置解析、上下文/真实差异收集、边界与缺失项追踪、验证缺口、AC核对、triage和持久化报告；四个视角均由同一评审者顺序处理，不称多个独立agent或上下文盲审。用户明确的“不启子agent、不凑数、只评审记录、不修复、不标done、不开始3.3”覆盖技能默认并行/最低问题数、修复选择和状态更新步骤。未改送审规格或原deferred文件，问题保存在本评审目录；无需重复询问已确定的处理方式。解析的 `workflow.on_complete` 为空。

已核对后排除的疑虑：任命/降级会修改auth_version或登记（字段白名单/全表快照否定）；旧目标快照跨角色/资格周期仍可生效（D-112及真实周期409否定）；原member Cookie能继续管理（当前授权及七类请求零写否定）；P12旧finally解除新目标busy或抢焦点（模型和实际DOM矩阵否定）。不把这些已否定疑虑当新增问题，也不把R32-01的模型/两模式复现拆成多个缺陷。

请回本故事原开发聊天处理R32-01，修后返回本评审聊天独立复验。摘要见 [handoff.md](handoff.md)。本报告不授权或执行产品修复、人工接受、状态收口、Git暂存/提交/推送或3.3开工。
