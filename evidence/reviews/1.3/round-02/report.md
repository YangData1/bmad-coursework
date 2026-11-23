# 故事1.3 · fix-001独立复验

**结论：通过，关闭 S13-REVIEW-001（P2）。本次修复及相关状态转换回归范围内未发现新问题。** 首轮结论仍为“需修改、1项P2”，原round-01报告、发现清单、反例和失败/重测原件保持不变。本次通过不等同故事人工接受或done。

日期：2026-11-23，Asia/Shanghai。沿已启用的bmad-code-review在原评审聊天内顺序复验，无子agent；与开发聊天独立，不增加第三个故事会话。准确会话ID、观测时间及未测字段见 [review-session.json](review-session.json)。

## 输入、基线及审阅范围

当前宿主目录已切换到可视化目录；本轮所有项目命令显式指定 `D:\UserData\Documents\ChatGPT\软件工程项目`，没有把宿主目录当项目。重新完整读取根AGENTS和项目规则主文，核对最新fix-001交接、报告、失败/重测、精确修复差异、原首轮问题及证据。回查正式故事完整AC（重点03/09/10/11）、technical-contract的身份核实/结果不明/接口反馈、EXPERIENCE的当前状态/提示要求、verification-plan的隔离及metrics-protocol。

HEAD及真实故事基线仍为 **49c0d668d1ad6ad13bc99ae3f665d8616e708598**，分支main；实现和修复在原工作区尚未提交，索引为空。当前故事review、规格in-review；未改人工验收/接受、未计5点、未开始T-02或下一故事，未暂存/提交/推送。见 [baseline.json](baseline.json)、[git-status-before.txt](git-status-before.txt)。

修复delivery的 **467个输入和4个派生文件共471项** 原字节大小/SHA-256全部匹配；加manifest自身覆盖起始工作区472个改动文件，没有遗漏未跟踪输入。完整故事source.patch及fix-only.patch从各自基线逐段还原，均与当前文件文本一致，原字节摘要另外严格核对。没有读取或重包历史ZIP/完整巨型补丁，历史只按原路径及原manifest核对。

相对首轮已核查的61个源码/测试/工具输入，仅 `frontend/src/membership.js` 和 `frontend/tests/membership.test.js` 改变；新增两份隔离反馈工具。before-sources原字节与首轮指纹一致。45项保护文件包含后端、0001—0003、SQL LF属性、锁、auth.js/api.js、MembershipView模板等，均未改；round-01的99个清单条目及清单本身保持。详见 [input-verification.json](input-verification.json)。

## 修复核对与原问题关闭

产品改动仅在 [membership.js](../../../../frontend/src/membership.js) 新读取的第44—45行清除上次操作notice；开始读取即失效，比收到新快照后清除更早。原成功提交路径仍生成本次成功提示；未知提交经GET核对仍生成本轮核对提示；字段错误、普通草稿、sequence/owner、身份代次、未知不重放及后端授权均保持。没有隐藏整个提示组件或改后端资格规则。

**本轮另行复用了首轮独立探针的隔离worker与独立/第三连接编排，换成只写round-02的断言正文，实际复测同一触发：**

1. 真实注册/登录，P04首次POST保存pending，先断言“本人申请已保存…尚未授予成员资格”确实显示。
2. 保持P04挂载；独立连接准备合法approved/active/member及profile，第三连接核对；不调用管理员审核接口。
3. 触发原App的focus核实，新GET显示有效资格/通过，旧“尚未授予”及上轮提交notice均消失。另以同一个header DOM对象验证组件根节点未替换，路由始终/membership，避免用刷新或组件重建消除原触发。

实际Edge158.0.4370.33下上述断言通过。已查看 [原触发修复截图](status-feedback-runtime/original-trigger-fixed.png)，API、页面、数据库一致。原probe输出 `stale_notice_reproduced:false`，含义是旧问题已不再复现；见 [原触发结果](status-feedback-runtime/result.json)、[数据库核对](status-feedback-runtime/database-result.json)、[执行日志](original-trigger.log)、[来源指纹](original-trigger-provenance.json)。首轮探针原文件未改，派生helper及随机口令仍留忽略的.analysis。

依据AC-1.3-03/10、PC-13及正式UE，此修复消除了原事件的可达影响，现关闭同一S13-REVIEW-001。没有增加独立缺陷、没有将其改归PC-08/授权泄露，也不重复计同一event+PC。

## 本轮实际执行与相关回归

| 本轮检查 | 实际结果及原件 |
| --- | --- |
| `npm.cmd --prefix frontend test` | **70通过、0失败/跳过**，含6项新增可观察回归和原IDNA/登录/代次测试；[完整输出](frontend-after-fix.log)。确定拒绝的字段错误和补正草稿保持，下一次成功有新反馈。 |
| `uv run --frozen python scripts/verify_membership_feedback.py --output evidence/reviews/1.3/round-02/feedback-runtime` | Waitress与Vite分别 **10个观察点通过**、各5次合法fixture推进及第三连接核对；构建成功。[运行结果](feedback-runtime/runtime-results.json)、[Waitress结果](feedback-runtime/waitress/result.json)、[Vite结果](feedback-runtime/vite/result.json)。 |
| 上述两路径状态转换 | 首次pending成功反馈→active/approved；active/approved→revoked/历史approved；真实重申pending（模拟丢响应）→手动GET核对提示→revoked/rejected；真实补正pending→active/approved；另一本人pending→none/rejected；读取失败/重试后草稿保持。新状态中无旧成功/核对notice残留。 |
| 提示和请求行为 | 成功notice、未知错误/核对按钮及GET后本轮核对notice真实可见；重申后POST数仍2，GET核对不增；补正后3，另一人手动提交后4，未自动重放。原因按当前结果显示，失败不伪报空。两路径存储项0、1280×720、deviceScaleFactor=1。 |
| `uv run --frozen python scripts/verify_membership_runtime.py --output evidence/reviews/1.3/round-02/membership-runtime` | 退出0；Waitress完整申请人流程、Vite首次申请、刷新/重登、fixture结果/原因/重申、本人隐私、未知后GET、晚响应/退出清理及1280/1440/640窗口检查通过。[完整日志](membership-runtime.log)、[运行结果](membership-runtime/runtime-results.json)。 |
| 首轮独立探针同触发 | `run_original_trigger.py`通过，旧notice=false，同组件根节点=true，API active/approved；不以开发工具本身通过代替原问题确证。 |

本轮反馈工具保留其固有 `independent_review:false` 标签，未改写输出；独立复验归属由本报告、同一原评审会话及本轮命令/来源指纹证明，不让工具自称评审者。

环境核对仍为Python3.14.5、SQLite3.50.4、Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0、Waitress3.0.2、pytest9.2.0，Node24.16.0，Vue3.5.46/Router4.6.4/Vite8.3.8/plugin-vue6.0.7；两条锁原字节保持。具体实际安装环境和摘要见input-verification及final-checks。后端没有修复变化，本轮未重复221项后端全套，也未重跑1.2专用context工具；首轮独立221项和精确context两路径证据、开发fix-001的221项与context结果保留，对应代码原字节已复核。该复验范围没有宣称重新执行完整故事全部AC/全系统测试。

开发方原 `frontend-before-fix.log`（65通过/5失败）、feedback-before失败、feedback-after-01工具GET注入超时及after-02重测均按当前交接原样保留，不记失败轮为通过。本轮基线捕获工具首次多列了不存在的 `frontend/src/MembershipView.vue`，报FileNotFoundError；产品未触及。错误摘要见 [capture-first-failure.log](capture-first-failure.log)，删掉错误工具路径后基线与全输入复核通过。精确首次失败时刻未测留空，工具错误单列，非新增产品/PC/ADR事件。

## 状态、度量与剩余边界

本轮沿原event关闭，首轮“需修改”保持；累计不同故事聊天仍2个、PC事件对仍1（S13-REVIEW-001+PC-13）、ADR适用检查仍0。原round-01报告/findings不回写，最新关闭另存 [finding-resolution.json](finding-resolution.json)，并在同一issues事件、执行规格和评审历史追加接续。消息数、个人有效分钟、等待、人工accepted_at及done后返工未测字段仍空。

所有请求/运行使用test临时库/MockSMTP；没有个人库或真实发信，审核/撤销/profile只为合法申请人分支fixture。**未执行**：A本故事人工验收/明确接受、真实1.4跨角色审核、1.6撤销联动、T-02、E1-R1—R4后续实体/角色回归、完整NFR-1矩阵；NFR-2不适用。没有真实管理员参与、全F1或全系统通过结论。

产品代码、测试和工具源码在本轮均未改，人工记录及冲刺状态未改；最终只追加评审/问题接续记录，不改done、不新增源码快照/ZIP或递归封存。实际变更边界及本轮文件指纹见 [final-checks.json](final-checks.json)、[files.json](files.json)。
