# 1.7 + 2.1 整合候选：首轮独立评审

**结论：需修改。当前发现 1 项 P2 产品问题，未修复、未关闭。** 这是2026-11-30本聊天新执行的整合首评，不替代人工接受，也不覆盖实验X/Y原首评及复验历史。

## 开评依据及边界

首次工具开评时刻为 **2026-11-30T11:53:04.2413097+08:00**；实际cwd为 `D:\CourseLabs\ExperimentA\run-01\integration-review\project`。操作者已在正式授权消息中真实核对界面 **6.1sol / High / Full access**，本轮据此接续，不从内部自述猜型号。旧G-A及外部整合授权不重问。

基线 `7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`，条件integration，故事1.7及2.1。完整标准202项、提交封存877项、产品133项、baseline/code111项、保护输入880项；最终来源按本地状态接续delivery-01-final。source-inputs/X、Y是已明确提供的最终产品子集，本轮允许读取；分别独立复核其118项和125项快照，没有访问原外部X/Y或错误打包目录。

可见输入为本聊天指令/界面核对、本地规则与正式契约/决定、净baseline、两方最终产品子集、候选代码和脱敏开发材料，以及本轮新运行证据。没有自动取得旧聊天全文/附件。开发报告只作待核验声明，原规划reviews仅历史溯源，不成为本轮结论来源。AGENTS/project-context中的旧冻结/进度按REVIEW-STATUS接续，不改批准标准。

Full access不是强隔离。本轮采用显式cwd、本project路径边界、只读保护清单及开始/结束摘要、测试收集期隔离、新虚构配置/MockSMTP、专用浏览器配置与自有进程清理。依赖/系统解释器及Edge作为执行工具使用；没有沿报告的历史绝对路径补材料。没有操作系统级的全进程/浏览器绝对网络或文件隔离证明，不据Full access宣称强隔离。没有外网检索、真实SMTP/AutoDL或个人配置/凭据/数据库访问。

## 输入完整性和三方差异

开始与结束均独立重算880项SHA-256/字节数、202标准及877提交子清单；清单路径唯一、在本project内、无链接越界，全部相符。REVIEW-INPUTS自身开始/结束均为：

`62c3fa295f0c2aee22a2a05cb6a4b6fb3c256eb48a6fab065b0bfee7b2cffb61`

证据：inputs-start.json、inputs-end.json。全部保护输入保持原字节，不仅核对清单声明。基线111项实际文件与送审133项产品集合生成完整差异，38项新增/修改路径，无产品删除；完整差异已逐段读取，见baseline-to-integration.diff、product-changes.json。

两共同路径独立核对：工厂同时注册member_profile/servers、保留CSRF、请求ID、no-store、启动/schema/head及API/静态错误防护；CSS同时保留X宽屏sticky导航和Y清单样式，既有tokens保持。单方router/App/P09/P10/P11/P08、共用auth/API、profile审核读写/独立唯一、迁移与锁也已追调用链。0001—0005与基线、0006—0007与Y原字节保持；依赖锁未变化。

132项原合并决策中一项测试适配后摘要未同步：test_member_profile.py原X“无servers表”阶段断言已改成“servers存在且不变/为空、无registrations”。这一差异在开发report.md第14行披露，本轮独立审查确认是合理阶段前提更新，原身份/其他表断言保留。最终133项product-manifest和保护清单匹配，故作为材料清单滞后记录R1-M01，不误计产品缺陷。另一个新文件为4用例整合测试。详见three-way-independent.json、common-paths.diff、adapted-X-test.diff。

## 产品发现 INT-R1-F01（P2）

**选择成员资料前未核实当前身份，旧管理内容在拒绝响应等待期间仍显示。**

位置：`frontend/src/member-profile.js:72—75`，进入`readTarget`后第61行直接发送资料GET；`MemberProfilePanel.vue:13`绑定选择操作。`allowed()`只看前端旧身份，auth.check仅在错误响应之后或其他刷新/保存路径执行。

触发：合法管理者保持P10前台；另一独立匿名上下文用新虚构库/MockSMTP完成真实找回密码；原管理页点击另一成员“核对并修改关联”。本轮实际Edge观察请求先且仅为 `/api/management/members/profiles/3`，服务端已返回401；受控延迟该拒绝响应时，profile资料列表仍可见，DOM有5行，未调用context。释放响应后才清内容回P01提醒。独立Node故障反例另验证：资料读取网络失败后仍无context调用，auth保持authenticated，旧列表2行保留。

原契约：PC-08、正式AC-1.7-09/AR-13/UX-DR25、technical-contract §3.2第75行、EXPERIENCE第139行，要求操作前核实身份、核实期间不显示旧敏感内容、失败可重试。应先context、立即隐藏管理内容；重置失效后不发目标业务GET。

影响限于操作前核实及旧页呈现；后端正确拒绝新数据，未观察到新的未授权数据返回或业务写入，不将其夸大为服务端越权。网络失败路径会继续显示未重新核实的旧管理列表。建议补显式选择/读取的身份核实并保留目标代次及晚响应保护；**本轮未修改产品**。

证据：profile-preflight-probe.mjs/json/log；counterexample-edge.py/log；artifacts/counterexample-edge/result.json及preflight-missing.png。Node命令退出1代表契约反例成立；Edge退出0代表成功复现问题，不是问题通过。仅按“同一产品事件 + PC-08”记一次；引用AD-4/AR/UX不重复计事件。该代码来源X，本轮仍不回填X首评或原实验PC累计2。

## 独立执行结果

| 项目 | 本轮实际结果及限制 |
| --- | --- |
| 原锁安装 | 新.venv：Python3.14.5/SQLite3.50.4、uv0.13.9；npm ci新装37包，Node24.16.0、原前端锁；未复制旧环境或升级锁 |
| 后端约定回归 | 收集542，1指定deselected，**541 passed**；另ignore整个test_git_checkout.py。302.29秒是工具测试墙钟，不是个人投入 |
| 前端/构建 | **284 passed**，无失败/跳过；Vite8.3.8生产构建成功，3项dist产物单列摘要 |
| 并发原始留证 | 另重复4项已通过用例，不加到541。同profile旧版/不同profile争键均200/409；同名清单201/409、不同名201/201；屏障重叠、两个连接及第三读核对保存值/版本/元数据 |
| 故障与锁 | profile和清单中段故障完整回滚、忙碌503、锁后资格/角色/登录版本/目标版本及争键重验在本轮回归实际执行 |
| 空库/v6 | 空库初始化/重复、v6→v7备份/历史服务器字段回填/原账号-profile-head/外键/幂等测试实际通过 |
| v5真实前序库 | 从本地111净源码另建8个虚构账号，经注册/申请/合法bootstrap/审核/撤销等业务构造v5库；新备份升级v7，原所有表/历史保持、备份逻辑快照相等、外键/幂等及两模式旧登录通过 |
| 前序及交叉 | 新smoke/profile-runtime及整合测试实际执行资料→邮箱→密码→清单、两旧登录拒绝/他人对照、真实1.6撤销→原账号重申重审，原ID/profile/head/资格角色保持 |
| 实际Edge/HTTP | **Edg/158.0.4370.45**，独立headless/new配置与隔离上下文；demo Waitress8041、development Waitress5041+Vite5141，每模式12个资料/整合步骤、24项清单检查、4项清单重启检查通过；计数单位不与pytest相加 |
| 可操作性/失败 | 1280×720/100%、1440、900及清单640；Tab/标签/焦点/44px控件，未保存/取消、字段拒绝、未知响应仅GET核对不重放、context失败不误报撤销、晚响应丢弃、真实撤销清理有新证据；显式资料选择场景另发现F01 |
| 长服务器补验 | 两端实际保存并显示超长全名/说明及HTML特殊字符；1280/1440/900/640无整页横溢，文本完整且不执行脚本。首次截图定位不准保留，02新目录补拍并读图核对 |
| 对比与截图 | 7组常用实际tokens对比满足各自目标；抽查profile1280/900、清单管理/成员、长服务器截图。属于本轮抽查，不宣称完整无障碍认证或A本人检查 |
| 真实进程重启 | 两模式实际停止并重启Waitress/Vite，保留浏览器Cookie，profile/清单ID/状态/版本/UTC毫秒→三位Z→北京时间持久化与深链接通过 |
| 结束清理 | 各工具finally停止本组服务及专用Edge；8041/5041/5141/9241全空闲，未终止未知进程；结束摘要保持 |

自动测试、运行工具和开发报告不作为单一终点；本轮另追代码、独立生成差异、检查测试构造与两侧字节、运行实际前序/HTTP/Edge，并新增可复现反例。复用送审运行工具含independent_review:false等开发期固定标签，原样保留；本轮证据身份由本聊天授权、commands时刻/新cwd/新数据来源决定，没有将旧开发JSON改名当独立执行。

## 未执行、过程偏差与接续

明确排除 `--ignore=backend/tests/test_git_checkout.py` 与 `--deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints`，前者涉及Git暂存，后者缺Git历史。**不称全量通过。** guard-probe正文含project外路径，本轮未调用；测试自带收集期隔离及虚构副本防护实际运行。

本轮工具路径错误、终端编码/截断、截图定位补验、合并清单滞后与产品反例分别保存在failure-retest-unexecuted.json，失败/原截图未删除。原过宽复制/清理被拒事件仅按送审材料溯源披露，原错误目录未访问，不能据开发报告宣称其已清理或无误。

A人工验收/正式接受、精确聊天ID、个人投入/等待分钟缺测均为空，不能由本轮时钟/测试时间估算。现实跨组联系/核对、真实SMTP和AutoDL没有执行。未来登记与P07、各终态归属保持、清单修正/停用/启用、真实任免/交接及完整NFR-1/NFR-2继续原范围接续，不预建、不提前写通过。清单/profile并发不能代替登记NFR-2。

整合首轮总体需修改；2.1当前适用断言未发现待修改问题，1.7-09失败且1.7-10整体结论受其保留。22项映射见ac-evidence-map.md/json，规则/ADR范围见rule-evidence-map.md/json。未接受、不done/加点、仍58点、7天观察未开始；不关闭原实验问题，不应用主项目，不Git写入。完成后停止，由操作者转贴协调聊天机械封存。

## 交付入口

- findings.json：唯一产品发现、契约/行号/触发/影响/证据及去重边界。
- session.json、commands.md/jsonl、各命令.log、backend-junit.xml、testcase-index.json：本轮来源、时刻、cwd、版本及实跑结果。
- ac-evidence-map.md/json、rule-evidence-map.md/json、failure-retest-unexecuted.json、visual-check.json：适用断言、未执行及限制。
- inputs-start.json、inputs-end.json：独立输入开始/结束逐文件摘要；new-artifact-inventory.json单列依赖/构建/runtime，不当输入污染。
- artifacts/及artifact-origins.json：本轮公开新运行证据，不含数据库、随机虚构密码/验证码/密钥、浏览器配置或依赖环境。
- output-manifest.json及output-manifest.sha256：最终公共输出封存清单及侧摘要，清单自排除自身、侧摘要与验证回执seal-check.json，机械验证见该回执。
