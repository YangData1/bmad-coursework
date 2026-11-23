# 故事1.3首轮P2修复交接 · fix-001

**S13-REVIEW-001已开发修复并自检通过，等待原评审聊天独立复验关闭。** 首轮“需修改、1项P2”保持原结论；本报告不是独立复验，不代填A人工验收/接受。规格仍in-review、冲刺仍review，不计5点，不开始T-02或其他故事。

实际目录为 `D:\UserData\Documents\ChatGPT\软件工程项目`；main，完整HEAD仍 `49c0d668d1ad6ad13bc99ae3f665d8616e708598`，全部1.3代码尚未提交。修复前当前文件指纹、保护文件、真实会话及首次可靠观测见[preflight.json](preflight.json)；本轮与原开发同一聊天，未新增第三个故事会话，未启动子agent。

## 问题、处理与范围

完整读取了[首轮报告](../round-01/report.md)、该轮状态探针/实际Edge页面、API和第三连接证据、发现清单及正式故事/契约。首轮定位准确：同页重新读取新的approved/active状态时，`load()`未让本地上次pending成功notice失效，因而同时显示“当前成员资格有效”和“尚未授予成员资格”。后端资格和API当时均正确。

产品改动仅 `frontend/src/membership.js`：**开始新一轮本人申请读取时清除上次操作notice**。当前资格/申请仍来自服务端；提交成功和未知结果经GET核对后，各自在原有路径生成本轮提示。没有隐藏StatusNotice组件，也没有改动字段错误/普通输入、未知结果先GET、不重放POST、sequence/owner/身份代次等逻辑。

`frontend/tests/membership.test.js`新增6项可观察回归，检查同组件pending→approved/active、pending→rejected/none、历史approved/revoked结果、读取中及失败、未知结果GET核对后再读取新状态，以及确定拒绝/字段错误/草稿与新成功提示的保留。其他状态转换发现同根残留均由同一次notice失效处理覆盖，不新增独立缺陷/PC事件。

新增 `scripts/verify_membership_feedback.py` 和 `.mjs` 是隔离自检工具：复用test工厂/MockSMTP及真实注册/登录/申请，只有本机进程通过独立连接准备合法结果，并以第三连接核验。数据库路径只能来自该test worker元数据，必须为系统临时目录的test.sqlite3；没有产品审核/撤销HTTP入口或个人库参数。随机口令和派生helper只在忽略的.analysis/进程内存中，不进入证据。工具不是1.4审核、1.6撤销或T-02实现。

修复前仅保存上述两个前端文件必要原字节；[fix-only.patch](fix-only.patch)包含本次产品/测试差异及两个新增工具，[完整当前源码差异](delivery/source.patch)包含全部故事源码和未跟踪新文件。不会把首轮报告/截图或旧补丁全文拼入源码差异，历史delivery-01、round-01及原开发证据原样保留。

## 修复前失败证据

| 执行 | 实际结果 |
| --- | --- |
| 新增6项回归后，尚未改产品代码 | [frontend-before-fix.log](frontend-before-fix.log)：70项中65通过/5失败。失败覆盖三个新状态读取、读取期间旧提示、旧核对提示跨状态；第6项保留拒绝反馈已通过。 |
| 未修复构建下实际Edge | [feedback-before/waitress/failure.json](feedback-before/waitress/failure.json)、[截图](feedback-before/waitress/state-1-active-approved.png)、[独立/第三连接](feedback-before/waitress/database-results.json)：真实首次提交pending→合法approved/active前置→同页focus核实，仍显示旧“尚未授予”提示，进程退出1。该退出是预期产品反例失败，不计通过。 |

修复前产品原字节在 `before-sources/frontend/src/membership.js`，测试原版本在对应tests路径；新增回归的失败日志含准确断言和行号。首轮自己的反例与本轮新增失败均保留，未改写为通过。

## 修复后验证

| 检查 | 实际结果/位置 |
| --- | --- |
| 前端完整回归 | [frontend-after-fix-01.log](frontend-after-fix-01.log)：**70通过、0失败/跳过**，包含新增状态转换、字段错误/草稿/未知核对和已有IDNA/登录保护。 |
| 新状态转换Edge，Waitress/Vite | [feedback-after-02/runtime-results.json](feedback-after-02/runtime-results.json)，两路径各**10个观察点通过**，Edge158.0.4370.33，1280×720 CSS像素/deviceScaleFactor=1。原同页marker始终不变，无刷新/重挂载掩盖问题；每次fixture记录独立和第三连接结果。 |
| 同页首次及获批 | 两路径均先验证pending成功notice确实可见，再准备approved/active读取，当前“有效/通过”和适用说明正确，旧pendingnotice消失。见各路径state-1-active-approved.png和result.json。 |
| 其他相关转换 | active/approved→revoked/历史approved；真实原账号重申→pending（模拟响应丢失）→GET核对提示可见→fixture rejected/revoked；真实补正→pending成功提示可见→approved/active；另一本人真实pending→rejected/none。每一步旧成功/核对提示不残留、原因按当前结果显示。fixture不计真实审核/撤销。 |
| 故障、提示保留与POST计数 | 未知提交提示及核对按钮、GET后本轮核对notice、读取失败错误/重试及恢复后的普通草稿均验证；重申/补正写入计数符合人工动作，无自动POST重放；本地持久存储0。 |
| 原成员资格完整运行回归 | [membership-runtime/runtime-results.json](membership-runtime/runtime-results.json)：Waitress/Vite既有首次/刷新/重登、合法fixture、隐私、未知结果、晚响应及1280/1440/640窗口检查通过。 |
| 已验收登录精确时序 | [auth-context-runtime/waitress/result.json](auth-context-runtime/waitress/result.json)及[vite结果](auth-context-runtime/vite/result.json)：各5种POST之后context在途场景通过，旧响应丢弃、密码不重放、失败可恢复。auth.js/api.js原字节不变。 |
| 后端完整回归 | [backend-regression.log](backend-regression.log)：**221通过**；后端Python、迁移/摘要/资格规则本轮原字节不变。 |
| 构建 | 新旧反例运行均实际构建；最终feedback-after-02/build.log及membership-runtime/build.log成功，无新依赖/锁变化。 |

助手实际查看修复后有效资格和未知提交截图，分别确认不再显示矛盾旧notice、未知结果仍明确提供核对入口。自动Edge和本报告不代替A人工操作。

## 本轮工具失败与重测

首次修复后运行 `feedback-after-01` 已完成5个fixture状态检查，但末尾读取故障注入只匹配“未提供method”；实际fetch包装显式传入`GET`，所以没有注入失败，工具等待“未能读取”超时。该轮完整failure.json、截图、数据库结果和日志保留，**不记整轮通过**。

仅把工具条件改为匹配非POST读取，原工具正文/指纹和说明另存[tool-failure-01](tool-failure-01/record.json)，产品修复没有因此再改。新目录feedback-after-02在两路径完整通过，实际错误和恢复截图齐全。这是工具注入问题，不是第二个产品P2、PC/ADR事件或done后返工。

## 保护、度量与接续

- 已批准根规则/正式契约、后端资格和业务代码、0001—0003、SQL换行属性、依赖锁、auth.js/api.js、Vue状态展示模板均不改。与preflight比对的保护和round-01原字节核对见[final-checks.json](final-checks.json)。
- 首轮仍需修改，S13-REVIEW-001沿原event+PC-13记录，不新计同一缺陷、不重分类为授权问题。正式关闭仍交原评审决定；累计会话2、PC1/ADR0保持，人工接受/个人分钟/外部等待/精确消息数缺测仍空。未done，不算done后返工。
- 原1.4/1.6跨角色、E1-R1—R4和完整NFR的未执行义务保持。fixture仅验证本故事申请人界面，没有新增正式审核能力、真实管理员参与或全F1通过结论。
- 没有暂存、提交或推送；源码差异、全部修改路径（含未跟踪新增）、证据指纹/大小和派生自哈希边界见[delivery/manifest.json](delivery/manifest.json)、[files.txt](delivery/files.txt)及[evidence-index.md](delivery/evidence-index.md)。无ZIP、分片或整个evidence递归封存。

将[recheck-request.md](recheck-request.md)交回原评审聊天复验；本轮在review停止。
