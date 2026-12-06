# 可携带课程演示独立评审：需修改

评审日期：2026-12-05，北京时间。由本次未参与开发的新评审聊天执行，使用已安装的 `bmad-code-review`，单人顺序检查，无子agent。结论只针对本工具和运行指南：**2项P2/medium待修改，无P0/P1发现**。未修复实现，未修改规格/故事/冲刺状态；不构成人工接受、教师复现通过、全系统无保留通过或课程完成。

## 待修改问题

### RCD-01 / P2 / medium：版本指纹遗漏前端源码，旧构建可继续被接受

- 位置：`scripts/course_demo.py:59`，特别是61行文件范围；`validated`88—90行复用该集合。对应指南 `docs/course-demo.md:62` 的“源码内容变化须另建新副本”及规格“构建/来源匹配、版本不匹配拒绝”。
- `source_files()`只指纹化backend/manage、backend/app、backend/migrations和frontend/dist，没有frontend/src、前端入口及构建输入。修改前端源码而未重建时，旧目录仍通过`validated()`，随后`serve`继续提供旧页面，无法保证正在演示的内容对应当前源码。原工具的错误提示“源码/构建版本已变化”并未覆盖这类源码变化。
- 实际补验：仅在本评审新源码目录，把`frontend/src/views/LoginView.vue`的可见h1由“登录”改为“独立评审新版登录页”，不改dist；校验仍返回0/ready。修改前后源码SHA不同，工具、构建和数据库未改。主项目从未改动。见 [frontend-source-change.json](frontend-source-change.json)、[实际命令](probe-frontend-source-change-command.json)、[输出](probe-frontend-source-change.log)。原变更样本仅留本机隔离根，测试后恢复的是本评审副本。
- 测试缺口：全文读取`backend/tests/test_course_demo.py`并用`rg`搜索course_demo/portable_course_demo/source_files及导入引用；现有115行的变化测试只改演示副本里的backend/manage.py，不会检测这类前端源码变动。已有真实Edge证据也没有改变前端源码再启动的场景。
- 修后必要补验：把前端源码及必要构建输入纳入来源核对，保持复制文件白名单与来源输入清单职责明确；在prepare后的新目录修改一个可见前端源码输入，确认旧目录在监听前拒绝且库字节不变，再以重建并新prepare的目录验证正常启动。无需重跑全业务套件。

### RCD-02 / P2 / medium：预期启动故障落到未捕获堆栈，缺少一致恢复提示

- 位置：`scripts/course_demo.py:250`及257行异常边界；元数据类型问题另涉及78—99行。对应用户要求“失败时有可操作的提示”和规格中的错误配置/不完整目录明确失败、保留现场。
- `application()`会抛出原应用的`ConfigurationError`、`MigrationError`或`sqlite3.DatabaseError`，而main仅捕获DemoError/OSError/ValueError；`validated()`也没有先验证JSON顶层是对象，数组等会抛TypeError。这些已展示可达的输入均直接输出Python堆栈，没有工具约定的“课程演示拒绝”、保留现场/另建目录提示。无效SECRET_KEY错误还沿用原应用“配置随机秘密”的提示，未解释本工具应保留旧副本后重建。
- 实际补验：从本评审的新虚构目录分别复制三份，令SECRET_KEY为明确虚构的`short`、令数据库为虚构损坏哨兵、令course-demo.json为`[]`。三次均返回1，但出现未捕获的ConfigurationError、sqlite3.DatabaseError、TypeError。见 [配置故障](probe-invalid-secret.log)、[数据库故障](probe-damaged-db.log)、[元数据故障](probe-bad-metadata.log)及各自`-command.json`。
- 影响边界：均拒绝启动，未发现因此读取个人库、发信、越权或覆盖数据。本项是面向教师操作的故障处理缺陷，不报告为权限绕过。
- 测试缺口：现有110行只测缺文件、125行只测额外SMTP键，未覆盖上述三类预期启动错误。
- 修后必要补验：在工具边界有针对性地处理这些已验证故障，输出非秘密原因及“保留现场、另建新目录”的明确操作；补三类子进程断言，要求非零、无Traceback、未监听、旧目录保持。不要捕获后假装启动成功或自动重置旧库。

## 真实基线、范围与完整差异

- 当前分支main，HEAD `5f9d499403d66078275ed6ca05dff640e671a13b`，索引SHA256 `dc20fd3c3ac8e066750d58b22454de55959fcf1f7472a19cc25e4dbadde5dc2a`。
- 先完整读取根AGENTS.md、项目规则主文、指定请求、规格/批准稿、开发报告/矩阵/失败历史和交付清单；读取原运行/技术/验证合同、相关引导/角色/共享实现、全部新增工具与专项测试、README顶部和指南，并核对五项人工修改现有审计与导航。
- 交付69文件全部指纹匹配；基线清单537受保护文件、既有135个非排除未跟踪文件均无漂移。全工作区差异索引指向的1,476,705字节patch存在且摘要匹配。已核对候选完整六文件差异及既有跟踪差异，新增源码/测试均全文检查，未只审HEAD。
- 候选patch为六文件、622行新增/3行删除；其中README差异以工具开发前的未提交README为起点，**不冒称六文件patch就是HEAD以来全部差异**。实际HEAD以来跟踪差异另存 [tracked-diff-at-review.patch](tracked-diff-at-review.patch)，原全工作区索引和既有文档指纹另外核对。
- 版本快照：[reviewed-delivery-manifest.json](reviewed-delivery-manifest.json)、[reviewed-candidate.patch](reviewed-candidate.patch)、[初核](preflight.json)、[终核](final-audit.json)。本次仅新增本目录证据，既有材料与失败历史保持。

## 实际验证与复用范围

| 项目 | 结论及证据 |
| --- | --- |
| 新目录安装、构建、prepare | 独立从该HEAD提取运行所需源码并叠加四份候选文件，新.venv/node_modules，按指南实际uv锁安装、npm ci、build、Unicode/空格相对路径prepare。不是重新完整clone；完整clone/长路径证据复用原run-01。命令/cwd/返回码见`independent-install-*`、`canonical-build-*`、`canonical-prepare-*`。 |
| 构建及来源一致 | 首次提取因评审遗漏字节选项产生CRLF差异，保留原false；按`git -c core.autocrlf=false archive`修正后，前后端源码/迁移无差异，工具和测试相同，三份构建逐字节匹配交付。见[canonical-source-check.json](canonical-source-check.json)。 |
| 专项12项 | 首次新目录12/12；修正源码字节提取后相关12/12再次通过。分别见`independent-targeted.xml/log`、`canonical-targeted.xml/log`；不是24个不同场景，不扩大为全业务验收。 |
| 四账号、共享与权限 | 独立HTTP核对head/admin/member登录及甲上2条共享计划、pending共享403且不带data；非head的head专属读取403、缺CSRF为422，普通demo/邮件未配置。最终同字节版本见[canonical-http-corrected.json](canonical-http-corrected.json)。 |
| 原业务与唯一head | 静态确认原注册/CSRF/MockSMTP/申请/CLI引导、审批/任命/登记API，无SQL提权fixture。独立补验重复bootstrap HEAD_EXISTS、直接降级head409、撤销head403，整个虚构库字节不变，见`probe-head-protections-corrected.*`。 |
| 个人环境和邮件隔离 | 只在新源码副本创建虚构instance/.env/库哨兵并注入完整假的数据库/SMTP/应用秘密环境，准备成功；文件访问审计与网络连接硬拒绝无触发，错误数据库未创建。见`probe-isolation-sentinels.*`；原专项另验证SMTP构造器/其他SQLite目标拒绝、错误SMTP配置拒绝。没用任何真实秘密。 |
| 重复prepare、路径保护、文件变化 | 独立12项验证已有目录全部文件字节不变、仓库内/祖先/UNC/联接写前拒绝、占用端口保留、缺文件/副本文件变化/SMTP配置拒绝。RCD-01为额外发现的来源覆盖缺口。 |
| 重启、冲突和停止 | 首个评审运行副本同端口停止后重启，再次四账号HTTP及库字节保持；实际冲突启动返回1、原服务仍HTTP200。最终精确同版另以18466启动成功。三次均向本次PTY发送真实Ctrl+C，宿主退出1单列，18465/18466/18467独占重绑成功。见[final-audit.json](final-audit.json)、`independent-stop-first.json`、`independent-port-conflict.json`。 |
| 真实Edge与默认端口 | 复用并读取同版本开发Edge首次/重启JSON、脚本及Member/Pending截图，核对虚构标识、2条计划和pending无资格；8000冲突/8001换端口及新PID证据保留。本评审未再驱动Edge；独立HTTP不称为新的浏览器操作验收。 |
| 教师指南 | README顶部唯一当前入口、Windows/工作目录/安装构建/prepare/credentials/serve、localhost网址、四账号及数据、Ctrl+C/端口替换、未提交候选取得边界均明确。错误处理受RCD-02限制。未提交工具不会随单独检出旧HEAD自动取得，文档已经明示，不误报为新增缺陷。 |

独立安装使用空的npm用户/全局配置及独立缓存、uv --no-config；首次仍需依赖源可达。所有虚构运行目录、随机口令/密钥/数据库和原构建样本只留本机隔离根，不进入本报告或附件。评审目录秘密扫描为零；没有读取个人凭据、个人数据库或原始完整会话JSONL，没有真实邮件、AutoDL、录屏、暂存、提交或推送。

## 失败与评审方法边界

技能默认并行子agent及问题数量下限按用户明确要求覆盖：四种检查视角在本聊天顺序执行，不称为四名独立评审者，不凑问题数量；人工门禁和故事状态自动修改也按本次只评审要求跳过。两个问题均以实际可达输入补验后定为medium/patch，修复动作留给原开发聊天；无decision-needed/defer项。技能on_complete解析为空。

开发F01/F02/F03与原XML/编码/PTY退出口径均完整保留，另独立读取XML摘要。评审自身的错误断言、拒绝JSON读取、首次换行提取偏差和canonical口令命令路径错误，也全部保留修前脚本、原失败命令/日志与另标签重测，详见 [reviewer-failure-history.md](reviewer-failure-history.md)。没有用末项PowerShell返回0掩盖前项失败，也没有将评审脚本错误归为产品缺陷。

未列为问题的核对：1）PTY宿主1不等于服务未停，独占重绑反证；2）待审账号role=member而membership_status=none不意味着获成员资格，实际共享403；3）MockSMTP只用于准备，正常demo明确邮件未配置，不能替代历史真实QQ收信；4）候选未提交是已披露交接条件，不据此要求本次Git写入。未发现可证实的权限/唯一head绕过，不作穷尽安全证明。

## 交回原开发聊天

将本报告路径带回原开发聊天处理RCD-01/RCD-02；修复后以新指纹交接，保留本轮“需修改”及全部历史，再针对两个问题补验和独立复核。暂不安排录屏、人工接受或标done；不用机械重跑1099后端/619前端及20条故事人工验收。

五项人工修改保持原审计：修改事实已补证，D-027/082当时理由未述，D-056仅“这样子更好”，不声称五项评分要素全齐，不新增否决凑数。O26保持 **open/root-cause-unknown**，D-222仅当前课程版本剩余风险接受；D22既有closed/verified保持。实验A仍等待 **2026-12-07 19:56:03北京时间**，不提前结算、不重做X/Y。原接受、故事点、规则、冲刺及实验状态均未更改。
