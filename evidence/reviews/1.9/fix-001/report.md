# S19-R1-001开发修复与送复验

**该P2已修复并通过开发复测，等待原评审独立复验；未自行关闭。** 原[首轮需修改报告](../round-01/report.md)、findings中的open以及两轮反例失败均保持。规格in-review、原生review，A检查0/15/接受空，真实QQ待安排/发信0，累计已接受50点不变；1.7/2.1继续冻结。

真实基线/实际HEAD均为`6b94dc1c8b49bc0a25c614372a746819417661df`，分支main，索引无暂存。修前核对原204项交付指纹全部一致；74份首轮独立评审文件已留原字节指纹，修后重新核对不变。见[修前核对](preflight.json)和[最终核对](final-checks.json)。这不是第二轮独立评审或人工验收。

## 根因和修改

旧Cookie得到SESSION_RESET后，前端清内容并显示提醒，但原acknowledge仅清内存提示；失效Cookie仍由浏览器携带。下一次context又触发提醒和身份代次作废，公共P03被重定向并dispose，导致当前flow/grant丢失。

本次产品只修改[auth.js](../../../../frontend/src/auth.js)：确认重置提醒时复用既有`submit('logout', {})`，经CSRF清理当前浏览器的旧登录，同时复用退出的在途响应隔离及结果核对。清理成功或丢响应后GET核实确已未登录才关闭；仍为SESSION_RESET或核实失败时保留错误/提醒，允许本人手动核对重试，不自动重放退出。busy时拒绝重复确认。没有清理他人会话或改变账号auth_version。

身份核实、受保护页清内容、密码重置后旧Cookie拒绝以及新密码重登要求继续生效。清理前直接请求为401/SESSION_RESET；关闭提醒成功清理后的当前浏览器已无本人登录，请求为401/LOGIN_REQUIRED。这个区别不授予权限；公共找回现在能在focus/pageshow/直接重开时稳定办理，已取得的流程能力不会被同一旧事件反复作废。

新增[六项前端反例](../../../../frontend/tests/auth.test.js)：旧Cookie关闭及重复核实、退出未知但已清理/仍失效/核实失败三分支、CSRF拒绝及手动重试、清理在途防重复和排队切回。后端、迁移、密码规则、邮件适配、依赖锁及公共pytest隔离源码均未改。

## 实际复测

| 检查 | 实际结果 | 证据 |
| --- | --- | --- |
| 修前新增六项反例 | 前端196通过/6失败；可检出原缺陷，原件保持 | [frontend-red-01](runs/frontend-red-01.log) |
| 修后前端全量 | **202通过，无失败/skip** | [frontend-green-01](runs/frontend-green-01.log) |
| 构建 | Vite8.3.8成功 | [build-01](runs/build-01.log)，context工具后续同源码重建也通过 |
| 原评审反例原入口 | 实际运行未修改的round-01脚本；点击、focus、直接重开均保持P03且无modal，当前context为401/LOGIN_REQUIRED | [原反例复测](original-repro-retest-01/results.json)、[调用](runs/original-repro-retest-01.log) |
| 新两模式扩展反例 | **demo/development均通过**，稳定Edge158.0.4370.33。三个独立profile，真实第一次改密→旧Cookie提醒→模拟CSRF拒绝仅一次/错误保留→手动确认清理→同账号P03再次找回，遵守正式60秒重发限制；验证码步骤、验证响应在途和新密码步骤focus/pageshow均保持，完成第二次改密并以原ID2登录；其他head会话仍正常 | [总结果](recovery-runtime-02/results.json)、[demo](recovery-runtime-02/demo/edge/results.json)、[development](recovery-runtime-02/development/edge/results.json) |
| 原找回全闭环两模式 | 双独立旧Cookie、双入口新旧密码、旧共享晚响应、真实撤销/换邮箱、未知反馈及同库重启通过 | [顺序最终结果](regression-password-reset-02/results.json) |
| 原登录context两路径 | 登录/退出在途切回、恢复与失败、重复挂起边界通过 | [顺序最终调用](runs/regression-context-02.log)、[Waitress](regression-context-02/waitress/result.json)、[Vite](regression-context-02/vite/result.json) |
| 原换邮箱两模式 | 正式换绑、撤销本人事务/原提醒、当前联系、新旧邮箱登录、晚响应及重启通过 | [结果](regression-email-change-01/results.json) |
| 新人工副本启动 | 当前源码/构建的新虚构副本正常demo启动、业务保持；smoke进程已停止 | [准备](../../../acceptance/1.9/manual-session-02/preparation.json)、[smoke](../../../acceptance/1.9/manual-session-02/smoke-01/results.json) |

后端产品及测试指纹与独立首轮相同，本轮未重复运行464项后端套件；464通过为[原独立评审实际结果](../round-01/backend-full-01.log)，不写成本轮重跑。当前修复的请求/Cookie行为另经上表真实HTTP/Edge和现有后端原业务路径验证。原审核/注册IDNA等完整独立脚本本轮未另外运行；前端全量包含其相关模型用例，不扩大宣称。

测试均为新建`.analysis/review-isolated-*`虚构库/配置，原API注册/申请、T-02真实CLI及正式审核准备，MockSMTP；没有直接改库或缩短600/60/5规则。两模式同账号第二次发码实际等待原60秒门禁（页面等待约59秒，因为首次流程已消耗部分时间）；准入仍由服务端当前时刻决定。focus/pageshow由CDP注入，不冒称A实际切窗。当前新密码步骤截图由同一助手目视核对，没有密码/码/能力明文。

## 失败与执行历史

[failure-history.json](failure-history.json)分别记录：修前六项红灯、扩展脚本首轮在清理请求尚在途时过早检查Cookie的工具等待错误及修正后两模式通过、一次人工指南补丁校验未写入后重试，以及两项旧回归曾短暂重叠约1.18秒的执行偏差。原日志和脚本均保留。

为满足顺序要求，最终在同一命令中等待前项退出后才运行下一项：password-reset-02→context-02→email-change-01，三者均通过；先前password-reset-01/context-01通过记录仍保留，不能将其重叠写成顺序。未启动子agent，未将工具等待错误重复计为新产品问题。

## 差异、人工接续与剩余项

- [仅修复增量](fix-only.patch)：2份源码、4915字节，SHA-256 `af82fdd152a53588b1463e24fb7431012ec28e1e62e9103e847de97e7025ea70`；已在新临时目录以修前原件重放并核对。产品修改11行，另新增测试；没有改原首轮评审结论。
- [完整故事源码差异](delivery-01/source.patch)、[全部修改/新增文件](delivery-01/files.txt)、[原字节指纹](delivery-01/manifest.json)：以真实基线覆盖当前全部28份源码及新增文件；补丁在新临时目录重放。引用旧证据而不复制旧故事材料，无ZIP或递归封存。
- [复验请求](recheck-request.md)交回原评审聊天。S19-R1-001在开发记录中为“修复自检通过/待独立复验”，原findings仍open；不代独立评审者关闭。
- [人工指南](../../../acceptance/1.9/manual-check-guide.md)M-05补充清理前后状态及公共页切回，仍每批最多三项；新副本02只是机器准备，A仍0/15，未开始本人验收。旧副本01保留，源码不匹配时工具拒绝复用。
- 真实QQ及用码闭环仍未安排/授权；未读取个人配置/库/既有凭据、未升级个人库，真实发信0。登记/日常任免/降级/交接及完整NFR继续待对应故事。累计50点，1.9未计8点，不标done，不提交/推送或开始其他故事。
