# 故事1.1 · S11-REVIEW-001修复复验

**复验结论：通过，关闭S11-REVIEW-001。本次修复及相关回归范围内未发现新问题。** 首轮仍为“需修改”，不回改历史。故事保持review、规格保持in-review，最终人工接受未发生。

日期：2026-11-23，Asia/Shanghai。真实聊天ID：`01a2040b-a2b6-7603-8d88-42d8709c5bc5`。这是首轮评审聊天中的修复复验，与开发聊天不同，**不新增一个不同聊天会话**。顺序执行，无子agent。准确会话起止、消息数、A投入/等待分钟仍未测量，留空。

## 输入及修复核对

真实基线/当前HEAD均为`8c3177de7754025502783871d8eae2a6eae4944c`，实现仍是该基线上的未提交工作区。

已完整重读根AGENTS及规则主文，读取最新handoff、fix-001报告/复验请求/增量与回归脚本，回查原AC-1.1-04、technical-contract §2、verification-plan的隔离要求，以及首轮报告、调用路径和metrics协议。原首轮的全AC/PC范围不在本轮重新宣布通过；本轮聚焦P2修复及相关输入、绑定、冷却、唯一性与请求保护回归。

当前封存输入为`../fix-001/delivery/`：

| 指纹 | SHA-256 |
| --- | --- |
| manifest.json | `6dc0e0e67a938445f07693b22523b393feeaa02dce1f07ddb86cea1edcd074fe` |
| complete.patch | `7fb98aaed6e46a1b4a3bb44befe59782a7917f6d8779a542f5ec286bf5035647` |
| review-input.zip | `0e5d884a4bd0065d37ad7c2dc7d48ab91a2633a2ded64e2d3a6dda84799b71dd` |

195个当前输入文件及ZIP快照逐项一致；重新构造包含未跟踪文件的完整差异后，补丁摘要一致。无开始时漂移，六个保护项及首轮全部输出保持不变，主索引为空。见[input-verification.json](input-verification.json)。

相对首轮，生产源码仅`frontend/src/registration.js:16`改变：域分隔符预校验接受ASCII点号及U+3002/U+FF0E/U+FF61。新增前端回归和`backend/tests/test_registration_idna.py`。后端解析器/注册服务、所有迁移及锁均未改变，原始邮箱继续由页面原样提交，由后端去首尾空白并只规范域键；本地部分未被替换、转小写或删除点号/加号。未收窄原AC或改规则绕过问题。

## 独立执行结果

| 验证 | 本轮实际结果 | 证据 |
| --- | --- | --- |
| 完整后端 | **150通过**，0跳过；其中新增IDNA回归20项，包括四种分隔符、等价域冷却/唯一性及15项非法输入。全量入口额外阻断真实SMTP构造，意外真实SMTP尝试0 | [backend.log](backend.log)、[backend-result.json](backend-result.json)、[入口](run_backend.py) |
| 前端 | **22通过**，0跳过；四种分隔符、原输入不变、11项明显非法输入及既有客户端/密码检查 | [frontend.log](frontend.log) |
| 构建 | Vite构建成功，浏览器使用本次构建产物 | [build.log](build.log) |
| 独立页面/API | Edge158.0.4370.33、1280×720 CSS/设备比例1；**7组合法输入全部通过真实页面提交、API200、第二步显示并完成模拟注册** | [idna/browser-result.json](idna/browser-result.json)、[浏览器入口](verify_idna.mjs) |
| 独立拒绝对照 | **6组明显非法输入**页面字段错误且无start请求；**3组非法域标签**经过页面请求后由API返回422、邮箱字段错误，不进入第二步 | 同上及[idna/invalid-input.png](idna/invalid-input.png) |
| 保存结果 | 第三独立只读连接核对7账号/7flow/7挑战，恰7封Mock邮件；地址及键均符合预期，全部账号none/member，账号创建/挑战消费/flow关闭时刻逐项一致 | [idna/result.json](idna/result.json)、[运行入口](run_idna.py) |

这些是本轮重新执行的结果，不沿用开发自检作为复验结论。实际环境版本和两锁摘要见[environment.json](environment.json)。浏览器探针由本轮另写，使用已审查的fix-001 test/MockSMTP worker；未改开发探针、首轮探针或应用代码。运行模式test、CSRF启用、MockSMTP及真实SMTP尝试0由worker审计和第三连接核对；模拟验证码和流程能力只在验证进程内使用，未记录完整请求体。

## IDNA从页面到落库的一致性

下表均为虚构输入，7项都实际完成模拟注册。`K`代表域键`xn--fsqu00a.xn--fiqs8s`。

| 页面输入 | 实际提交及保存地址 | 保存邮箱键 |
| --- | --- | --- |
| `Test@例子。中国` | 原样提交、保存 | `Test@K` |
| `ASCII@例子.中国` | 原样提交、保存 | `ASCII@K` |
| `Fullwidth@例子．中国` | 原样提交、保存 | `Fullwidth@K` |
| `Halfwidth@例子｡中国` | 原样提交、保存 | `Halfwidth@K` |
| `A。B+Tag@例子。中国` | 原样提交、保存 | `A。B+Tag@K` |
| 首尾各两空格的`A．B+Case@例子｡中国` | 请求仍含首尾空格；API回显/页面显示/保存仅去首尾空格 | `A．B+Case@K` |
| `Mixed@sub。例子．中国` | 原样提交、保存 | `Mixed@sub.K` |

网络监听只保存虚构email字段及状态，真实键的完整字符串与保存地址见idna/result.json。各次请求使用独立虚构登录名，避免复用已注册名称干扰本问题复验。

后端新增回归还实际验证：同一本地部分配四种等价域写法共用60秒scope，过早请求返回RESEND_TOO_EARLY且flow/挑战不变；完成后等价写法全部EMAIL_REGISTERED，仍只1账号/1次Mock发送。本地部分的大小写、点号、加号与Unicode分隔符均按原样保留，不把域规范化扩大为整个地址转换。

## 非法输入与保护回归

- 页面拒绝的6项为：空邮箱、无域分隔符、重复@、域内空格、缺首标签、缺末标签。没有发起start或进入第二步。
- 页面可提交但后端拒绝的3项为：连续域分隔符、首标签以短横线开头、末标签以短横线开头；均HTTP422并关联邮箱字段。最终7账号/7挑战/7封Mock邮件与7个合法场景严格对应，未增加非法输入结果。
- 完整后端中的15项直接API非法输入覆盖空值/结构、CR/LF和注入、连续分隔符、非法标签及NUL；每项都断言422及无账号、flow、挑战和Mock邮件。CR/LF由直接API及前端函数验证，未假称浏览器单行输入框保留了换行。
- 既有CSRF、流程能力/用途/目标/代次/资料版本绑定、错误计数、原子性及独立连接竞争仍在150项全量中执行通过；没有关闭校验、修改后端解析器或移除唯一性保护。

## 问题处置及剩余边界

S11-REVIEW-001的原触发点已从“页面拒绝且无start”变为“页面原样提交、API接受、实际保存/消费/关闭一致”，非法输入仍被正确拒绝。依据上述证据关闭该P2，关闭记录另存[finding-resolution.json](finding-resolution.json)。首轮[原报告](../round-01/report.md)及open状态原始JSON保持；issues.csv沿用同一event_id接续关闭，不另计新问题或done后返工。修复范围未观察到新的PC违反/ADR冲突。

本轮没有发送或重发真实邮件，没有修改应用、既有测试、迁移、依赖、本机配置或真实数据库，没有提交/推送。业务验证使用临时文件库及MockSMTP；全量测试额外阻断真实SMTP构造。没有用IDNA模拟成功推断真实国际化地址可实际投递。

原人工边界保持：A已确认的真实QQ正常注册、返回提示、重复邮箱、Edge版本及第一步字段/Tab/窄窗/长邮箱事实继续有效；精确CSS视口、第二步完整键盘/窄窗及其他未做时间/错误次数/重发/异常体验仍待开发/验收聊天接续，最终人工接受另办。本轮浏览器使用脚本设置输入和提交，不等同A的键盘验收。

本轮没有重做干净安装、完整三视口UX、通用运行脚本或全部故事AC的人工验收。其他未引入业务、NFR完整矩阵和E1-R1—R4仍按正式epics接续；1.2、T-02及其他故事未开展，1.7/2.1保持冻结。继续review，不计13点完成、不填写accepted_at或未测投入。

本轮只新增round-02评审证据，并同步issues/work-sessions/metrics中的同一事件和同一会话。首轮“需修改”和会话数2保持；末次输入/保护及历史证据检查见[final-checks.json](final-checks.json)，输出指纹见[output-manifest.json](output-manifest.json)。

复现命令从项目根执行：

```powershell
uv run --frozen python evidence/reviews/1.1/round-02/run_backend.py
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python evidence/reviews/1.1/round-02/run_idna.py
```

入口使用独占创建的日志或目录，不能覆盖本轮结果；再次执行应复制入口到新的同级证据目录。完整代码与锁指纹由输入封存、input-verification及final-checks关联，本轮不产生新的实现提交。
