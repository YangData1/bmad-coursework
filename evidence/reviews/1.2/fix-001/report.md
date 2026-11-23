# 故事1.2首轮问题修复交接

**S12-REVIEW-001（P2）和S12-REVIEW-002（P3）已完成开发修复及重测，等待原评审聊天复验关闭。** 原[首轮报告](../round-01/report.md)“需修改”、findings和全部复现证据保持原样；本记录不是独立评审通过。故事仍review、规格in-review，人工接受留空，不计5点完成，未进入1.3，无Git暂存/提交/推送。

目录为`D:\UserData\Documents\ChatGPT\软件工程项目`；完整HEAD和故事基线均为`ff10927b0a1a5063864b91fe88a4106eacad82e3`，本次基于实际未提交工作区继续修复。修复起始快照见[preflight.json](preflight.json)和before-sources；最初落盘观测2026-11-23T12:31:00.196816+08:00，不是倒填最初阅读或个人操作时刻。同一开发聊天接续，未新增独立会话或子agent。

先完整重读根AGENTS、项目规则、首轮报告/问题/复现代码，复核epics完整1.2、T§3、UE身份核实/未知结果、当前规格/原生状态及metrics。继续原bmad-build已渲染工作流的patch阶段；用户明确修复和停止边界优先，不重新启动默认评审/子agent/自动done/提交。

## 实际修复

| 问题 | 根因与改动 | 保留的边界 |
| --- | --- | --- |
| S12-REVIEW-001 P2 | 原submit在内部context结束前就计算返回值；挂起使旧context失效，App又直接跳过busy期间恢复。现在auth.js将内部读取与公共check分开；busy时公共核实登记待办，suspend仍递增代次/序号并清本人内容。submit在finally处理待办或残留checking，最多补一次新GET；新读取再次失效则进入error并解除busy。最终返回值取收口后的身份，而非旧context布尔值。App不再丢弃busy核实请求，checking期间继续遮挡，已核实或可重试终态才解除。 | 旧context不回填；密码与POST不重放；未经当前核实不显示受保护内容。读失败、再次挂起及结果不明均有现有“核对当前登录状态”按钮；401恢复可重新登录，给出当前未登录说明。不是要求刷新，也不作无限自动重试。 |
| S12-REVIEW-002 P3 | SetupView首页/别名说明改为已可注册、邮箱或系统登录名同密码登录、本人摘要及退出，并说明注册/登录不授资格。 | 保留bootstrap“尚未建立主管理员，共享与管理功能保持关闭”和AutoDL实际资源边界。 |

本轮产品变动仅三个文件：`frontend/src/auth.js`、`frontend/src/App.vue`、`frontend/src/views/SetupView.vue`。另扩展`frontend/tests/auth.test.js`，新增`scripts/verify_auth_context_return.py`。原api代次、密码处理、IDNA注册规则、后端、0001/0002、.gitattributes和依赖锁不动。完整修复代码变化见[fix-only.patch](fix-only.patch)，其修复前版本按before-sources原字节另存，新增工具从空文件计入。

## 修复前失败与修复后重测

| 检查/命令 | 实际结果 | 原始证据 |
| --- | --- | --- |
| 新10项时序用例加到未修复版本，`npm.cmd --prefix frontend test` | 原35通过/新增10失败，共45，无跳过，退出1。覆盖POST成功、登录/退出结果不明、重新核实200/401/失败和busy队列 | [frontend-before-fix-02.log](frontend-before-fix-02.log) |
| 隔离Edge修复前按报告时序复现，`verify_auth_context_return.py --expect-before` | POST一次、服务端context200/no-store，页面仍/login、禁用、无核对按钮、遮挡未解除；首页/别名仍含过期文案。工具退出0仅表示缺陷实际被观察到，非产品通过 | [before-edge/waitress/result.json](before-edge/waitress/result.json)、before-stuck-login/home/setup PNG |
| 修复后前端全量 | **45 passed，0失败/跳过**，退出0，新增10用例均通过；最后两条收口说明补齐后再测仍45/0 | [frontend-after-fix-02.log](frontend-after-fix-02.log)；首个通过日志frontend-after-fix.log也保留 |
| 按评审触发时序的两运行路径Edge | **Waitress与Vite各5个场景通过**：POST成功→context在途才挂起；登录响应不明→核对在途挂起；退出响应不明→核对在途挂起；新核实失败→手动核对恢复；新核实再次挂起→手动核对恢复。各自核实前无本人内容/密码、遮挡在，最终不用刷新恢复；登录或退出POST各仅一次。首页`/`与`/setup`均准确且bootstrap限制在 | [context-return-after-02/waitress/result.json](context-return-after-02/waitress/result.json)、[Vite结果](context-return-after-02/vite/result.json)；此前成功轮context-return-after-01原样保留 |
| `uv run --frozen python -m pytest -v -s` | **179 passed**，退出0，含CSRF、Cookie、受控hash/version竞争、输入/IDNA、迁移/Git LF及隔离边界 | [backend-regression.log](backend-regression.log) |
| 既有登录完整运行回归 | 构建、Waitress完整Edge及Vite登录/本人/退出smoke通过；独立身份、旧响应/历史后退/三视口/网络失败和存储/401/no-store保护保持 | [runtime/runtime-results.json](runtime/runtime-results.json)、[Edge](runtime/waitress-edge/results.json) |
| 既有注册完整运行回归 | 两步输入/验证码/IDNA相关单测、公共发码在途切回、错误/结果不明、重启及第三连接2账号/消费/关闭保持通过 | [registration-runtime/runtime-results.json](registration-runtime/runtime-results.json)、edge-results.json |

最后一版产品代码的45项前端和context-return-after-02两路径/构建均实际通过；后端与注册完整回归在最后补充两条身份收口提示前已通过，之后仅补该提示及断言，没有改变后端或注册路径，未无理由重复全部测试。

测试环境沿原锁：Python3.14.5、SQLite3.50.4、稳定Edge158.0.4370.33，1280×720 CSS像素/比例1；环境及锁可回查runtime结果与原round-01。所有Edge服务器均由隔离工具在读个人配置前强制临时库/MockSMTP/CSRF，使用真实1.1注册API准备虚构none/member账号，然后约束为bootstrap本人范围。真实SMTP尝试0，无个人库操作。

故障明确模拟：通过fetch包装在真实Cookie/HTTP到达后延迟context交给应用，派发pagehide/pageshow，或向应用抛出受控网络错误。不是A亲自切换标签，也不称真实网络故障。截图仅证明可见状态，POST次数/新context和无内容另有断言/JSON。已实际查看新核实失败可重试页及准确首页截图。

### 测试工具中止记录

首个新增测试将busy期间public check直接await；修复前它会启动另一个被测试夹具挂起的请求，导致测试自身等待不结束。核对进程后仅停止本次node测试进程以收集输出；[frontend-before-fix.log](frontend-before-fix.log)保留退出4294967295和已发生的9项失败。随后先检查请求数再await，`frontend-before-fix-02.log`完整得到35/10。该工具等待问题单列，不新增产品缺陷、PC/ADR事件或done后返工，不删除原日志。

末次交付机械核对首次只比较preflight的“初始已变更文件”，漏算原本未修改的SetupView，断言失败；详见[失败事实](final-checks-first-failure.json)。修正核对器从已保存的before-sources补齐原字节后重测，未改产品/测试预期。初次delivery封存保留，完整最终输入另存delivery-02，不将它当产品新缺陷或评审关闭。

## 复验入口与差异

- [recheck-request.md](recheck-request.md)：可直接发回原评审聊天的完整复验请求。
- [delivery/manifest.json](delivery-02/manifest.json)、[全部文件](delivery-02/files.txt)、[完整差异](delivery-02/complete.patch)、[快照包](delivery-02/review-input.zip)：以完整故事Git基线捕获所有相关未跟踪文件，不只普通git diff。旧交付、评审/复现和修复原始证据均纳入；本次四个封存输出不递归自包含，唯一无关根日志保留且排除。
- [final-checks.json](final-checks.json)：保护项、旧证据指纹、review状态、真实当前差异边界及修复前后代码核对。fix-only.patch只方便聚焦本轮修复，不能替代完整故事差异。

当前只请求评审复验两项是否可关闭，不自行改首轮结论。人工检查/明确接受、完整NFR-1及未来E1-R1—R4、1.6/1.8/1.9/3.x真实业务与D-056提醒仍按原故事接续，NFR-2本故事不适用。T-02不实施，1.7/2.1继续冻结。
