# 故事1.2首轮独立评审

**结论：需修改。发现2个独立问题：1项P2、1项P3，均未修复。** 本轮是新的评审聊天，非开发自检；按用户要求顺序执行，不启动子agent，不因技能默认问题下限凑数。故事仍为`review`、执行规格仍为`in-review`；没有人工接受，不计5点完成。

评审日期：2026-11-23，Asia/Shanghai。真实聊天ID见[review-session.json](review-session.json)，与开发聊天不同。首次落盘观测不是会话开始；个人有效投入、等待分钟、准确聊天起止及消息数缺测，保持空缺。

## 发现

### S12-REVIEW-001 · P2 · 登录后的context核实被切回打断后，表单持续禁用

- **准确位置**：`frontend/src/App.vue:12—14`在`state.busy`时直接放弃恢复核实；结合`frontend/src/auth.js:27/34、61、78—81`，挂起使当前`check()`失效，而提交结束只清`busy`，没有补一次核实或退出`checking`。`frontend/src/views/LoginView.vue:38—44`不显示核对按钮且按`checking`禁用表单。
- **前置与触发**：隔离工具真实注册的虚构none/member账号；P01输入正确凭据提交；登录POST已经成功，随后`/api/auth/context`已返回浏览器但暂不交给应用；此时触发切走/切回的pagehide/pageshow（真实标签隐藏/可见亦调用同一挂起/核实路径）；再释放context响应。
- **实际结果**：登录POST仅1次，直接以当前浏览器Cookie读context为HTTP200/no-store；应用却停留`/login`，`busy=false/status=checking`，标识保留、密码为空、整个fieldset禁用、没有“核对当前登录状态”按钮，遮挡类仍在。它不会因该请求结束自行恢复；需另一次焦点、导航或刷新事件。没有观察到资料泄露，但用户无法在这次返回后完成正常登录闭环。
- **原始依据**：`epics.md:1466—1478`（AC-1.2-08切回先核实、有效会话恢复及失败可重试；AC-1.2-09处理中和结果核对）；`technical-contract.md:75`（启动/路由/pageshow/切回/操作前核实）；`EXPERIENCE.md:99—116`的身份核实失败/结果不明状态；PC-08、PC-13。
- **证据**：[模块状态](context-return-module.json)、[Edge实际结果](context-return-retest-01/result.json)、[页面截图](context-return-retest-01/stuck-login.png)、[可复现入口](run_context_return_probe.py)。Edge158.0.4370.33、1280×720 CSS像素/比例1，真实HTTP/Cookie/页面及键盘；延迟响应和生命周期事件是明确控制的模拟，不冒称A人工切换标签验收。
- **为什么既有测试全绿**：`frontend/tests/auth.test.js:87—105`只断言挂起后旧响应不能回填，没有断言提交结束后必须恢复；`scripts/verify_auth_edge.mjs:98—106`延迟的是登录POST响应，它随后会新建context检查，未覆盖“后续context在途才挂起”。本轮符号/调用点搜索与实际测试已核对。此覆盖缺口归同一根因，不另算缺陷。
- **最小修复方向**：在busy期间记录待恢复核实，提交settle后若当前核实已被挂起则发起一次新的context读取，并完成遮挡/状态收口；或采用同样保证终态和可重试的最小调度方案。保留身份代次保护，不接受旧context、不重放密码POST。增加“登录POST成功→context挂起→切走/切回→settle”页面/状态回归，含结果核对分支。**这里只建议，未改应用。**
- **处置**：`patch`，open；无需改变业务规则。PC事件按同一`event_id`分别关联PC-08/PC-13，不能算成两个独立缺陷；未据此认定新的ADR偏离。

### S12-REVIEW-002 · P3 · 默认首页仍称密码登录尚未交付

- **准确位置**：`frontend/src/views/SetupView.vue:26`。
- **前置与触发**：按README启动本次构建的隔离bootstrap应用，打开`/`或`/setup`；无需个人账号或真实邮件。
- **实际结果**：页面一边提供“登录入口”，一边无条件显示“当前仍为初始化准备，密码登录尚未交付。”；本轮P01/P05实际已可登录/退出。访问README开发默认地址的使用者会收到相反的功能可用性提示。
- **原始依据**：故事1.2`epics.md:1409—1413`的P01→P05→P01可运行范围与不伪报功能边界；正式`EXPERIENCE.md:55`要求提示写明实际结果及下一步；本轮执行规格Intent和README首次启动/开发路径。该文件行文本虽来自基线，但本次引入登录后未同步其适用文案，形成了新交付的集成遗漏。
- **证据**：[独立首页结果](home-copy-first/result.json)、[首页截图](home-copy-first/home.png)、[复现入口](run_home_copy_probe.py)。相同工作区的登录实际通过见runtime；不是只比对静态源码推断。
- **影响和最小修复方向**：低严重度，误导初次使用者；直接把这条旧说明改为当前已可办理登录/本人摘要/退出的准确提示即可，继续保留无head及共享/管理未开放说明，不新增业务。**本轮未修改。**
- **处置**：`patch`，open；普通界面文案遗漏，不自动计PC违反或ADR冲突。

## 实际输入与完整性

目录实际为`D:\UserData\Documents\ChatGPT\软件工程项目`，基线及HEAD均为`ff10927b0a1a5063864b91fe88a4106eacad82e3`。实现仍未提交，主索引为空。起始先核对delivery-01的manifest/files/complete.patch及ZIP，再评审源契约和实际代码；没有用普通git diff漏掉未跟踪新增文件。

- 149个输入逐文件SHA-256均与工作区及ZIP快照相同，无起始漂移、无漏纳相关文件；`files.txt`另列当次4个自排除派生输出。
- `complete.patch` SHA-256为`bfed61bb61c557cf21a507780fcb90d8c9428ecc28729a1225b9e1a6f89a2354`；11,362,342字节、169,305物理行。补丁149项：文本45,945新增/44删除，55个二进制项；大部分体积来自截图和旧轮封存，并非同等规模源码。
- 临时目录以真实基线文件应用binary patch，全部149项与ZIP对应：107项原字节相同、42项仅Git文本LF/CRLF差异，其他差异0。这不是源指纹豁免：工作区149项的**原字节**摘要已另外全部匹配。
- 四个developer-input-01旧封存全部作为本次输入；其140个快照输入及旧补丁摘要也通过核对。本次delivery-01四个输出不递归自包含。
- 唯一无关根日志在`excluded_unrelated`，原摘要保持；未复制其内容入评审、未删除或改写。所有保护项与原基线保持：AGENTS、规则主文、.gitattributes、0001/0002、锁及批准规划基线。
- 0001原始SHA-256：`fc28bbd44dded621be394b718b1003d31692d46f5bcfc387059cc77140b2c115`；0002：`4b6932d294801af5faf1491fb0939fba764d492b2d9b6e15d928f63b203f7b1f`。仍按原始字节校验；没有删库、改摘要或放宽SQL LF保护。

见[input-verification.json](input-verification.json)、[delivery-audit.json](delivery-audit.json)及[审计入口](audit_delivery.py)。149项分组覆盖13产品源码、3测试、4验证工具、14文档/度量、38原始日志、19执行证据、54截图、4旧封存；54张输入截图按15个不同摘要核对，见[图索引](input-screenshot-index.json)和[缩略总览](input-screenshot-contact-sheet.png)，另对本轮登录/P05/故障截图实看。历史证据未重写，也未当成本轮通过结论。

## 需求与评审方法

首先完整读取根AGENTS和`_bmad-output/project-context.md`。需求依据重新取自epics故事1.2完整范围/11项AC/前置、E1-R1—R4联合接续、PRD角色/FR-13/相关BR/NFR、A主文AD-1—AD-7、T输入/会话/事务/API、V测试隔离及NFR矩阵、R配置/正常head/bootstrap边界、正式DESIGN/EXPERIENCE。另核对当前sprint-plan/status/preparation、执行规格、README、1.1最终收口及实际注册/迁移/输入/前端代码、课程手册§10/11、decision-log及metrics协议。不是从开发摘要重建AC。

使用已安装bmad-code-review，实际执行customization/config解析，顺序完成上下文、边界路径、验证缺口、AC审计、去重分级与呈报。用户完整委托已经明确范围、只留行动项和review状态；据此覆盖技能的子agent/并行、固定问题下限、重复范围确认、修复菜单和自动状态变化。没有把单一评审者的多个视角说成多个独立评审者。开发报告/self-check均仅作待核对声明；本轮发现没有因开发自检通过而被忽略。

## 逐项检查和本轮执行

| 范围/AC | 实际核对与结果 |
| --- | --- |
| 01双入口 | 真实注册两个虚构账号；邮箱/登录名同稳定ID及none/member，前后账号未变。179项后端及本轮Edge通过；不授资格。 |
| 02规范键/原密码 | 登录名trim/ASCII小写；邮箱仅域IDNA/小写，四种域分隔符及本地部分保留；密码原值scrypt，错误空格/大小写/空值/Unicode数字/超长拒绝。注册规则提取未破坏原回归。 |
| 03错误凭据 | 不存在标识、未完成flow、错误密码、额外身份字段拒绝，无新认证/账号/无权详情。已有身份下的错误登录也不清除或切换原身份，追加实测见request-boundaries。 |
| 04Cookie/CSRF | 清旧session，仅ID/version/必要已见快照及后续CSRF；新旧token不同。缺/错登录/退出CSRF拒绝，旧认证保持；Cookie HttpOnly/Lax/Path=/、非永久、本机Secure=false。 |
| 05当前上下文 | 读事务内按当前ID/version/资格/role/head推导白名单；篡改Cookie/旧版本拒绝；伪造role不起作用；bootstrap共享/管理/head均拒绝。active/admin/head明确为test前置，不是产品授予功能。 |
| 06竞争 | hash在事务外验证；最终BEGIN IMMEDIATE内重读原hash和version，三类受控推进均使旧验证拒绝，新凭据可登录。真实独立连接写入能在哈希暂停时完成；不是找回接口。 |
| 07退出/旧响应 | 当前客户端退出清内容及Cookie，不改账号或auth_version；另一人会话保持；另追加同账号第二独立会话保持。旧context晚到不回填；真实history.back、刷新、深链接拒绝通过。 |
| 08切回/失败 | 常规刷新、pageshow/focus、路由、网络/数据库失败不误报撤销，通过；**登录后context在途再挂起的组合失败，见S12-REVIEW-001，故本项不能整体通过**。 |
| 09处理中/未知 | 常规防重复、清密码、保留标识、登录/退出丢响应后仅context核对且不重放通过；**S12-REVIEW-001存在提交后无可用恢复的状态，不能整体通过**。 |
| 10UI/秘密 | 正式14个在用颜色token一致；9组主要文字/焦点/输入边界对比目标通过；Edge三视口、键盘、字段错误、长邮箱、44px及no-store/storage通过。首页旧文案见S12-REVIEW-002；不把截图当人工接受。 |
| 11独立会话/证据 | 两独立Flask客户端和独立Edge配置真实注册/登录，各见本人；退出不注销他人。版本/CSRF/篡改/受控竞争及本轮失败均可检查；不是用共享Cookie标签页冒充两人。 |

| 本轮命令/附加验证 | 实际结果 | 原始证据 |
| --- | --- | --- |
| `uv run --frozen python -m pytest -v -s` | **179 passed**，0跳过，退出0；含原150项及29项认证，未升级锁 | [backend-first.log](backend-first.log) |
| `npm.cmd --prefix frontend test` | **35 passed**，0失败/跳过，退出0 | [frontend-first.log](frontend-first.log) |
| `npm.cmd --prefix frontend run build` | 构建成功，退出0 | [build-first.log](build-first.log) |
| `uv run --frozen python scripts/verify_auth_runtime.py --output evidence/reviews/1.2/round-01/runtime` | Waitress完整Edge、Vite代理smoke均通过；Edge158.0.4370.33；真实Cookie、两独立配置、实际history.back | [runtime](runtime/runtime-results.json)、[Waitress](runtime/waitress-edge/results.json)、[Vite](runtime/vite-edge/results.json)、[入口日志](auth-runtime-first.log) |
| `uv run --frozen python scripts/verify_registration_runtime.py --output evidence/reviews/1.2/round-01/registration-runtime` | 共用输入/API代次/路由带来注册风险，故执行完整回归：两步/错误码/结果不明/在途切回/重启第三连接均通过 | [结果](registration-runtime/runtime-results.json)、[页面](registration-runtime/edge-results.json)、[日志](registration-runtime-first.log) |
| `verify_request_boundaries.py` | 已认证CSRF拒绝/错误密码/伪造字段不切身份，同账号另一独立会话保留、账号整行不变 | [request-boundaries.json](request-boundaries.json) |
| `run_context_return_probe.py` | 稳定复现S12-REVIEW-001；成功复现工具退出0表示**缺陷被观察到**，不表示产品通过 | [结果](context-return-retest-01/result.json) |
| `run_home_copy_probe.py` | 实际首页复现S12-REVIEW-002 | [结果](home-copy-first/result.json) |

复用开发验证脚本的结果JSON仍含固定`independent_review:false`/“开发自检”或注册脚本旧“1.1未提交”标签，原字节保留。这些标签不是本轮身份或代码状态；执行者/当前工作区/独立结论由本报告、review-session及输入指纹明确绑定，不修改原工具标签假装新编。现有脚本通过的覆盖不能抵消新增时序反例。

## 失败历史、分级和未纳入问题

1. 开发原两次失败原样保留并核对：28通过/1夹具注册路由过晚→29通过；178通过/1误期GET登录405（原兜底为404）→179通过。属于开发测试工具问题，不是本轮产品缺陷，不重复记独立评审事件。
2. 本轮首次指纹打印遇GBK无法编码无关文件名；UTF-8只读重跑通过，未更改输入。初次输出只在工具记录中，不伪造原日志；review-session记明经过。
3. 本轮新增context复现runner首次项目根少算一级，导入verify_runtime失败；[失败日志](context-return-first.log)和[首次源码](context-return-runner-first-source.txt)保留，修正**评审工具**根路径后用另一新目录复现成功。不是产品修复，也未覆盖失败或产品代码。

边界/去重：签名Cookie被用户另行复制后的撤销不是本故事服务端逐设备登出，不加会话表；未来D-056三类完整小窗口、1.8换邮箱、1.9真实找回竞争、1.6真实撤销和3.x任免/交接依原故事接续，当前未实现不列为1.2缺陷；active/admin/head和hash/version夹具为AC明确允许。没有以缺少未来业务/隐藏导航/数据库无共享数据宣称完整NFR-1通过。

无P0/P1；2项成立，0项需新业务决定，0项延期，0项不成立候选。均仅作为后续修复任务；未自动修复。适用PC事件2个计数（同一P2事件分别PC-08/PC-13），ADR偏离0；普通缺陷数仍2，不与PC计数相加。没有新增规则正文或用户技术否决。

## 状态、记录与后续义务

本轮只增加评审证据、执行规格的评审行动项及decision-log/metrics记录。起始封存不倒改；因本轮追加文档产生的指纹变化将在final-checks明确列出，不伪称原149项仍全无变化。源码、测试、原开发证据、0001/0002、锁、SQL属性和规则主文保持原样。

1.1仍done、1.2仍review/规格in-review、T-02未开始、1.7/2.1冻结。未暂存/提交/推送，未进入下一故事。两个问题等待后续明确修复委托及复验；A仍需实际检查并明确接受，评审/自动Edge不能代填人工验收。

完整NFR-1需未来真实共享数据及有效成员正向对照/全身份矩阵；NFR-2不适用。E1-R1—R4及1.6/1.8/1.9/3.x真实业务链、三类D-056提醒、正常head引导/恢复等继续沿原epics接续。本轮无真实邮件、无个人数据库操作、无生产账号/万能账号或head保护绕过。

### Rejected

无已形成后被否定的问题；上方范围澄清不虚构为“发现后否决”。
