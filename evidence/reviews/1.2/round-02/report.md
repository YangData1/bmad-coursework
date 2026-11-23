# 故事1.2 · fix-001独立复验

**复验结论：通过，关闭S12-REVIEW-001（P2）和S12-REVIEW-002（P3）。本次修复及相关回归范围内未发现新问题。** 首轮结论仍为“需修改”，原报告、findings和全部失败/复现证据保持原字节；本轮通过不改成首轮通过。

日期：2026-11-23，Asia/Shanghai。本轮仍在首轮评审聊天内，真实会话ID与首轮相同，见[review-session.json](review-session.json)；不新增一个不同聊天，不把开发自检当独立复验。顺序执行，无子agent。故事仍`review`、规格仍`in-review`，A人工验收/明确接受未发生，不计5点完成。

## 输入、边界与原始依据

实际项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。当前宿主工作目录虽已切换，本轮所有命令均显式指定该项目目录。HEAD和故事基线仍为`ff10927b0a1a5063864b91fe88a4106eacad82e3`；实现与修复均未提交，主索引为空。

本轮重新完整读取根AGENTS、项目规则主文和bmad-code-review；读取最新fix-001/report、recheck-request、delivery-02、before-sources/source-changes、原首轮报告和复现/问题记录；按来源回查epics故事1.2完整范围/11项AC（重点07—10）、T§3.2、正式UE的身份核实/结果不明/键盘规则、PC-08/13、执行规格/当前状态、metrics协议。原首轮的需求加载和全故事审计保留，本轮聚焦修复及可能受影响的调用路径，不宣称重新完成未来业务或全系统NFR验收。

- 最新输入是`fix-001/delivery-02/`，不是旧delivery或仅fix-only.patch。**347个输入原字节SHA-256、files清单、ZIP快照及补丁摘要均匹配当前工作区，无起始漂移、无遗漏相关未跟踪文件。** 四个当次派生输出按其说明自排除，旧封存/首轮/修复历史仍纳入。
- 最新完整补丁202,088,703字节，SHA-256为`3ef55f0ec8d9ff6435bdac068f79579fbc63c0af1e33e3582fe13e0520a798bb`。体积包含嵌套旧封存/图片；本轮先完整核对输入指纹，再聚焦实际修复增量，没有把普通git diff当完整工作区。
- 修复前后原字节和source-changes逐项匹配。产品仅变更`frontend/src/auth.js`、`App.vue`、`views/SetupView.vue`；测试扩展`frontend/tests/auth.test.js`，新增`scripts/verify_auth_context_return.py`。把fix-only.patch应用于临时目录中的before-sources后，5项均与当前内容一致（按Git文本换行比较）；修复前/后原字节摘要另外已严格核对。
- 原首轮**73个文件**指纹未变；后端、API代次客户端、路由/登录/P05消费者、IDNA/注册规则、迁移、.gitattributes、依赖锁及规则主文没有修复改动。唯一无关根日志原样保留，未复制其内容。

见[input-verification.json](input-verification.json)、[fix-source-verification.json](fix-source-verification.json)、[fix-patch-verification.json](fix-patch-verification.json)。最终追加评审记录后的明确差异另见final-checks，不用起始封存冒充记录追加后仍全无变化。

## S12-REVIEW-001：context在途切回卡住 · 关闭

**原问题依据**：AC-1.2-08/09，T§3.2，UE身份核实与结果不明，PC-08/13。首轮的准确时序是登录POST已成功，**之后的context读取**已到浏览器但尚未交给应用，再切走/切回，随后释放旧context；不是只延迟登录POST。

**代码核对**：`auth.js`把内部readContext与公共check分开，busy期间公共核实只登记待办；suspend仍递增操作序号/身份代次并清内容。submit的finally在旧读取无效或有待办时补一次新的context GET，以收口后的当前身份决定返回；补读再次失效时清理并给可重试error，最终解除busy，不无限重试。`App.vue`不再丢弃busy期间核实请求，checking时保留遮挡，终态再解除；登录/P05原有核对按钮继续可用。没有以接受旧响应、保留旧本人内容或重放密码来消除卡住。

**本轮实际执行**：已完整审阅新增探针及其调用的隔离worker/CDP辅助函数，实际运行：

```powershell
uv run --frozen python scripts/verify_auth_context_return.py --output evidence/reviews/1.2/round-02/context-return
```

Waitress和Vite分别执行以下5场景，全部通过：

| 场景 | 本轮实际结果（两路径一致） |
| --- | --- |
| 登录POST成功，后续context在途时挂起/切回 | 核实前无本人摘要、遮挡在、密码已清；旧响应废弃后新GET核实，自动到P05同一虚构本人。login POST=1；最终contexts=3（含路由再次核实），遮挡解除，不刷新。 |
| 登录响应结果不明，核对context在途时挂起 | context重新核实后到P05；login POST=1，未重放密码；未把旧响应直接当登录成功。 |
| 退出响应结果不明，核对context在途时挂起 | 最终回P01、无本人摘要；logout POST=1、login POST=0，遮挡解除；退出结果依据新context确认。 |
| 补读context模拟失败 | 无本人摘要、没有误报资格撤销，现有“核对当前登录状态”按钮可用；真实键盘Enter触发核对后恢复P05，无刷新或再次登录POST。最终contexts=4、login POST=1。 |
| 补读context再次被挂起 | 不停在checking、不无限补读；进入可操作失败终态，未核实不显示摘要；键盘核对后恢复P05。最终contexts=4、login POST=1。 |

证据：[Waitress原始结果](context-return/waitress/result.json)、[Vite原始结果](context-return/vite/result.json)、[运行日志](context-return-first.log)、各场景`*-recovered.png`与两张`*-retry.png`。本轮实看成功恢复、失败重试页和首页截图，页面反馈与JSON断言一致。

前端45项测试中的新增10项确实针对context在途，而不是只挂起POST；断言旧内容不回填、补发GET、200/401/失败终态、busy解除、POST仅一次、再次挂起可重试。已核对调用点`App.vue`、router、LoginView、AccountView与API身份代次的衔接，原旧响应/CSRF/密码保护仍通过相关回归。**据此关闭同一S12-REVIEW-001，不新增重复PC事件。**

## S12-REVIEW-002：首页旧说明 · 关闭

**原问题依据**：故事1.2的真实P01→P05→P01交付范围，正式UE Voice and Tone要求提示准确表达实际结果/下一步。

`SetupView.vue:26`现说明可注册、以邮箱/系统登录名配同一密码登录、查看本人摘要并退出，且注册和登录不授成员资格。bootstrap模式仍显示“尚未建立主管理员，共享与管理功能保持关闭”，保留AutoDL实际资源边界。

本轮分别通过Waitress、Vite实际打开`/`和`/setup`，共4次读取，全部无“密码登录尚未交付”旧文案；新说明及bootstrap限制均存在。截图与两路径result.json的homes数组一致，不只对比源码。**关闭同一S12-REVIEW-002，不新增PC/ADR事件。**

## 回归检查与执行结果

虽然后端没有修复改动，为在当前最终输入上完整核对登录/退出会话及请求边界，本轮仍重新执行了指定后端全量；没有沿用开发179项作为本轮结果。客户端共用身份核实影响原登录与注册路径，故两条运行回归也实际重跑。

| 实际命令/范围 | 本轮结果 | 原始证据 |
| --- | --- | --- |
| `npm.cmd --prefix frontend test` | **45 passed**，0失败/跳过，退出0；包含新增10项时序回归 | [frontend-first.log](frontend-first.log) |
| `npm.cmd --prefix frontend run build` | 构建成功，退出0 | [build-first.log](build-first.log) |
| `uv run --frozen python -m pytest -v -s` | **179 passed**，0跳过，退出0；含Cookie/CSRF、hash/version受控竞争、注册/IDNA、迁移/Git LF/隔离 | [backend-first.log](backend-first.log) |
| 上述context-return精确时序 | **Waitress/Vite各5场景通过**；另两路径各2首页入口准确 | [context-return](context-return-first.log) |
| `uv run --frozen python scripts/verify_auth_runtime.py --output evidence/reviews/1.2/round-02/runtime` | Waitress完整Edge及Vite代理smoke通过；双入口、独立身份/会话、退出、旧响应、刷新/历史后退、核实失败、三视口、字段/键盘、no-store及持久存储边界保持 | [runtime结果](runtime/runtime-results.json)、[Waitress](runtime/waitress-edge/results.json)、[Vite](runtime/vite-edge/results.json)、[入口日志](auth-runtime-first.log) |
| `uv run --frozen python scripts/verify_registration_runtime.py --output evidence/reviews/1.2/round-02/registration-runtime` | 注册两步、错误/前导零/结果不明核对、发码在途切回、重启及第三连接核对通过；2虚构账号、2已消费挑战、2关闭flow | [注册结果](registration-runtime/runtime-results.json)、[Edge](registration-runtime/edge-results.json)、[入口日志](registration-runtime-first.log) |

实际环境：Python3.14.5、SQLite3.50.4、Edge158.0.4370.33；按原锁运行，未安装或升级依赖。精确时序在1280×720 CSS像素/设备比例1执行；原登录运行回归包含1440参考、640窄窗。uv.lock与前端lock摘要与首轮/开发交付一致。

运行工具强制隔离临时文件库/MockSMTP/真实CSRF，经真实1.1 API注册虚构none/member账号，再约束bootstrap本人范围；无真实邮件或个人数据库操作。延迟响应交给应用、pagehide/pageshow及网络错误是明确模拟，真实HTTP/Cookie/Edge/键盘实际执行；没有把模拟故障说成现实网络事故或A人工切换标签验收。

复用脚本JSON中的固定“开发自检”/`independent_review:false`或注册“1.1未提交”标签原样保留，本轮执行者、输入和复验结论以本报告及review-session绑定，不倒改原工具结果。所有输出均为新round-02路径，没有覆盖开发或首轮记录。

## 原失败历史与未执行范围

已核对开发修复前日志：新增10项在原版本**35通过/10失败**（退出1），修复后45/0（退出0）；before-edge结果确实观察到服务端已登录、P01禁用/无重试的原反例。首个测试因夹具等待而人工中止的退出4294967295、修正后的完整35/10、首个机械核对漏SetupView及其修正均原样保留；这些是开发测试/核对工具事件，不重复登记为产品缺陷或本轮失败。本轮测试和运行验证没有失败。

本轮未执行A人工检查/接受、真实邮件、未来1.6撤销/1.8换邮箱/1.9真实找回与登录竞争、3.x任免交接、D-056三类完整提醒和完整NFR-1有共享数据/有效成员正向对照矩阵。它们按原故事/E1-R1—R4接续，不能由当前测试fixture、无共享数据或隐藏导航替代。NFR-2不适用1.2；T-02未实施，1.7/2.1冻结，未进入1.3。

## 关闭、度量与状态

两项关闭明细另存[finding-resolution.json](finding-resolution.json)。issues.csv沿原event_id补独立复验/关闭时间与证据，规格增加本轮关闭记录；不修改round-01/report/findings中的首轮时点，不新增同一问题或PC事件。首轮指标仍“需修改”、累计PC事件对仍2（同一P2分别PC-08/PC-13）、ADR0；复验新增缺陷/PC/ADR均0，不把累计值清零。同一评审聊天总故事会话数仍2；个人投入/等待/消息数缺测留空，不从墙钟推算。

本轮没有新业务/架构/规则决定，因此未编造新的decision-log编号；D-138仍为修复授权依据。本轮只记录复验和关闭，没有产品代码修改、人工接受、状态done、暂存/提交/推送或下一故事开工。

### Rejected

无新增待裁定或被否定的问题；原两项是已修复后关闭，不是判为不成立。
