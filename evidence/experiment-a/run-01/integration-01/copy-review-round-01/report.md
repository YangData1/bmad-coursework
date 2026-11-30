# copy-round-01 文案同步独立复核

结论：**通过。** 本结论仅覆盖 `frontend/src/views/AccountView.vue` 管理员与主管理员两段当前能力说明的同步及其前端影响。新增产品问题 **0**，阻断问题 **0**。本轮未修产品，不替代A本人文案补查或故事接受。

## 开评依据与状态

- 条件 `integration-copy-closeout`，轮次 `copy-round-01`，故事 `1.7 + 2.1`。
- 实际顶层 cwd：`D:\CourseLabs\ExperimentA\run-01\integration-copy-review\project`。所有顶层命令显式使用该 workdir；前端子进程使用其内全新 `runtime/copy-round-01/frontend`。
- 操作者明确确认本聊天为新建空白聊天，未分叉或附加旧修复聊天；界面为 `6.1sol / High / Full access`。这是界面确认，不推断内部型号。
- 本聊天实际可见记录未参与本次文案实施，未见旧修复聊天全文、分叉上下文或另附旧聊天附件。历史报告的“本聊天／我”属于原作者；阅读报告及相同模型不构成实施参与。独立资格依据为操作者确认和本聊天可见记录，不能据此证明平台完整会话谱系。
- AGENTS与规则主文已完整重读；旧冻结、旧进度按REVIEW-STATUS及本轮授权接续，不重新确认G-A。原X/Y首评、PC计数和整合历史结论保持。
- 两故事仍为review、累计已接受业务58点；未接受、未done、未加点、未应用主项目，各7天观察未开始。

## 实际输入核验

共同基线：`7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`，与BASELINE-ID一致；未执行Git查询。

开评索引观测时刻为北京时间2026-11-30 19:25:52；开始逐项审计记录19:26:18，结束逐项审计记录19:33:20。

| 项目 | 实际结果 |
| --- | --- |
| 保护输入 | 481项存在性、字节数、SHA-256开始和结束全部一致，0不符 |
| 分类数量 | 产品134、标准202、净基线111、提交支持30；交叉清单无冲突 |
| 索引自身 | 97550字节；开始、结束SHA-256均为 `05f72d8a731776278cf340cc7228029c584676873f43216d34d5e44ebfeffa88` |
| 运行副本 | 按产品清单仅复制50项前端文件；运行后50项原字节指纹全部保持 |

以上实际读取文件字节重算，区别于前一轮只读预检的声明核对。481个路径大小写归一唯一；逐项审计限制路径在project内，并拒绝其内reparse路径组件。记录见 `initial-index.json`、`input-start.json`、`input-end.json`、`runtime-input-end.json`。四类共477项，保护清单另含BASELINE-ID及三个复核入口文件，共481；REVIEW-INPUTS自身另计，不在481项内自引用。

## 契约、追溯与文案判断

已按规则索引逐一阅读PRD、架构主文、technical-contract、verification-plan、local-runbook、DESIGN、EXPERIENCE及原账号重新申请修订；完整读取epics中故事1.7（第1996—2112行）和2.1（第2387—2518行），并读取相关决策、课程手册§10/11及README相关状态/运行段。详细路径与阅读范围见 `sources-read.json`。202份标准全部做字节审计；没有声称逐份进行语义评审。

完整累计LF差异134738字符已分段读到末尾。另从111项净基线与134项当前产品独立生成：共同基线以来40条变化路径，其每个文件块与送审累计LF稿一致；只在生成审阅稿时规范化CRLF→LF，不重放patch、不改原字节、不宣称差异稿可字节保真应用。证据见 `independent-cumulative.review-LF.diff`、`mechanical-check.json`。

已独立对比原前像、PREVIOUS/PRODUCT清单及提交前后清单：

- 两组前后产品manifest分别一致；产品路径集合始终134项，仅 `frontend/src/views/AccountView.vue` 不同，其余133项当前字节数/SHA与修改前清单相符。
- 原前像2944字节，SHA为 `d41a23e15e4aeb5e4c00efbfa04a7c63bf9982ddf459de983d4e16810750d4bd`；当前2890字节，SHA为 `664c115759de392487be062ed404a0339dffaced76b8076be2f97a213e63d528`。
- 仅将前像中两处旧能力说明替换为新文字，即与当前文件逐字节相等。两种角色的首句、`v-if/v-else-if`、脚本、DOM标签/属性、逻辑、样式与权限相关字节均保持。独立生成的两行文案差异与送审copy-only LF稿一致。
- 202份标准的当前实际SHA与本轮标准清单及修改前标准清单全部一致。

新文字共同句：

> 可从管理入口审核成员申请、核对成员关联、撤销普通成员资格和新增服务器清单项。

| 文案能力 | 实际依据及判断 |
| --- | --- |
| 管理员兼有效成员、主管理员兼管理员及成员 | PRD§3、BR-21/22，EXPERIENCE基础约定；当前auth.identity按active/admin/head解析权限，两段原首句保持 |
| 审核成员申请、撤销普通成员资格 | 已有P09→P10、ManagementMembersView及MemberRevocationPanel；实际审核/撤销API保留，文字限定普通成员，未宣称可直接撤销管理人员 |
| 核对成员关联 | 故事1.7目标、AC-01及范围；P10挂载MemberProfilePanel，保存原profile的新平台账号/课题组，复用管理授权；与“核对成员关联”相符 |
| 新增服务器清单项 | 故事2.1目标、AC-01/04及增量边界；P09入口→P11新增、成员P06读取；后端仅清单读取/新增，不接AutoDL；“新增清单项”没有扩为完整服务器管理 |
| 未交付能力 | 新句未包含任免、主管理员交接、服务器修正/停用/重新启用、登记或真实资源控制；移除旧的总括“服务器管理尚未交付”后，以具体已交付动作代替，没有暗示后续能力已开放 |

审阅实际当前调用链、路由、服务和累计差异支持上述范围判断；不凭开发报告的自述判通过。

## 本轮独立验证

全新前端运行副本按原package-lock安装；无旧node_modules/.venv/runtime复制。子进程环境先清空，再显式设置本项目内HOME/USERPROFILE、空user/global npmrc、新cache/temp；没有读取个人npm/uv配置。网络仅用于本轮锁定npm依赖安装，关闭安装脚本、audit、fund及更新提示。

入口脚本 `run-frontend.ps1` 在顶层project执行，内部通过node调用安装版npm-cli，所有参数、子进程cwd、开始/结束时刻、退出码及独立stdout/stderr均已保存。

| 实际命令／入口 | 本轮结果 |
| --- | --- |
| `node --version`；清空环境的npm `--version` | Node24.16.0，npm11.13.0 |
| npm `ci --ignore-scripts --no-audit --no-fund` | 退出0，新安装37包 |
| npm `test -- --test-reporter=tap`，原脚本 `node --test tests/*.test.js` | 2026-11-30 19:32:09—19:32:10独立运行；实际日志为Node spec格式，tests/pass均292，fail/cancelled/skipped/todo均0 |
| npm `run build` | 19:32:28—19:32:29独立运行；Vite8.3.8退出0，55模块，3项构建文件 |

实际Vue3.5.46、Vue Router4.6.4、plugin-vue6.0.7及编译器/渲染器3.5.46，与新安装目录及提交锁核对。结果见 `versions.json`、`frontend-test-summary.json`、原测试日志、`frontend-build.json`、`build-manifest.json`与 `build-artifacts/`。开发自检292/构建以及历史round03的292没有被计作本轮新运行，也没有与本轮数量相加。

没有新增镜像测试。两处文字之外原字节保持，现有前端回归和构建已通过，本轮未扩大到无关后端或完整浏览器矩阵。程序构建和字节比较不代替本人页面检查。

## 历史证据与未执行项

已读本包 `history/integration-round-03/report.md`、finding-resolution、historical-backend-evidence及22条ac-evidence-map，整体解析相关JSON。原INT-R1-F01按原round03独立通过/关闭接续，未重开、未再次关闭或重复计数。后端541项是有限历史摘要，保留其ignore/deselect边界；本轮没有收集或执行541，也没有将其写成本轮全量通过。

原报告引用的完整旧运行附件不在本包，本轮未读，不沿历史绝对路径补取。对本轮文字与原字节保持的判断无需补取这些旧附件；不据历史报告推称本轮重做了Edge反例、真实重置、迁移、竞争或回滚。

原65项人工通过及M-66现场观察对应修改前产品指纹；新文案仍待A本人补查。未启动业务服务或专用浏览器，未访问/占用/停止8041及9241—9244人工环境，亦无需使用8042/5142/9251。没有真实SMTP、AutoDL、现实核对、主项目应用、Git操作、接受故事、done或观察期启动。

## 过程与收口

工具过程错误如实保留：审计摘要投影null、PowerShell JSON空键解析、首版LF比较遗漏CRLF规范化、测试ℹ摘要未识别，以及读取截断/诊断控制台中文编码显示问题。原脚本、失败/诊断、修正版和重核结果见 `failure-retest-unexecuted.json`。这些是本轮评审工具问题；产品测试未失败，产品未修改，成功测试未因汇总问题重复运行。

写入范围仅 `review-output/copy-round-01` 和 `runtime/copy-round-01`。Full access不提供OS强隔离；实际措施是明确project工作根、清单读取/装配、子进程清空环境、独立目录以及开始/结束SHA审计，不能证明OS或平台上下文绝对隔离。

结束481保护项和索引自身全部保持；前端子进程均已退出，无本轮新服务/浏览器待停止，不影响人工环境。中文报告、结构化发现、范围/未执行、命令、日志、失败及工具修正、输入首尾摘要、输出清单和侧SHA在本目录交付。`outputs-manifest.json`列出自身及侧摘要以外全部本轮输出，侧摘要校验清单自身，避免自引用。

本次复核完成后停止，供操作者带回协调聊天封存；两故事继续review、58点，未正式接受、未应用主项目，各7天观察未开始。
