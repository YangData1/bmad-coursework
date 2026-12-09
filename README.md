# 跨课题组服务器资源使用登记与协调系统

## 课程提交说明（2026-12-09）

本节说明本人和BMAD智能体的交互过程、最终文件结构及成员名单。[readMe.docx](readMe.docx)与本节内容一致，仅排版不同；Word不包含下方历史README原文。历史原文保留原时点。

### 一、小组成员名单

| 姓名 | 学号 | 组内角色 | 主要职责 |
| --- | --- | --- | --- |
| 阳清 | 2601020040 | 组长、唯一成员 | 提供真实需求，批准范围及取舍，进行人工操作与接受，核实材料并承担最终交付责任。AI协助规划、代码、测试及证据整理。 |

本项目为单人小组作业。早期“A”“本人”均指阳清；BMAD及AI评审不计为小组成员。

### 二、完成项目与交付入口

项目名称：**跨课题组服务器资源使用登记与协调系统**。解决共享服务器使用计划不透明、跨组账号难找联系人和协调困难的问题，提供账号/成员资格、服务器登记、管理职责交接三类业务。

正式范围为3史诗、20故事、264项AC；20故事均已正式接受并done，累计162点。已实现注册登录、成员申请审核、账号查找与资料维护、换邮箱/找回密码、共享计划、本人登记创建/更新/结束、服务器管理及管理员任免/唯一主管理员交接。系统不自动控制AutoDL，登记不等于实际资源空闲。

- [GitHub仓库](https://github.com/YangData1/bmad-coursework)：源码、BMAD产物及脱敏证据；公开访问待确认。
- [视频发布区](https://github.com/YangData1/bmad-coursework/releases)：本人确认已发布20分53秒原片，外部访问待核。虚构账号与模拟验证码不代表真实投递，不冒称10分钟版。

### 三、本人和BMAD智能体的交互过程：规划与拆分

**1. 需求澄清与产品简报。** 本人描述共享服务器登记、跨组沟通及账号找人的实际需求。AI通过逐轮提问整理问题、目标用户、成功标准、范围与假设；本人确认范围，2026-11-20批准产品简报。产物位于`_bmad-output/planning-artifacts/briefs/`。

**2. PRD与业务规则。** 本人逐项核对AI提出的角色、流程和异常边界，实质补充主管理员任免、找回密码不得与当前密码相同等要求；AI按批准结果更新15条FR、2条NFR及业务规则。PRD于2026-11-21批准，后续变更保留独立修订。产物位于`_bmad-output/planning-artifacts/prds/`。

**3. UX和架构取舍。** 本人确认页面、交互和视觉方向，并修改身份变化提醒等方案。AI整理DESIGN、EXPERIENCE，以及Vue 3、Flask分层单体、SQLite、签名Cookie/当前权限核验和SMTP边界；形成AD-1—AD-7，记录备选、选择和未采用理由。产物位于`ux-designs/`及`architecture/`。

**4. 史诗、故事与实现规则。** 本人逐条确认故事目标、AC和边界，AI将范围拆成3史诗20故事、264项AC，建立两轮冲刺与状态文件，并整理PC-01—PC-16实现规则。规则引用正式契约，修改需要批准。产物为`epics.md`、`implementation-artifacts/`及`project-context.md`。

### 四、本人和BMAD智能体的交互过程：实施、评审与复盘

**5. 逐故事开发和独立聊天评审。** 开发聊天按已批准规格实现并自检，停在review；本人将评审请求交给未参与开发/修复的新聊天，AI顺序评审并留证。发现问题后返回原开发聊天修复，再交原评审复验。本人依据指南实际操作、反馈并明确接受后，故事才同步done。这里的独立评审仍由AI完成，不称为另一位真人。

**6. 记录人工取舍和失败闭环。** 人工决定记录在根`decision-log.md`，现有D-001—D-224共224条。开发失败、首评需修改、修复和重测不相互覆盖。关键规划对话保留四会话19条用户可见消息摘录、原行号及指纹，不冒充完整聊天导出。五项实质修改如下；部分当时理由不足，保持原样。

| 决定 | 本人对AI输出的实质修改 | 当时理由/证据边界 |
| --- | --- | --- |
| D-027 | 找回密码时拒绝与当前密码相同 | 本人当时未另述理由。 |
| D-029 | 增加主管理员及任免机制 | 说明管理响应及人员离任的业务需要。 |
| D-056 | 三种身份变化统一回登录页提醒 | 理由仅“这样子更好”；降级仍可免密码继续。 |
| D-082 | 密码最低8字符且禁止纯数字 | 本人当时未另述取舍理由。 |
| D-103 | 本人先释放自己的实例/容器，再结束登记 | “不能一直占用着”；不由系统自动释放资源。 |

详见[五项人工修改导航](evidence/course-delivery-audit/2026-12-05/human-change-navigation.md)及[关键聊天摘录索引](evidence/course-delivery-audit/2026-12-05/conversation-evidence/index.json)。产物与验证可定位，不把AI自行发现/修复算作本人否决，也不补造当时理由。

**7. 实验、系统验证和收尾。** 本人与AI按真实记录比较实验A的完整规划组X和干净口述组Y，保留首评差异与修复过程；D-224确认共同截止为2026-12-06 17:05:02北京时间。这是开始观察后的提前截断，原7天方案保留，缺测不填0，不推算规划净收益。随后汇总FR/NFR、跨故事、备份恢复、冷检出与运行证据，两轮冲刺及三史诗回顾收口；O26以已知风险继续保留。

### 五、最终项目文件结构

以下说明课程交付的主要目录和职责，省略大量逐轮证据单文件及工具内部文件；不是将本机缓存、依赖、个人数据全部上传。

```text
bmad-coursework/
|-- README.md / readMe.docx       阅读入口/课程Word说明
|-- decision-log.md              人工决定、修改和批准记录
|-- retrospective.md             两轮回顾、度量与实验结论
|-- KNOWN-LIMITATIONS.md          O26等已知限制与恢复办法
|-- AGENTS.md                    项目规则加载入口
|-- pyproject.toml / uv.lock      Python依赖与锁
|-- _bmad/ / .agents/skills/      BMAD工作流及技能入口
|-- _bmad-output/
|   |-- project-context.md       技术栈、16条规则与完成定义
|   |-- planning-artifacts/      简报、PRD、UX、架构、史诗
|   `-- implementation-artifacts/ 规格、冲刺计划/状态、回顾
|-- backend/
|   |-- app/api/                 HTTP接口、输入与响应
|   |-- app/services/            业务编排、权限和事务边界
|   |-- app/data/                SQL访问与持久化
|   |-- app/infrastructure/      邮件等基础设施
|   |-- migrations/              0001—0008编号SQL迁移
|   |-- tests/                   后端、并发与异常测试
|   `-- manage.py                配置、初始化、运行和维护CLI
|-- frontend/
|   |-- src/{views,components}/  页面及共用组件
|   |-- src/*.js / styles.css    状态、接口、路由与样式
|   |-- tests/                   前端模型与交互测试
|   `-- package*.json            前端依赖与锁
|-- scripts/                     已交付构建/复现/验证工具
|-- docs/course-demo.md          全新机器虚构演示指南
`-- evidence/                    验收、评审、实验及运行证据
```

`evidence/`下：`acceptance/`为逐故事AC和本人接受；`reviews/`为独立评审/复验；`sprints/`为两轮评审回顾；`experiment-a/`为X/Y与结算；`system-verification/`为需求矩阵、恢复和冷复现；`course-delivery-audit/`为课程核对及聊天导航。可沿这些路径追溯代码、评审和人工接受。

虚拟环境、node_modules、dist构建产物、数据库/备份实体、个人配置、凭据、缓存及私有演示入口不作为课程源码交付。视频放同一仓库的Release附件区，原片不经普通Git提交。

### 六、复现、AI声明与已知边界

技术栈种子：Python 3.14.5、Flask 3.1.3、Vue 3.5.46、SQLite；依赖以`uv.lock`和`frontend/package-lock.json`为准，Windows操作详见[运行指南](docs/course-demo.md)。新增模拟收件箱工具、录制指南及私有副本不纳入本次交付。从源码根目录按顺序执行，遇错即停；演示目录必须是仓库之外、尚不存在的新目录：

```powershell
uv --no-config sync --frozen --group dev
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -B scripts\course_demo.py prepare --directory ..\course-demo-01
.\.venv\Scripts\python.exe -B scripts\course_demo.py credentials --directory ..\course-demo-01
.\.venv\Scripts\python.exe -B scripts\course_demo.py serve --directory ..\course-demo-01 --port 8000
```

服务就绪后访问`http://127.0.0.1:8000/login`，使用本机生成的虚构账号口令；原启动终端Ctrl+C停止。无需BMAD即可运行应用。该已交付复现流程准备四个虚构账号，正常运行不提供交互模拟收件箱或真实SMTP；网页真实发码另需本人配置，不能把视频中的模拟收码误认为实际投递。构建需本机生成，首次安装需要依赖源网络。

本项目使用Codex和BMAD，BMAD版本记录为6.12.1；本人声明主要使用`6.1sol`，已核对四段规划会话字段为`gpt-6.1-sol`。历史CLI版本与桌面UI版本不同，未核实的精确版本不猜测。AI参与需求、架构、UX、故事、实现、测试和材料整理；范围批准、实质取舍、人工操作及最终提交责任由阳清承担。

O26继续`open/root-cause-unknown`：身份核实异常可能中断操作、清理未保存草稿；恢复需先核对当前身份和原ID已保存结果，再手动重填，不自动重放。D-222仅本次课程有保留接受，不是根因已解决。五项理由质量、实验缺测及外部真实使用者验证的边界继续披露；本说明不代替教师评分。历史失败和旧阶段文字保留原时点。

### 七、本次老师提交要求对应

| 老师最新要求 | 本文对应内容 |
| --- | --- |
| 说明本人和BMAD智能体交互过程 | 第三、四节：逐阶段输入、本人判断、AI产物及开发评审闭环。 |
| 说明最后完成项目的文件结构 | 第五节：源码、BMAD、依赖和证据目录及职责。 |
| readMe中有小组成员名单 | 第一节：阳清，2601020040，组长/唯一成员及职责。 |
| 提供Word格式readMe | 根目录readMe.docx，与本节同源排版。 |

---

## 历史README原文（保留至2026-12-06的各阶段记录）

以下保持已提交README正文的原字节与历史时点。早期“尚未实现/待验/未录制/继续观察”等表述由上方当前说明及后续接受记录接续，不作为当前结果；视频发布结果与仓库公开性以实际外部访问核对为准。



## 2026-12-06当前接续：实验A已结算，视频后移

A本次明确要求先结算、视频以后再交。D-224以 **2026-12-06 17:05:02北京时间**为X/Y共同实际截止，[最终报告](evidence/experiment-a/run-01/settlement-2026-12-06/report.md)及机器结果已形成。原7天方案保留，本次是开始观察后提前截断，未完成7天；返工计数因完整覆盖不足保持缺测/null，会话及投入缺测，不计算规划净收益。原首评X1/1、Y0/1和失败/修复历史不改。

[文稿内容](evidence/recording-preparation/2026-12-06-content-final/storyboard-content-final.md)已据真实结算定稿，正式视频/音频、字幕成片校时和Git上传未完成；视频不再是实验结算前置。下方旧“继续观察/待确认截止”等是本次决定前的记录，以本段和最终报告接续，不回改旧审计。O26仍open/root-cause-unknown。


**当前运行入口：[评审机器虚构演示指南](docs/course-demo.md)。** 原评审第二轮已确认RCD-01/RCD-02均closed/verified、新增待修0；[独立复验结论](evidence/reviews/course-demo/round-02/report.md)仅限复现工具。当前进入[录屏准备](evidence/recording-preparation/2026-12-05/storyboard.md)，尚未正式录制，不表示本人接受、教师机器或课程验收通过。首轮需修改及失败原件保留，请不用下方历史阶段初始化命令。

## 2026-12-06交付准备接续

本批先整理本机已补齐材料，未暂存、提交或推送；[交付准备台账](evidence/delivery/course-closeout-2026-12-06/README.md)区分已核对、待定稿和继续保留的缺口。当前GitHub基线仍为5f9d499，本机新声明、关键消息摘录、收尾和复现工具不冒称已上传。

教师原课件第32—33页要求10分钟演示/录屏，没有要求逐项录完所有功能。视频以规划、架构取舍、人工修改、迭代、验证及实验复盘为主，配一段核心业务闭环是项目建议；完整点击指南仅作备用素材，不新增必交项。实验A继续观察，共同实际截止仍待A明确确认，不因本批盘点或日期变化自动结算。

## 当前交付状态（2026-12-05）

代码基线为 `5f9d499403d66078275ed6ca05dff640e671a13b`，main，标题 `test: validate system delivery and document O26 risk`。20条故事162点全部正式接受；D-223已确认第二轮结束、三史诗及回顾done，三个回顾结论均为accepted-with-open-items；R1—R3效果已复核并done。本轮新增收尾与课程材料仍在未提交工作区。

O26保持 **open/root-cause-unknown**；D-222仅接受当前课程版本剩余风险，不等于修复、生产适用或全系统无保留通过。D22已独立closed/verified。实验A继续观察：待复现评审/必要修复、最终材料和录屏准备就绪后，先展示收尾清单，再由A明确确认X/Y共同实际截止及结算；不立即结算，也不固定因12月7日等待。原7天方案/12月7日19:56:03保留历史，若提前截断须披露局限，见[最新澄清](evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md)。10分钟视频尚未录制，不宣布课程交付全部完成。

| 当前入口 | 用途 |
| --- | --- |
| [当前虚构演示运行指南](docs/course-demo.md) | 无原作者路径/个人库/SMTP依赖；[开发自检及待评审范围](evidence/course-reproduction/run-01/report.md) |
| [课程要求核对](evidence/course-delivery-audit/2026-12-05/requirements-checklist.md) | 教师原页、用户例外、证据与缺口 |
| [课程总回顾](retrospective.md) | 两轮结果、个人反馈、度量及实验A阶段结论 |
| [第二轮正式收口](evidence/sprints/sprint-2/closeout.md) | D-223及三史诗accepted-with-open-items依据 |
| [系统验证矩阵](evidence/system-verification/2026-12-05-02/system-verification-matrix.md) | FR/NFR/跨故事与同版本证据复用 |
| [实际冷复现记录](evidence/system-verification/2026-12-05-02/README.md) | 完整检出、锁安装、空库引导、两模式/重启及恢复的真实执行 |
| [已知限制](KNOWN-LIMITATIONS.md) | O26影响、不确定范围及有证恢复办法 |
| [五项人工修改导航](evidence/course-delivery-audit/2026-12-05/human-change-navigation.md) | 五字段核对、具体缺口、关键摘录与本机原件位置；详证另链审计 |
| [10分钟录屏提纲](evidence/course-delivery-audit/2026-12-05/recording-guide.md) | 待本人录制的内容顺序，不是已录视频 |

## 单人职责与AI使用声明

本项目由A单人承担真实需求提供、范围与取舍决定、人工操作验收、课程材料核实和最终交付责任；不编造多人分工。AI协助需求/架构/UX/故事拟稿、代码与测试、证据整理和操作指导。技术评审使用新的未参与开发/修复聊天按实际参与关系记录；仍由AI完成，不称为另一位真人。AI自检不替代A操作、教师验收或现实用户效果。

A本次对除已证实验A工具/模型外是否使用其他工具回答“只使用了这一个”，按本人声明记录为 **Codex / 6.1sol**。四段已核实的规划原会话turn_context模型均为`gpt-6.1-sol`；实验A界面6.1sol、High、Full access由A当时核实，不外推所有会话设置。工具版本字段可核实为Codex Desktop会话CLI `0.169.1`与`0.171.0-alpha.13`；这是运行时字段，不冒充桌面UI版本；未核实的宿主/UI精确版本不猜测。BMAD版本记录为6.12.1，见本README历史环境部分。AI参与范围不因只用一个工具而缩小。[关键会话原文摘录及指纹](evidence/course-delivery-audit/2026-12-05/conversation-evidence/index.json)保留原AI建议、本人回复与消歧，非完整会话导出。

## 当前运行与复现说明

已验证环境种子为Windows、Python3.14.5、uv0.13.9、Node24.16.0/npm11.13.0和Edge；依赖以`uv.lock`与`frontend/package-lock.json`为准。实际冷复现用全新`.venv`/`node_modules`，执行`uv --no-config sync --frozen --group dev`、`npm.cmd --prefix frontend ci`、`npm.cmd --prefix frontend run build`，逐字节核对构建；完整命令和退出码在上述冷复现目录的`*-command.json`。历史复现当时是bb6ef6a加已评审D22补丁，当前5f9d499已收录对应代码，不能将旧证据改称本次新跑。

**当前迁移为0001—0008**（最后为`0008_usage_registrations.sql`）；不沿用下文历史“0001—0005、0006_probe为下一版本”的说明。D22真实检出测试已独立修正/关闭，原失败保留。Windows长路径曾真实失败，重试仅对单次Git命令使用`core.longpaths=true`，不更改全局配置。

本次新增`scripts/course_demo.py`提供prepare/credentials/serve。准备仅接受仓库之外全新普通本机目录，复制必要应用后执行原配置/0001—0008迁移、MockSMTP注册验证、申请、CLI唯一head及原API审批/任命/共享登记；运行为普通demo模式，邮件仍未配置。没有个人配置/数据库复制或真实发信。明确虚构的4账号/2服务器及启动、网址、Ctrl+C停止/端口占用处理均见顶部指南，不用旧本机路径脚本替代。

首轮[开发自检及失败历史](evidence/course-reproduction/run-01/report.md)、[独立需修改](evidence/reviews/course-demo/round-01/report.md)及[修复](evidence/course-reproduction/fix-01/report.md)均保留。原评审[第二轮](evidence/reviews/course-demo/round-02/report.md)独立关闭两项；录屏准备前再次核对104文件、44输入、4产物与复验版本完全相同，见[版本核对](evidence/recording-preparation/2026-12-05/version-preflight.json)。随后只接续当前说明/状态，不改运行源码或构建。规格仍in-review，不自动标done或推定本人/教师验收。旧业务/NFR与20条本人接受复用，不重验收；不操作个人库、真实凭据或真实发信。

## 历史记录（以下保留原文及原时点）

下方旧“当前”、旧基线、旧待验收/未关闭及旧运行步骤属于各阶段历史；现状以上方入口及接受记录为准。旧失败/修复/复验不覆盖，不能把本段前的当前状态倒写回旧证据。


# 当前：本次课程候选有保留接受，O26继续未决（D-222）

A已明确选择B：接受当前已验证候选及本次课程交付中的O26已知剩余风险。可能发生身份核实失败、操作中断，未保存的服务器名称或识别说明草稿被清理并需手动重填；根因、频率、完整触发条件及其他页面/环境的影响范围尚不确定。O26仍为open/root-cause-unknown，保留后续排查责任，不宣称根因解决、全系统无保留通过、所有环境可靠或生产适用。

有证据的恢复路径是：会话/权限仍合法且网络/服务恢复后，点击“核对当前登录状态”，手动选择原服务器ID并重新读取已保存资料。若此前提交结果不明，先按原ID/当前版本核对保存结果，再决定手动修改；不自动重放保存。重新读取不能找回已清理的未提交草稿。其他页面草稿不承诺自动恢复。

候选仍为bb6ef6a6c1e20128467847f933f063ac08599a96加已独立评审D22两文件补丁（SHA-256：6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6），尚无新提交；新独立复核已通过，无新增必须补验。D22-01独立closed/verified保持。

[决定原文与范围](evidence/system-verification/2026-12-05-02/risk-decision-01/decision.json)、[最终有保留验收](evidence/system-verification/2026-12-05-02/final-qualified-acceptance-summary.md)、[已知限制与恢复办法](KNOWN-LIMITATIONS.md)。只准备Git交付清单和指南，不暂存提交推送；不关闭史诗/冲刺/项目，R1—R3待第二轮回顾，实验A至2026-12-07 19:56:03北京时间不提前结算。

以下保留各原时点的验证、接受和待决记录；旧待决表述由D-222及上述当前记录接续。

# 当前：全系统技术验证接续（2026-12-05）

D22-01已由新空白聊天独立确认closed/verified，新增待修0，原Git六项实际6/6通过；旧“未执行”及修前失败保留其历史时点。O26-01仍open/root-cause-unknown，不因未复现或故障恢复关闭。

当前验证代码为`bb6ef6a6c1e20128467847f933f063ac08599a96`加已独立评审的两文件D22补丁，没有新提交。真实完整干净检出后重放补丁、锁定安装、空库引导、demo/development及各自重启已实际通过；最新head/角色周期后的完整虚构库另路径恢复与正常启动/重启机器通过。Windows初次检出长路径失败保留，以单次`core.longpaths=true`重试成功，不修改Git配置。

[本批目录与完整结果](evidence/system-verification/2026-12-05-02/README.md)、[FR/NFR与跨故事矩阵](evidence/system-verification/2026-12-05-02/system-verification-matrix.md)、[恢复本人补核原步骤](evidence/system-verification/2026-12-05-02/manual-check-guide.md)。A已回复“都符合预期”，M1—M3本人补核完成；恢复库全表/最新head/角色保持、新PID同端口重启及停服另经只读复核，见[反馈与核对](evidence/system-verification/2026-12-05-02/manual-confirmation-01/feedback-and-readonly-verification.json)。这只确认本批操作，不代填O26风险接受或全系统无保留接受。20条故事done/162点、史诗/冲刺/项目及R1—R3状态保持，实验A至2026-12-07 19:56:03北京时间不提前结算。主项目未暂存、提交或推送。

以下按原时点保留故事交付、接受及运行历史；旧阶段的迁移数量、未执行及待验描述不替代上述当前记录。

# 当前：故事3.3已明确接受并done，累计20条162点

A在18项本人检查及逐AC最终验收汇总展示后明确“接受故事3.3”（D-220）。新聊天独立首评通过、有保留项，新增待修产品问题0；18/18本人操作符合各批预期，17项正式AC的人工/独立技术证据已对应。原生/规格done，本故事13点，累计20条162点；第二轮10条94点已全部接受，但史诗/冲刺/回顾/项目状态未关闭，全系统最终验收仍待后续任务。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及全系统/运行交付义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。当前虚构库唯一head为ID2/version4，原H ID1重审后active/member、auth_version1；H登记7已self结束，B登记8/version1未结束，原self/server_disabled终态保持。副本已停服、数据库保留；源码/构建/规则/迁移/锁/Git索引保持。无个人库/个人凭据/真实邮件/AutoDL或Git暂存提交推送，不自动执行全系统收尾。

[正式接受收口](evidence/acceptance/3.3/closeout.md)、[接受决定](evidence/acceptance/3.3/acceptance-decision.json)、[逐AC最终汇总原件](evidence/acceptance/3.3/manual-session-01/final-acceptance-summary.md)、[本人反馈](evidence/acceptance/3.3/manual-acceptance.md)、[已接受源码/构建指纹](evidence/acceptance/3.3/accepted-manifest.json)、[全系统待验清单](evidence/acceptance/3.3/system-verification-checklist.md)。独立评审后端1099实际通过；开发当时390执行/1099仅收集、各自失败与复用口径保持，不相加或倒写。本次接受只同步文档/状态，未重跑同版套件；没有自动关闭史诗/冲刺/项目。以下为前序历史时点。

# 当前：故事3.3开发自检交付review，待独立评审及本人验收

当前head可向另一现有有效admin普通确认交接；D-112目标快照/head版本及当前登录在锁后复核，只更新固定slot1归属及version+1。成功新B唯一在任，原H仍admin，双方原登录/资格/资料/登记保留；失败原人留任。P12/原会话导航、未知有权核对、悬挂晚响应/旧ack及焦点、真实角色/资格/归属周期与完整F7接续完成。无迁移/规则/锁/依赖改变。

后端相关390通过（含新增100及NFR-2三类30轮）；全后端1099仅收集，709本轮未重跑、Git六项未执行。前端619/最终构建、两模式交接各19组/各自重启、实际后退共享各4组、原角色焦点34总组/旧ack各9组/降级各16组/改密及重启回归通过。原失败、工具修正及导航提醒遗漏的修前bundle/修后证据完整保留。

[逐AC报告](evidence/acceptance/3.3/report.md)、[准确执行范围](evidence/acceptance/3.3/verification-summary.json)、[完整差异与新增源码/指纹](evidence/acceptance/3.3/delivery/manifest.json)、[新空白聊天独立评审请求](evidence/acceptance/3.3/independent-review-request.md)、[三项一批本人指南](evidence/acceptance/3.3/manual-check-guide.md)、[后续全系统清单](evidence/acceptance/3.3/system-verification-checklist.md)。新人工副本版本及角色/双方三类登记预检通过，未任命/交接且已停止；本人0/18、接受空，原生review/规格in-review，累计仍19条149点。

Git六项/D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及全系统后续继续；实验A观察至北京时间2026-12-07 19:56:03，不提前结算。无子agent/个人库或凭据/真实邮件/AutoDL/Git暂存提交推送，不关闭史诗/冲刺/回顾/项目，不自动执行全系统收尾。以下原记录保留其历史时点。

# 当前：故事3.2已明确接受并done，累计19条149点

A在逐AC最终验收汇总后明确“接受故事3.2”（D-218）。M01—M15及M13分段补查完成，原评审round-02已独立关闭R32-01，新增待修产品问题0项；首评需修改/open及全部失败、澄清、补查原件保留。原生/规格done，本故事13点，累计19条149点；第二轮接受9条81点，剩3.3一条13点，仍backlog且未开始。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及真实交接/归属周期/E1-R4余段/完整F7/最终全系统义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。当前甲ID2 active/member、auth_version1、demotion_seq2，登记5/version1未结束；长资料ID4在补查明确任命后取消降级，仍admin/demotion_seq0，唯一head ID1/version1保持。虚构副本已停服、数据库保留；仅文档状态收口，源码/构建/规则/迁移/锁/Git索引保持。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不自动关闭史诗/冲刺/回顾。

[接受决定](evidence/acceptance/3.2/acceptance-decision.json)、[接受收口](evidence/acceptance/3.2/closeout.md)、[逐AC原汇总](evidence/acceptance/3.2/manual-session-01/final-acceptance-summary.md)、[本人结果及差异](evidence/acceptance/3.2/manual-session-01/manual-results.md)、[原评审独立复验](evidence/reviews/3.2/round-02/report.md)。以下旧阶段段落及原交付材料保留历史，以本段和当前接受记录为准。

# 故事3.2首评R32-01修复自检（待原评审独立复验）

首评“需修改”及R32-01 open保持。本次仅修复旧提醒ack持续悬挂阻塞新核实后确认/关闭和免密码继续：在途ack绑定既有身份operation及本次对象，同次防重复，旧响应/旧finally隔离；不自动重放。后端/协议/数据库/角色与登录版本/规则/锁不变，产品仅改auth.js。

修前原评审探针模型/两模式复现及新模型红测保留；最终前端583/构建、两模式新DOM各9组、原3.2各16组/各自重启及密码重置两模式/重启通过。首评后端999全量同字节复用，本次未重跑，不改写开发995/64/去重999与仅收集口径。新人工副本预检匹配修后源码/构建，未任命降级且已停服，A仍0/15/接受空。

[修复报告](evidence/reviews/3.2/fix-001/report.md)、[最新完整差异/修复增量/指纹](evidence/reviews/3.2/fix-001/delivery/manifest.json)、[回原评审聊天复验请求](evidence/reviews/3.2/fix-001/recheck-request.md)。保持review/in-review，不由开发自检关闭R32-01；累计接受18条136点，不开始3.3或Git暂存提交推送，Git六项/D22-01/O26-01/R1—R3与实验A原观察截止继续。以下原交付段落/原证据保留历史。

# 故事3.2开发自检交付（2026-12-04）

本次在真实基线`323820e704002d5b372215d0295cd0c61606a21c`/main上实施3.2，开发自检后停在review/in-review，等待新空白聊天独立评审及本人验收，不标done。接受量仍18条136点、3.2/3.3余26点；不开始3.3，不关闭史诗/冲刺。以下旧阶段标题和结果保留历史，以本段及当前送审报告为入口。

主管可在管理→角色与交接同页核对其他有效管理员，普通确认后降级。D-112两序号/head版本及当前权限在锁后复核，只有原角色与降级序号共同保存；原Cookie立即不能管理，但成员资格、登录、资料/密码及本人登记保持。旧页清管理内容后P01提醒，“以普通成员身份继续”免密码到服务器列表。提醒ack确认实际展示的签名快照，旧ack/旧任免不得跨周期吞事件或重放；没有交接功能或新数据库版本字段。

[逐AC/执行范围报告](evidence/acceptance/3.2/report.md)、[完整源码差异/新增全文/基线与指纹](evidence/acceptance/3.2/delivery/manifest.json)、[失败修复重测历史](evidence/acceptance/3.2/failure-history.json)、[新聊天独立评审请求](evidence/acceptance/3.2/independent-review-request.md)、[每批三项本人指南](evidence/acceptance/3.2/manual-check-guide.md)。实际执行、后加专项与仅收集分列于verification-summary.json；开发自检不冒称独立评审或本人接受。

根目录复验：`.\.venv\Scripts\python.exe scripts/run_administration_demotion_check.py 新标签 -- python -m pytest backend/tests --ignore=backend/tests/test_git_checkout.py -q -s`；前端命令尾部换为`npm --prefix frontend test`或`npm --prefix frontend run build`。两模式入口：`.\.venv\Scripts\python.exe scripts/run_administration_demotion_check.py 新标签 -- python scripts/verify_administration_demotion_runtime.py --output 新证据目录`。标签和输出目录必须全新，保留失败。本人工具为`scripts/administration_demotion_manual.py`，只操作本故事新虚构副本/8032及核验过的PID，源码/构建变化后须prepare新副本，旧库保留。

Git原六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3及真实交接/E1-R4余段/最终全系统义务继续；实验A观察至北京时间2026-12-07 19:56:03，不提前结算。仅虚构隔离库/MockSMTP，无个人库/凭据、真实邮件、AutoDL、子agent或Git暂存提交推送；规则/迁移/锁保持。

# 当前：故事3.1已明确接受并done，累计18条136点

A在逐AC最终验收汇总后明确“接受故事3.1”（D-215）。原首评“需修改”保持，R31-01已由原评审round-02独立关闭，新增待修产品问题0项；新版虚构隔离环境M01—M15及必要澄清/补查实际反馈齐备。原生/规格done，本故事8点，累计18条136点；第二轮已接受8条68点，剩3.2/3.3两条26点。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及正式降级/交接/E1-R4余段/完整F7/最终全系统义务继续。实验A仍观察至2026-12-07T19:56:03+08:00，不提前结算。原误用主管窗口、登记编号归属差异和证据断言失败/重新核对历史保留。甲ID2当前登记7、主管ID1当前登记6，副本已停止、数据库保留；只同步文档状态，源码/构建/规则/迁移/锁/Git索引保持。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始3.2，不自动关闭史诗/冲刺/回顾。

[接受收口](evidence/acceptance/3.1/closeout.md)、[接受决定](evidence/acceptance/3.1/acceptance-decision.json)、[最终逐AC汇总原件](evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)、[本人过程/差异/补查](evidence/acceptance/3.1/manual-session-01/manual-results.md)、[原评审独立复验](evidence/reviews/3.1/round-02/report.md)、[完整源码差异及修复增量](evidence/reviews/3.1/fix-001/delivery/manifest.json)、[接受材料指纹](evidence/acceptance/3.1/accepted-manifest.json)。本轮收口未执行后端935全量；原932+3分批覆盖、最终/首评90子集及复验前端555/两模式Edge沿原口径，不重复累加。下方旧“当前”、review/待复验/等待接受与旧点数均为阶段历史，不覆盖本次明确接受；原人工汇总及human_acceptance=null原件不回写。

# 当前：故事2.8已接受并同步done，累计17条128点

A在最终验收汇总后明确“接受故事2.8”（D-212）。独立首轮技术评审通过、有保留项，新增待修产品缺陷0项；M01—M15及M11/M12分步补查、追加M16—M20人工备份/另路径恢复检查反馈齐备。原生/规格done，本故事8点，累计17条128点；第二轮已接受7条60点，剩3条34点。Git六项未执行、D22-01 medium/defer/open、O26-01 root-cause-unknown、R1—R3 in-progress及未来史诗3/E1-R4/全系统义务保持。实验A继续观察至2026-12-07T19:56:03+08:00，不提前结算。首次已停用/version6且未新建的差异、澄清及分步补查历史保留，不推定首次具体操作经过或产品故障。原8028与恢复8038均停止，原库/备份/恢复副本保持；仅同步文档状态，源码/构建/规则/迁移/锁/Git索引保持，不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送、不关闭史诗2、不开始3.1。

[接受收口](evidence/acceptance/2.8/closeout.md)、[明确接受决定](evidence/acceptance/2.8/acceptance-decision.json)、[逐AC原最终汇总](evidence/acceptance/2.8/manual-session-01/final-acceptance-summary.md)、[人工批次与差异记录](evidence/acceptance/2.8/manual-session-01/PROGRESS.md)、[独立评审](evidence/reviews/2.8/round-01/report.md)、[接受源码/构建与材料指纹](evidence/acceptance/2.8/accepted-manifest.json)。下方review/待评审/待接受及旧累计数为当时历史原件，不覆盖本次接受决定；不回改原失败或人工差异。

# 当前：故事2.8开发自检完成，停在review

本故事启用原服务器清单项，锁内核验当前管理权限和版本；旧登记全部字段保持，有效成员需要时新登记。P11同页普通确认/取消，未知先按原ID核对，不自动重放；清单启用不控制AutoDL或恢复实验。

后端适用全套888通过、另补重申权限2项通过（不声称最后重新全套890）；前端517/构建、最终2.8两模式Edge/重启/完整库备份另路径恢复、受影响修正/焦点/停用回归及8028本人环境启停预检通过。原失败/修复/重测保持；独立评审与A人工均未执行，不标done，接受量仍16条120点、剩4条42点。

- [逐AC报告](evidence/acceptance/2.8/report.md)、[失败历史](evidence/acceptance/2.8/failure-history.json)、[完整源码差异/新增全文/指纹](evidence/acceptance/2.8/delivery/manifest.json)。真实基线f0019481dfc9ce5ebce3a5e920138982357058c4/main，未提交工作区。
- [新聊天独立评审请求](evidence/acceptance/2.8/independent-review-request.md)：同一项目目录新开空白评审聊天，完成后带报告回本开发聊天。按明确要求无子agent、不自动评审或done。
- [三项一批本人指南](evidence/acceptance/2.8/manual-check-guide.md)、[预检及当前副本指纹](evidence/acceptance/2.8/manual-preflight/result.json)、[空白人工记录](evidence/acceptance/2.8/manual-acceptance.md)。已准备本故事新虚构副本，当前停止；独立评审通过后在项目根运行 `.\.venv\Scripts\python.exe scripts/server_enabling_manual.py start`，只用本工具stop停止，地址`http://127.0.0.1:8028/login`，不要重复prepare或使用旧8027。

Git六项/D22-01、O26-01原因未明、R1—R3及史诗3/全系统义务保持；实验A观察至2026-12-07T19:56:03+08:00不提前结算。没有规则/迁移/依赖/索引变更、个人库/凭据/真实邮件/AutoDL操作、Git暂存提交推送，不关闭史诗2，不开始3.1。以下为前序历史记录，其旧“当前”标题不覆盖本段。

# 当前：故事2.6已接受并同步done，累计15条107点

A在最终验收汇总后明确“接受故事2.6”（D-208）。M01—M15当前适用本人检查反馈齐备，R26-01由原评审round-02独立关闭，无新增待修产品问题；首轮“需修改”、修前复现、全部失败及人工澄清/复查历史保留。原生/规格done，本故事5点，累计15条107点；第二轮接受5条39点，剩5条55点。O26-01仍open/root-cause-unknown，人工首次焦点现象原因未定、明确加载后复查符合，两者不混同、不宣称根因解决。Git六项未执行、D22-01 medium/defer/open及未来真实停用/启用/管理关闭、角色/E1-R4与全系统义务继续。R1—R3仍in-progress；实验A观察至2026-12-07T19:56:03+08:00，未结算。本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持，虚构服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.7，不宣布第二轮或史诗结束。

[接受收口](evidence/acceptance/2.6/closeout.md)、[明确接受决定](evidence/acceptance/2.6/acceptance-decision.json)、[逐AC最终汇总原件](evidence/acceptance/2.6/manual-session-01/final-acceptance-summary.md)、[人工逐批记录](evidence/acceptance/2.6/manual-session-01/manual-results.md)、[已接受源码/构建指纹](evidence/acceptance/2.6/accepted-manifest.json)。下方review/待复验/待接受均为原时点历史，不覆盖原评审或人工汇总。

# 当前：故事2.6 R26-01已开发修复，待原评审独立复验

首轮独立评审“需修改”，R26-01 medium/P2/open；旧S保存收尾夺走新T焦点。本聊天按A要求复现并修复，原T数据/busy保护保持。焦点移动现在同时核对操作上下文与用户后续活动。修前原脚本两模式复现及新增DOM红测保留；修后前端462/构建、两模式28项实际DOM焦点/键盘、原2.6主流程/重启、原结束取消/键盘/重启、恢复探针3项和新本人环境机器预检通过并停止。

[修复报告](evidence/acceptance/2.6/repair-01/report.md)、[完整故事差异/修复增量/指纹](evidence/acceptance/2.6/repair-01/delivery/manifest.json)、[交回原评审聊天的复验请求](evidence/acceptance/2.6/repair-01/recheck-request.md)、[修后人工准备交接](evidence/acceptance/2.6/repair-01/manual-handoff.md)。未由开发聊天关闭R26-01，O26-01历史身份核实异常原因仍未明；原首评和全部失败历史保留。规格in-review/原生review、A人工/接受空、14条102点保持。Git六项/D22-01、未来联动、R1—R3及实验A观察继续，不暂存提交推送，不开始2.7。

# 当前：故事2.6开发自检完成，停在review，累计接受仍14条102点

P11现在可选中原服务器同页修正完整名称/识别说明，锁内核验当前管理权和原版本；仅更新原对象许可资料/版本/时间，ID、启用状态及全部登记保持。旧页冲突刷新后手动修改，未知先按原ID核对，旧响应不污染新目标。无迁移/依赖变更，不开发2.7或正式角色操作。

适用后端788、最终前端461/构建、2.6两模式Edge/各自重启及8悬挂响应场景、相关共享回归、最终本人新虚构环境启停预检通过并停止。两项开发红测/修复、首轮脚本预期错误、一次底层原因未明的开发模式身份核实失败及换行检查历史保留，见[逐AC报告](evidence/acceptance/2.6/report.md)、[失败历史](evidence/acceptance/2.6/failure-history.json)。旧通过不冒称最终全源码同字节。

- [真实基线/完整源码差异和指纹](evidence/acceptance/2.6/delivery/manifest.json)、[新空白聊天独立评审请求](evidence/acceptance/2.6/independent-review-request.md)。当前为4770e726599a96be39b43f61b5913d10b08fc8db/main上的未提交工作区，不只审HEAD或忽略新增文件。
- [每批三项本人指南](evidence/acceptance/2.6/manual-check-guide.md)、[机器预检](evidence/acceptance/2.6/manual-preflight/result.json)、[空白人工记录](evidence/acceptance/2.6/manual-acceptance.md)。独立评审通过后回原开发聊天逐批引导，尚未人工接受，不标done。
- 项目根已有锁定环境：`.\.venv\Scripts\python.exe scripts/server_correction_manual.py start`；本故事虚构地址为`http://127.0.0.1:8026/login`，只用本工具`stop`停止。已准备当前版本新副本，不重复prepare；指纹不符先核对，详细步骤见指南。
- Git六项未执行，D22-01 medium/defer/open；未来停用启用/管理关闭、角色/E1-R4/全系统义务继续。实验A观察至北京时间2026-12-07 19:56:03，未结算。未改规则/迁移/锁，无个人库/凭据读取、真实发信、AutoDL、子agent或Git暂存提交推送；R1—R3继续in-progress。

# 历史：故事2.5已接受并同步done，累计14条102点

A在最终验收汇总后明确接受故事2.5（D-205）。M01—M15当前适用人工检查反馈齐备，原评审round-02独立通过并关闭R25-01，无新增待修产品问题；首轮“需修改”及全部失败/修复/复测历史保留。原生/规格done，本故事8点，累计14条102点；第二轮接受4条34点，剩6条60点。Git原六项未执行、D22-01 medium/defer/open、未来服务器修正/停用启用/管理关闭及角色/E1-R4/全系统义务继续。R1—R3继续in-progress，实验A观察至2026-12-07T19:56:03+08:00，未结算。本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持；虚构服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.6，不宣布第二轮或史诗结束。

[正式接受与保留事项](evidence/acceptance/2.5/closeout.md)、[接受决定](evidence/acceptance/2.5/acceptance-decision.json)、[逐AC最终汇总原件](evidence/acceptance/2.5/manual-session-01/final-acceptance-summary.md)、[已接受源码/构建指纹](evidence/acceptance/2.5/accepted-manifest.json)、[第二轮进度](evidence/sprints/sprint-2/progress.md)。以下review/待接受记录均为历史时点，以本接受接续为当前状态；不覆盖旧汇总和评审原件。

## 故事2.5 R25-01修复自检接续（2026-12-03，待原评审复验）

首轮独立评审“需修改”发现旧PATCH/原ID GET悬挂时阻塞新目标。原开发聊天已保留修前失败并修复操作忙碌归属/旧finally保护；切换不表示服务端取消，返回保留原R核对、不自动重放。前端437/构建、原4项和新增14项、两模式新增各12悬挂重叠场景、原各20晚响应/2.5主流程重启/前序创建共享结束回归、相关后端131及本人机器预检通过。全730/NFR2本次未重跑，后端同字节复用原首评证据。

[修复报告](evidence/acceptance/2.5/repair-01/report.md)、[完整/增量差异与指纹](evidence/acceptance/2.5/repair-01/delivery/manifest.json)、[发原评审聊天复验请求](evidence/acceptance/2.5/repair-01/recheck-request.md)。保持review/in-review，R25-01未自行关闭、A人工验收和接受空。首轮“需修改”和全部失败/旧交付保留。修后新虚构本人副本已停止；原本人指南待复验后按每批最多三项安排，不用旧副本。Git六项/D22-01/未来联动/实验A观察保持，不暂存提交推送、不开始2.6。以下原时点历史保持。

# 故事2.5开发自检交付（2026-12-03）

当前2.5已实施并停在原生review/规格in-review，尚待新聊天独立评审与A本人检查/明确接受；累计仍13条94点、剩7条68点。真实基线a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a/main，当前是未提交工作区，不以HEAD冒充当前源码。

P07同页更新本人预计和本次说明，锁内先验expected_version再按最新原预计判说明；具体延后/具体改unknown必填，提前/unknown改具体未来等合法更新不额外强制。冲突不改时间/内容；真实更新/结束两序、原R/新N及未知原ID核对已验证，结束仍无旧版本限制。系统不控制AutoDL，不将预计视为实际释放。

适用后端728通过，之后补两项admin/head本人正向检查单独2通过；前端423通过/构建成功。2.5两模式Edge/各自重启、每模式20晚响应场景、原创建/共享/结束两模式/各自重启，以及本人环境机器启停/登录预检均通过。原失败/修复/重测保留，不声称全套已跑730或人工已验收。

[逐AC报告与剩余事项](evidence/acceptance/2.5/report.md)、[完整源码差异/新增全文/指纹](evidence/acceptance/2.5/delivery/manifest.json)、[失败历史](evidence/acceptance/2.5/failure-history.json)、[每批三项本人指南](evidence/acceptance/2.5/manual-check-guide.md)、[新空白聊天独立首评请求](evidence/acceptance/2.5/independent-review-request.md)。评审仍用本项目目录，完成后回原开发聊天分批人工检查。机器预检副本已停止；源码/构建改变后先重新核对，不能使用旧副本。

复验命令在项目根：`.venv\Scripts\python.exe -m pytest --ignore=backend/tests/test_git_checkout.py -q -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`。本故事运行留证工具`scripts/run_update_registration_check.py`使用空npm配置/独立缓存；复测请换新label保留历史。主流程`scripts/verify_update_registration_runtime.py --output 新目录`，晚矩阵追加`--late-only`，原入口回归`scripts/verify_update_registration_regressions.py --output 新目录`。运行前按当前锁/隔离约定；不运行个人库初始化，不真实发信。

Git原六项仍未执行/D22-01 medium/defer；本故事未修改规则、迁移、依赖或Git索引，不暂存提交推送。真实服务器停用/启用/管理关闭、角色及全系统最终验证继续对应故事；不开始2.6。实验A观察至北京时间2026-12-07 19:56:03不提前结算，R1—R3继续in-progress。以下历史时点原文保留，不覆盖旧故事结论。

# 当前：故事2.4已接受并同步done，累计13条94点

A在最终验收汇总后明确“接受故事2.4”（D-203）。M01—M15本人反馈齐备，R24-01由原评审round-02独立关闭，无新增待修；首轮需修改及全部失败历史保留。原生/规格done，本故事8点，累计13条94点；第二轮接受3条26点，剩7条68点。Git原六项未执行、D22-01 medium/defer未关闭，未来真实更新/停用启用/角色联动继续。实验A观察至2026-12-07T19:56:03+08:00，未结算最终返工数。本次2.4接受后的完整使用闭环检查与R1—R3效果评价已完成：闭环满足A目前使用预期；R1更清楚，R2准备及重复检查负担减少，R3“差不多，能够接受”，未报告切换负担减少。R1—R3原生行动继续in-progress，在第二轮回顾复核。本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持，隔离服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.5；史诗/回顾字段保持。

[正式接受及保留事项](evidence/acceptance/2.4/closeout.md)、[逐AC最终汇总](evidence/acceptance/2.4/final-acceptance-summary.md)、[已接受源码指纹](evidence/acceptance/2.4/accepted-manifest.json)、[接受后完整使用闭环及改进检查](evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.md)。以下各段保持原时点，由本接受接续。

# 故事2.4修复待原评审复验（历史）

首轮独立评审发现R24-01（medium/P2）：结束POST或原ID核对GET晚失败，在目标切走再返回后可留下无原ID核对入口的未知状态、阻塞后来新登记。原开发聊天按报告复现并修复：成功/异常都核对请求代次及现存原ID/账号/目标上下文，废弃响应不回填，当前未知仍能按原ID核对且不自动重放。

[原首轮“需修改”报告](evidence/reviews/2.4/round-01/report.md)、[修复报告](evidence/acceptance/2.4/repair-01/report.md)、[完整源码差异/修复增量/指纹](evidence/acceptance/2.4/repair-01/delivery/manifest.json)、[修前失败及复测历史](evidence/acceptance/2.4/repair-01/failure-history.json)、[发给原评审聊天的复验请求](evidence/acceptance/2.4/repair-01/recheck-request.md)。本轮前端380/相关后端114通过、构建及新增晚失败两模式各18场景通过；原2.4/2.3/2.2两模式及重启、本人新虚构环境机器预检均实际通过并停止。后端/迁移未变，不冒称本轮重跑658全套或原NFR-2。

R24-01由原评审复验决定关闭，本聊天不代关。保持review/in-review，A人工验收与接受空、累计12条86点；先回原评审聊天复验，再回原开发聊天接续，人工指南仍每批最多三项。原交付和全部首轮失败证据未覆盖，真实HEAD仍`4c299d5c5f1a3f4710e2971e3ed19a4945df6ece`/main、未提交工作区。Git六项/D22-01、未来联动及实验A观察/R1—R3效果义务保持，不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送、不开始2.5。

# 故事2.4开发自检原交付，停在review，累计接受仍12条86点（历史）

P07已可确认结束本人原登记，保留self终态/原计划；取消不提交，重复不重改，结束后按规则新建不同ID，旧请求或晚响应不能结束新条。结果不明时按本次原登记ID只读核对，不自动重放。确认提示本人正常先在AutoDL关闭本次相关本人实例/容器、释放占用，再结束人工登记；系统不自动控制、检测或证明释放，其他人可能仍在使用。

真实基线为`4c299d5c5f1a3f4710e2971e3ed19a4945df6ece`，main；2.4是其上的未提交工作区。适用后端658通过（Git六项排除）、最终前端354通过/构建，2.4两模式Edge/重启及受影响原2.3/2.2两模式入口回归通过；原失败/修复/重测保留。没有新增迁移/依赖，未开发2.5。独立评审与A本人验收/接受仍空，不标done，不增加8点。

[逐AC报告及剩余义务](evidence/acceptance/2.4/report.md)、[完整源码差异/新增全文与原字节指纹](evidence/acceptance/2.4/delivery/manifest.json)、[失败历史](evidence/acceptance/2.4/failure-history.json)、[三项一批本人指南](evidence/acceptance/2.4/manual-check-guide.md)、[新空白聊天独立评审请求](evidence/acceptance/2.4/independent-review-request.md)。仅虚构隔离库/MockSMTP；本人环境机器预检后已停止，未代填本人结果。下一步先独立评审，再回本开发聊天逐批检查。

Git六项仍未执行，D22-01 medium/defer保留；真实更新/结束两种先后、停用/启用及角色联动待对应故事。实验A仍观察至北京时间2026-12-07 19:56:03，不结算最终返工数。R1—R3继续in-progress，2.4正式接受后接续完整使用闭环并请A评价改进效果。未操作个人库/凭据/真实邮件/AutoDL，不修改项目规则，不暂存、提交或推送Git。

实际复验入口：根目录运行`uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`；两模式使用`uv run --frozen python scripts/verify_end_registration_runtime.py --output 新证据目录`（必须新目录，保留历史）。本人环境只按本故事指南使用`end_registration_manual.py`的prepare/start/status/stop/open-login/open-browser，不能误运行个人库init-db。以下各历史时点按原件保留。

# 故事2.3已接受并同步done，累计12条86点（历史接续）

A在最终验收汇总后明确“接受故事2.3，保留Git六项未执行及D22-01”（D-202）。独立首评通过、0待修，M01—M15本人反馈及M05/M09差异补核齐备，原差异/中间状态和失败历史保留。2.3原生/规格done，本故事5点，累计12条86点；第二轮接受2条18点、剩8条76点。Git原六项仍未执行，D22-01继续medium/defer，固定0006探针重号未修。实验A仍观察至2026-12-07T19:56:03+08:00，未结算。本次仅文档状态收口，源码/构建/规则/迁移/锁保持，隔离服务已停止。不个人库/凭据/真实邮件，不Git暂存提交推送，不开始2.4；史诗/回顾与R1—R3保持。

[正式接受与剩余义务](evidence/acceptance/2.3/closeout.md)、[本人逐AC/NFR最终汇总](evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md)、[已接受源码及构建指纹](evidence/acceptance/2.3/accepted-manifest.json)、[第二轮实际进度](evidence/sprints/sprint-2/progress.md)。以下原review/待接受记录按其当时状态保留，当前以本节及接受决定为准。

# 当前：故事2.3开发自检完成，停在review，累计接受仍11条81点

服务器详情的本人区之后已可查看各成员未结束计划、北京时间预计/到时提示、最后更新时间、已核对课题组和当前邮箱。另一有效成员无需先登记；撤销成员的遗留仍有联系信息和未确认提示。读取与授权同一只读快照，不自动结束登记、不声称服务器空闲。未开发2.4及以后操作。

当前真实基线为`dbc6d5b4e0498a600113b1c04c5bdac232155707`，main；2.3为未提交工作区。开发自检后端623通过（Git原六项明确排除）、前端336通过/构建成功，2.3两模式Edge/重启及受影响2.2原浏览器回归通过；原NFR-2三类30轮在本次后端回归实际执行。NFR-1有真实多人数据、合法第三人正向对照及8身份逐入口矩阵。独立评审与A人工结果仍空，不标done。

[逐AC/NFR报告与剩余义务](evidence/acceptance/2.3/report.md)、[完整差异/新增全文与指纹](evidence/acceptance/2.3/delivery/manifest.json)、[失败与复测](evidence/acceptance/2.3/failure-history.json)、[每批三项本人指南](evidence/acceptance/2.3/manual-check-guide.md)、[新聊天独立评审请求](evidence/acceptance/2.3/independent-review-request.md)。Git六项/D22-01继续未执行及medium/defer；实验A仍观察至北京时间2026-12-07T19:56:03，未结算，不改原首评或虚构返工。

新虚构本人副本已做机器预检并停止，尚无登记/本人结果。从项目根启动：

```powershell
uv run --frozen python scripts/shared_server_plans_manual.py start
```

只用本故事隔离地址`http://127.0.0.1:8023/login`及工具虚构账号，准备/独立Edge配置/本机查看工具口令和逐批操作见指南；可靠停止为`uv run --frozen python scripts/shared_server_plans_manual.py stop`。启动会核源码/构建指纹，旧副本不符时先保留并按指南prepare新副本。自动入口：`uv run --frozen python scripts/verify_shared_server_plans_runtime.py --output 新目录`（指定不重复的证据目录）。仅隔离库/MockSMTP，不读个人库/凭据或真实发信，不暂存/提交/推送Git。

下方保留较早阶段的原时点记录；当前以本节、2.3报告及原生状态为准。

# 历史：故事2.2已接受并同步done，累计11条81点

A在最终验收汇总后明确“接受故事2.2，保留Git六项未执行及D22-01”（D-200）。原评审二轮复验通过并关闭R22-01/R22-02；本人M01—M15、加载恢复/重试/身份提醒及两处差异补核完成。原首评需修改/失败/后补保存记录保留。原生和规格done，本故事13点，累计11条81点；第二轮接受13点、剩9条81点。原批准范围与计划不改，不据点数或墙钟推算工时、速度或容量。

[正式接受及剩余义务](evidence/acceptance/2.2/closeout.md)、[逐AC/NFR最终汇总](evidence/acceptance/2.2/manual-session-01/final-acceptance-summary.md)、[已接受源码/构建指纹](evidence/acceptance/2.2/accepted-manifest.json)、[第二轮实际进度](evidence/sprints/sprint-2/progress.md)。Git原六项仍未执行，D22-01继续medium/defer，固定0006探针重号未修。无索引clean/smudge补验不等于真实checkout-index通过；以后在明确允许临时仓库暂存的任务适配并实测。未来共享/终态/停用/角色及全系统NFR继续各故事接续。

HEAD仍cd620e756c4252d56ad210e646dbf7bedfcd3fec/main，工作区未提交。本次仅文档状态收口，产品/构建不变、隔离服务已停止；不个人库/凭据/真实邮件，不Git暂存提交推送、不开始2.3。实验A仍观察至2026-12-07T19:56:03+08:00未结算，不改X/Y历史。史诗/回顾字段和R1—R3 in-progress保持。以下各阶段文字保留其历史时点，当前以本节及closeout为准。

# 故事2.2修复交付时点：两项已开发修复，待原评审复验

首轮独立评审确认R22-01详情核实重叠无重试、R22-02验证脚本提前登录；原[需修改报告](evidence/reviews/2.2/round-01/report.md)及原证据不改。本次先复现再修复，前端321项、相关前序后端172项、demo/development原Edge入口及重启通过，Git无索引过滤补验六场景通过但原Git检出六项仍未执行。当前review/in-review，两个发现未自行关闭，A人工验收仍空。

[修复报告与全部失败/复测](evidence/acceptance/2.2/repair-01/report.md)、[累计差异及修复增量/指纹](evidence/acceptance/2.2/repair-01/delivery/manifest.json)、[发回原评审聊天的复验请求](evidence/acceptance/2.2/repair-01/recheck-request.md)。后台、迁移及NFR-2未受本次前端修复影响，复用原同字节验证，不相加统计。最终新人工虚构环境已预检并停止；复验通过后沿原每批三项指南开始A本人检查，不使用旧指纹副本。

以下保留首交付时点记录；其“独立评审未执行”等只适用于历史时点，当前以上节及首轮报告/本次修复材料为准。

# 故事2.2首交付时点：开发自检完成，停在review

从服务器列表按完整名称进入共用详情，可创建并核对本人具体未来预计/无法预计登记；同人同台未结束唯一，不同有效成员可同台登记。新增0008迁移只在隔离测试库执行，个人库未升级。累计已接受仍十条68点，未代填2.2人工验收或开始2.3。

[逐AC/NFR报告与失败历史](evidence/acceptance/2.2/report.md)、[完整差异/新增文件/指纹](evidence/acceptance/2.2/delivery/manifest.json)、[新空白聊天评审请求](evidence/acceptance/2.2/independent-review-request.md)、[每批三项本人指南](evidence/acceptance/2.2/manual-check-guide.md)。当前595项适用后端回归、末次受影响57项（含30轮NFR-2）、前端314项、构建及两模式Edge/重启通过，重叠测试不相加；Git检出模块六项未执行，原因及影响见报告，历史迁移用例已恢复执行。

人工检查仅使用新虚构副本：根目录依次运行`uv run --frozen python scripts/usage_registration_manual.py prepare`、`uv run --frozen python scripts/usage_registration_manual.py start`；本机口令查看用`open-login`，独立Edge用`open-browser --profile member|other|head`（将竖线表达式替换为一个角色名）；安全停止用同工具`stop`。最终交付时该预检副本已停止。请先按指南逐批操作，不使用个人库、凭据或真实SMTP。

自动定向验证命令：`uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`。两模式实际Edge使用`uv run --frozen python scripts/verify_usage_registration_runtime.py --output 新证据目录`，输出目录须未存在。旧迁移/规则/锁不改，源码变更后必须按影响重建和复测。完整他人查看、更新/结束、停用/启用、任免/交接和全系统NFR继续对应后续故事验证。

以下为前序交付历史，包含旧时点冻结/未交付说明；当前状态以本节、sprint-status及各接受记录为准。

# 当前：故事1.7与2.1已接受并应用主线，累计68点

A逐项明确接受两故事并授权主线采用。应用前备份、43产品路径（40内容增量+3仅换行）应用及134同字节核验完成；新虚构环境后端541通过/1指定排除/另ignore Git模块，前端292通过、构建与15项实际HTTP/进程重启通过。于2026-11-30T20:09:17.834249+08:00同步两故事done、各5点、累计68点；10条done/10条backlog。

[主线应用与回归](evidence/experiment-a/run-01/integration-01/main-application-01/report.md)、[故事1.7接受](evidence/acceptance/1.7/closeout.md)、[故事2.1接受](evidence/acceptance/2.1/closeout.md)。各7日观察至2026-12-07T19:56:03+08:00（接受后首次工具时钟代理），目前未结算返工；精确消息时刻缺测、done时刻另记。

原实验首评、所有修复/有保留/独立关闭及本人差异记录保持。个人数据库未操作，新增0006/0007尚未在个人库执行。无Git暂存/提交/推送；冲刺评审/回顾与未来登记/角色/全NFR继续，不自动宣布冲刺结束或开始下一故事。以下保留各历史时点。

# 实验A候选功能主线接续：1.7与2.1

主线已采用外部整合后经独立复核和A本人检查的134项产品版本：1.7维护原成员关联，2.1新增清单并供有效成员读取。与实验共同基线7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5相比新增23项、修改17项内容；另3份旧测试只统一CRLF为已评审LF，因此本机共写入43个产品路径。原规则及依赖锁不变。两故事正式接受、done和点数以实际接受记录及原生sprint-status.yaml为准，主线应用本身不自动作接受或加点。

验收依据见[evidence/experiment-a/run-01/integration-01/final-acceptance-preparation-01/final-acceptance-summary.md](evidence/experiment-a/run-01/integration-01/final-acceptance-preparation-01/final-acceptance-summary.md)，逐AC、原首评/修复/独立关闭与本人记录均保留。新主线采用验证另写main-application-01，不把旧报告的数字当新执行。

迁移0006/0007仅新增服务器清单及其初始状态；复制源码不升级个人库。个人数据库仍须另有明确目标、停服、备份和授权，不能直接运行init-db。本轮实际运行仅新虚构库/MockSMTP，无真实邮件或AutoDL操作。

主线回归沿pytest公共隔离前置运行，并保留 --ignore=backend/tests/test_git_checkout.py 和 --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints；实际结果按新日志报告，不称全量。前端沿锁文件运行npm test和npm run build，使用空npm配置/独立缓存，不静默升级依赖。

未来登记归属/终态、清单后续维护、真实角色联动及完整FR/NFR仍由相应故事接续。各故事接受后7日观察尚须如实记录，不因本轮采用结束冲刺、开始下一故事或授权Git暂存提交推送。

以下各段保留其历史时点。旧“冻结/尚未实现/58点”等表述应结合上述证据和最新原生状态理解。

# 当前：故事1.9已明确接受，累计58点



A在Mock本人15项、真实QQ单封完整找回闭环及最终验收汇总后明确“接受故事1.9”（D-169）。规格和原生已同步done，本故事8点，累计已验收业务58点；8条done、12条backlog，史诗1仍in-progress。接受后首次显式工具时钟观测2026-11-25T21:32:10+08:00，非用户消息/点击精确时刻。



[接受决定](evidence/acceptance/1.9/acceptance-decision.json)、[收口](evidence/acceptance/1.9/closeout.md)、[接受前最终汇总](evidence/acceptance/1.9/final-acceptance-summary.md)。001经原评审独立关闭、0待修改；后端464/前端202、构建/两模式Edge及前序回归证据保持。真实QQ实际1次SMTP，A确认收信/用码/双入口新旧密码/两独立旧登录拒绝/他人对照/同库重启，8029已最终停止；接受收口不新增邮件或重复测试。



首轮需修改/失败/修复/复验、本人第四批差异重做、M-13安装卡点及最终停服澄清保留。M-11具体本人观察时刻和个人统计缺测仍空。1.7/2.1继续冻结，不开始其他故事/实验，不暂存、提交或推送Git；未来登记/任免/交接及完整NFR继续待对应故事验证。



以下各段保留各阶段原时点事实，最新状态以上述接受记录为准。



# 当前：故事1.9本人检查与真实QQ闭环完成，等待明确接受



Mock本人15/15及新独立库真实QQ1次收信/用码/改密/双入口/两旧登录失效/同库重启已确认，8029最终停服。S19-R1-001经第二轮原评审独立关闭，当前待修改产品问题0；首轮需修改/失败/修复、本人第四批差异重做、M-13安装卡点及最终停服澄清历史保留。M-11具体观察起止时刻未提供仍为空。



[最终验收汇总](evidence/acceptance/1.9/final-acceptance-summary.md)、[逐项AC证据](evidence/acceptance/1.9/ac-evidence-final.json)、[本人记录](evidence/acceptance/1.9/manual-acceptance.md)。当前review/in-review、accepted_at空、累计已接受50点，1.9的8点未计；等待A明确接受后再同步done。1.7/2.1继续冻结，不开始其他故事或Git暂存提交推送。



以下各段保留各阶段原时点事实，最新状态以上述汇总为准。



# 跨课题组服务器资源使用登记与协调系统



## 故事1.9独立复验通过，开始隔离本人检查



[第二轮原评审](evidence/reviews/1.9/round-02/report.md)已关闭S19-R1-001，当前待修改产品问题0；首轮需修改/失败/修复历史保持。A按D-167分批完成Mock本人检查15/15；第四批差异/重做及M-13安装卡点历史保留，M-11具体观察时刻缺测留空；最终接受仍为空。复用未操作修后副本02，本次[环境核对](evidence/acceptance/1.9/manual-session-03/environment-check.json)，[人工指南](evidence/acceptance/1.9/manual-check-guide.md)。review/in-review、已接受50点；[真实QQ专用新库和单封方案](evidence/acceptance/1.9/real-mail-session-01/pre-send-plan.md)已准备，本轮实际SMTP1次，A已确认真实收信/用码/改密，双入口/旧登录及同库重启待最后本人反馈；1.7/2.1冻结，未暂存提交推送。



## 故事1.9修复送复验时点记录（历史）



首轮独立评审发现1项P2：旧Cookie关闭重置提醒后，公共P03在切回/重开时被同一旧事件再次打断。[首轮报告](evidence/reviews/1.9/round-01/report.md)及两轮失败证据保持。现已在确认重置提醒时复用既有CSRF退出/结果核对，清理当前浏览器的失效登录；没有确认清理时保留错误及手动重试，其他账号会话保持。前端202项/构建、原反例及新两模式公共找回步骤切回开发复测通过；最终相关回归和完整指纹见[修复报告](evidence/reviews/1.9/fix-001/report.md)、[原评审复验请求](evidence/reviews/1.9/fix-001/recheck-request.md)。这不是独立关闭，S19-R1-001仍待原评审复验；review/in-review、人工0/15、真实QQ待验证/发信0、累计50点及冻结1.7/2.1保持。



以下为首轮开发送审时点；最新源码交付为[fix-001完整差异/新增文件/指纹](evidence/reviews/1.9/fix-001/delivery-01/manifest.json)，另有[仅修复增量](evidence/reviews/1.9/fix-001/fix-only.patch)。原delivery-01及全部首轮评审材料不回写为当前修后状态。



当前真实基线/HEAD为`6b94dc1c8b49bc0a25c614372a746819417661df`，main，本故事未提交工作区、索引无暂存。P01→P03同页当前邮箱验证→一次凭据→原子改密已实现，成功后全部旧登录失效，须本人用新密码登录；原ID/资格/角色/head/profile保持，撤销者找回不恢复资格。1.8换邮箱同步废弃旧邮箱grant，换邮箱本身仍不递增登录版本。



最终普通后端464/前端196、构建、本故事两模式Edge158.0.4370.33及重启、原审核/换邮箱/context/IDNA回归通过。首轮459通过/4项旧基线断言失败、修正及重测保持。入口：[逐项AC开发报告](evidence/acceptance/1.9/report.md)、[失败历史](evidence/acceptance/1.9/failure-history.json)、[完整源码/新增文件/指纹](evidence/reviews/1.9/delivery-01/manifest.json)、[新聊天评审请求](evidence/reviews/1.9/new-review-request.md)。



规格in-review、原生review，A本人检查0/15/接受空，真实QQ尚未安排、当前发信0；AC-13真实邮件闭环待验证，不标done。已接受七条业务共50点保持，1.9的8点未计入；1.7/2.1继续冻结，未来登记/任免/交接及完整NFR仍按对应范围接续。不暂存、提交或推送，不开始其他故事。



仅在本故事新隔离副本/虚构配置/MockSMTP验证，未读取个人配置/库/既有凭据。新增0005只在隔离库运行，个人库未升级；个人库维护仍按原停服、备份及授权边界，不直接用个人正常服务作为验收环境。[人工指南](evidence/acceptance/1.9/manual-check-guide.md)每批最多三项，专用工具`uv run --frozen python scripts/password_reset_manual.py start --port 8019`已通过新副本启动smoke，检查尚未开始。



已执行的本故事浏览器命令：`uv run --frozen python scripts/verify_password_reset_runtime.py --output evidence/acceptance/1.9/runtime-01`；复测必须另指定新目录，保留原件。普通后端入口继续自动使用1.8修复的公共隔离机制，不需wrapper。真实QQ必须另列本故事隔离环境、发件/收件地址、用途、预计数量并由A明确确认，不沿用1.8授权，秘密只在本机填写。



## 故事1.8接受收口时点记录（历史）



A在完成Mock环境12项本人检查、真实QQ一封邮件的收信/用码/联系查询/新旧邮箱登录及同库重启闭环，并阅读最终汇总后，明确回复“接受故事1.8”。规格与原生状态已同步done，本故事8点、累计已验收业务50点；7条done、13条backlog，史诗1仍in-progress。接受后首次时钟观测为2026-11-24T22:38:37+08:00（非消息/点击精确时刻）。



当前入口：[接受收口](evidence/acceptance/1.8/closeout.md)、[接受决定](evidence/acceptance/1.8/acceptance-decision.json)、[本人检查记录](evidence/acceptance/1.8/manual-acceptance.md)、[最终验收汇总原件](evidence/acceptance/1.8/final-acceptance-summary.md)。原汇总中的“等待接受”保留其展示时点，不代表当前状态。S18-REVIEW-001已由[第二轮独立复验](evidence/reviews/1.8/round-02/report.md)关闭，无新增问题；首轮有保留结论及隔离失败/保护重跑历史原样保留。



最新完整源码差异及新增文件见[fix-001交付](evidence/reviews/1.8/fix-001/delivery-01/manifest.json)；接受后的[文件清单](evidence/acceptance/1.8/accepted-files.txt)、[指纹](evidence/acceptance/1.8/accepted-manifest.json)及[机械核对](evidence/acceptance/1.8/accepted-state-checks.json)记录当前状态。真实HEAD/main仍为`823de9ab3ca313d9bbb418d137f168154676326a`，Git索引为空；本次仅文件收口，不重跑既有测试，不新增发信、不读写个人库/凭据，不代停隔离服务。未暂存、提交或推送，不开始其他故事，1.7/2.1继续冻结。未来登记、找回、关联修正、角色变更及完整NFR义务保留。



## 故事1.8开发送审时点记录（历史）



**首轮独立评审及修复接续**：未发现1.8新增产品缺陷，但S18-REVIEW-001为P2既有测试隔离缺口，原defer/open和有保留结论保留。现已把配置根/环境/个人文件与库/SMTP网络保护内置到公共pytest前置，普通测试入口无需wrapper；[修复报告](evidence/reviews/1.8/fix-001/report.md)及[原评审复验请求](evidence/reviews/1.8/fix-001/recheck-request.md)。最新完整源码/新增文件/指纹见[fix-001交付](evidence/reviews/1.8/fix-001/delivery-01/manifest.json)，普通后端390项通过，待原评审独立关闭，不自动转done。旧开发全量同样经过该既有配置读取路径，旧“未读取个人配置/凭据”表述不能作为无保留隔离结论；原始记录保留，本轮不回查真实内容确认。本次修复只用虚构配置/隔离副本，未读取个人配置或凭据，真实发信0。



P05已可同页验证新邮箱后更换本人联系/邮箱登录地址；成功前旧址继续生效，成功后原ID、密码、登录版本、资格/角色/head和已核对关联保持。P08读取新当前邮箱，已撤销资格者换邮箱不恢复共享权限。当前为**review/in-review，尚未接受**；1.1—1.6累计已验收42点保持，1.7/2.1继续冻结。



- [逐项AC及开发报告](evidence/acceptance/1.8/report.md)：387后端/180前端、构建、两模式稳定Edge/重启、原审核/context/IDNA回归通过；真实QQ收信待验证，不以Mock替代。

- [每批三项人工指南](evidence/acceptance/1.8/manual-check-guide.md)及[未执行记录](evidence/acceptance/1.8/manual-acceptance.md)：全新虚构隔离副本已准备并smoke，不碰个人库/配置或既有凭据。

- [新聊天独立评审请求](evidence/reviews/1.8/new-review-request.md)、[完整源码差异](evidence/reviews/1.8/delivery-01/source.patch)、[新增/修改清单](evidence/reviews/1.8/delivery-01/files.txt)及[大小/指纹](evidence/reviews/1.8/delivery-01/manifest.json)。基线为`823de9ab3ca313d9bbb418d137f168154676326a`，Git未暂存提交推送。



从项目根运行全新人工隔离副本：`uv run --frozen python scripts/email_change_manual.py start --port 8018`；本机查看新生成虚构口令用`open-login`，Mock收件箱用`open-inbox`。具体独立窗口和操作顺序见指南。当前工具禁止真实SMTP；**真实QQ测试必须先说明隔离测试库、收件地址和换邮箱用途，再等明确确认**，不要把授权码/密码贴聊天。



自动复验：`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`，本故事两模式运行用`uv run --frozen python scripts/verify_email_change_runtime.py --output .analysis/email-change-new-check`（输出目录须为新目录）。当前无新增迁移/依赖，0001—0004/规则/锁原字节保持。登记、找回grant、真实关联修正/角色变更及完整NFR仍按后续故事接续。



## 故事1.6已由A明确接受，状态done



普通管理员/主管理员可在原P10“成员资格维护”选择普通成员，普通确认后撤销；服务端按当前权限和目标重新核验，保留原账号/资料/邮箱/申请及登录版本。旧P08共享请求拒绝，本人仍可原账号重申，经真实审核才恢复普通成员。管理人员须先按角色规则处理；不新增一键恢复、邮件或服务器控制。



开发自检后端346项/前端157项/构建、两模式实际Edge正式撤销/重申重审及重启、原审核和context时序回归通过。首轮新聊天独立评审通过、0项待修改产品问题；A已逐批确认14项本人检查符合，并在[最终验收汇总](evidence/acceptance/1.6/final-acceptance-summary.md)之后明确“接受故事1.6”。规格/原生done，接受后首次时钟观测为2026-11-24T19:14:55+08:00（非消息/点击精确时刻），本故事8点、累计42点；六条done、另14条backlog，史诗1仍in-progress。完整[收口](evidence/acceptance/1.6/closeout.md)、[接受决定](evidence/acceptance/1.6/acceptance-decision.json)、[开发报告](evidence/acceptance/1.6/report.md)、[失败历史](evidence/acceptance/1.6/failure-history.json)、[独立评审](evidence/reviews/1.6/round-01/report.md)、[本人记录](evidence/acceptance/1.6/manual-acceptance.md)及[人工指南](evidence/acceptance/1.6/manual-check-guide.md)。



人工工具只启动本故事虚构隔离副本/MockSMTP；当前本人已完成真实撤销、重申/拒绝/补正/重审及同库重启。项目根运行`uv run --frozen python scripts/revocation_manual.py start`，另一个终端用`open-login`仅本机查看本轮工具口令，`open-browser --profile head|member|target`分别打开独立Edge配置（具体命令见指南）。Windows下该辅助脚本的独立子进程可能不响应Ctrl+C，已验证的限定本副本停止路径及用户终端禁止.ps1时的直接命令见指南文末；不修改执行策略、不广泛终止Python。已做过的副本不要重新prepare覆盖状态。这些动作不读取个人库或个人配置；不要用个人凭据替代。



不暂存、提交或推送Git，不启动子agent或下一故事；1.7/2.1继续冻结。服务器/登记、找回及真实任免交接联动在对应故事验证，不把当前增量当全系统NFR通过或冲刺结束。下方较早记录保留各自时点。



真实HEAD/main为`76cf4af5427a282fb740bb420bf9099ba765e293`，1.6仍为未提交工作区。23份已评审源码及9份规则/锁/迁移保护文件在接受时重新核对一致；[原完整源码差异](evidence/reviews/1.6/delivery-01/source.patch)和旧交付指纹不改，接受后的新增/修改文件及最新摘要见[accepted-files.txt](evidence/acceptance/1.6/accepted-files.txt)、[accepted-manifest.json](evidence/acceptance/1.6/accepted-manifest.json)。仅接受收口，未重新执行测试或停止当前隔离服务。





**故事1.5已由A明确接受，执行规格与原生状态done。** 首轮独立评审通过（0待修改产品缺陷），M-01—M-09九项本人检查已逐批确认。 当前HEAD/main为`1b308e229b64fdb455021b406a01905947ecf6f4`，1.5全部为未提交工作区（含新增文件），未暂存、提交或推送。1.1—1.5已接受、累计34点（1.5计3点）；其余15条backlog，1.7/2.1继续冻结。



有效成员从独立“账号查找”入口按完整平台账号取得已核对课题组与当前已验证邮箱；目标资格撤销仍显示联系方式及停用提示，查询者无资格拒绝。只读同一快照授权/查找，精确大小写、无草稿泄露、晚响应不回填；无新表/迁移/依赖或规则变更。



- [1.5逐AC开发报告](evidence/acceptance/1.5/report.md)、[失败与重测](evidence/acceptance/1.5/failure-history.json)、[新聊天独立评审请求](evidence/reviews/1.5/new-review-request.md)。完整源码差异含未跟踪新增见[交付](evidence/reviews/1.5/delivery-01/source.patch)，全部文件/指纹见[manifest](evidence/reviews/1.5/delivery-01/manifest.json)。

- [最终收口](evidence/acceptance/1.5/closeout.md)、[接受决定](evidence/acceptance/1.5/acceptance-decision.json)、[接受前汇总（历史原件）](evidence/acceptance/1.5/final-acceptance-summary.md)、[已确认九项本人记录](evidence/acceptance/1.5/manual-acceptance.md)、[首轮独立评审通过](evidence/reviews/1.5/round-01/report.md)。[人工指南，每批三项](evidence/acceptance/1.5/manual-check-guide.md)供复现；当前隔离甲乙已受控撤销，重新完整复现需先停服务再prepare；随后启动：`uv run --frozen python scripts/lookup_manual.py start`，打开[8015登录](http://127.0.0.1:8015/login)。旧副本保留；需新前置执行`uv run --frozen python scripts/lookup_manual.py prepare`。

- 自动复验：`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`；新查询真实Edge：`uv run --frozen python scripts/verify_lookup_runtime.py --output .analysis/lookup-new-check`（新目录）。仅虚构隔离库/MockSMTP，个人库/既有凭据不读取，真实邮件0。机器自检不替代A操作。



以下1.4及更早说明保留历史时点；当前以本页首段、sprint-status和1.5最终收口为准。



**故事1.4已由A明确接受，执行规格与原生故事状态done。** M-01—M-15本人检查均符合，第三轮独立复验通过，四项问题全部关闭；首轮、第二轮“需修改”保留。1.1—1.4累计已验收业务31点（13+5+5+8），T-01/T-02不计点。另16条backlog，史诗1仍in-progress，1.7/2.1继续冻结。



接受首次可靠工具观测为`2026-11-24T02:03:02.094483+08:00`（非用户消息发送/点击精确时刻）。真实HEAD/main及本地origin/main仍为`289a9a443a31e95a308a2eacaad70b3f2e02b939`；故事1.4全部为未提交工作区，尚未暂存、提交或推送，不开始1.5。



当前admin/head从P09“管理”进入P10“成员管理”，同页核对pending申请；通过在同一事务保存已核对profile、active/member及申请approved，未通过保存私有原因。本人P04/P05读实际结果、补正重提。服务端锁后重核当前权限、版本、状态及平台唯一；不任命管理员、不改head。草稿同版本可主动核对后保留并明确尚未保存；新版清旧决定/原因，须重新核对填写，不自动重放。身份核实时安全隐藏旧资料，“管理”导航按正式层级高亮。



- [接受决定](evidence/acceptance/1.4/acceptance-decision.json)、[最终收口](evidence/acceptance/1.4/closeout.md)、[本人检查与原始反馈](evidence/acceptance/1.4/manual-acceptance.md)。[接受前汇总](evidence/acceptance/1.4/final-acceptance-summary.md)保留原字节，其“等待接受”为原时点事实。

- [最新完整源码差异](evidence/reviews/1.4/accepted-delivery-01/source.patch)、[全部修改文件（含未跟踪）](evidence/reviews/1.4/accepted-delivery-01/files.txt)、[证据清单](evidence/reviews/1.4/accepted-delivery-01/evidence-index.md)、[原字节指纹和大小](evidence/reviews/1.4/accepted-delivery-01/manifest.json)。源码补丁从真实HEAD在临时目录实际重放，无新ZIP或历史递归包。

- [第三轮独立复验通过](evidence/reviews/1.4/round-03/report.md)、[004关闭](evidence/reviews/1.4/round-03/finding-resolution.json)：最终118前端、构建及两模式相关Edge/runtime通过，新增问题0。产品源码保持复验时状态，接受阶段只核对文档/状态/指纹，不重复测试套件。

- 历史[首轮需修改](evidence/reviews/1.4/round-01/report.md)、[第二轮需修改](evidence/reviews/1.4/round-02/report.md)、[001—003关闭](evidence/reviews/1.4/round-02/finding-resolution.json)、[fix-001](evidence/reviews/1.4/fix-001/report.md)、[fix-002最终修复](evidence/reviews/1.4/fix-002/report-02.md)及失败/重测保持。原105前端和修复交付是当时时点，不作当前最终数量/指纹。

- [开发报告/逐AC证据](evidence/acceptance/1.4/report.md)、[开发失败/重测](evidence/acceptance/1.4/failure-history.json)、[新评审请求](evidence/reviews/1.4/new-review-request.md)。开发后端全量301、第二轮相关后端35通过，最终前端118；开发/独立/人工各阶段不混称同一轮全量测试。

- [已完成人工检查的隔离复现指南](evidence/acceptance/1.4/manual-check-guide-02.md)、[启动助手](evidence/acceptance/1.4/manual-session-01/start.py)。虚构账号经原注册/登录/申请API及T-02真实CLI准备；随机口令只在.analysis私有文件，不入聊天/证据/Git。复现不新增本人检查结果。

- 历史已接受并上传：[T-02](evidence/acceptance/T-02/closeout.md)、[T-01](evidence/acceptance/T-01/closeout.md)、[1.1](evidence/acceptance/1.1/closeout.md)、[1.2](evidence/acceptance/1.2/closeout.md)、[1.3](evidence/acceptance/1.3/closeout.md)。



1.4开发起始曾只读核对个人库为迁移1/2、无head，前后字节相同；这是历史观测，人工/接受轮未读取或修改个人库。0001—0004原字节/摘要、SQL LF及锁文件保持，无新增迁移。本故事测试/人工用隔离库及MockSMTP，真实发信0。个人库以后如需迁移/引导仍须先明确目标、备份和变更并由A确认；真实发信另确认地址/用途。真实撤销、角色任免、服务器/登记、完整NFR和跨组外部价值仍按正式来源接续。



从项目根自动复验（每轮指定新输出目录）：



```powershell

uv run --frozen python -m pytest -v -s

npm.cmd --prefix frontend test

npm.cmd --prefix frontend run build

uv run --frozen python scripts/verify_review_runtime.py --output .analysis/review-new-check

```



正常演示须使用合法head的隔离副本；bootstrap仅开放本人事务，不能审核。以下已交付故事说明保留原阶段范围，当前状态以本页首段、原生sprint-status及接受记录为准。



## T-02隔离自动演示



从项目根执行（已有锁定依赖时）：



```powershell

npm.cmd --prefix frontend run build

uv run --frozen python scripts/verify_bootstrap_runtime.py --output .analysis/t02-new-check

```



输出目录须为新目录。工具把当期源码和构建复制到.analysis下临时目录，仅该目录配置/数据库参与演示；MockSMTP准备虚构账号，停止bootstrap后运行真实CLI及正常模式。随机工具密码只在临时私有文件/子进程内存，输出不含密码；结束清理临时应用目录。它是开发自动验证，不等于A人工验收，也不用于个人库。



## 不使用个人数据的1.3人工前置



从项目根依次执行：



```powershell

npm.cmd --prefix frontend run build

uv run --frozen python scripts/verify_membership_runtime.py --worker --port 8013

```



打开 [隔离登录页](http://127.0.0.1:8013/login)。工具经真实注册API创建虚构账号，强制临时库/MockSMTP/CSRF，另用明确标注的合法fixture准备未通过/通过/撤销状态；无网页自批准，不发真实邮件、不碰个人库。随机工具口令只存被忽略的 `.analysis/membership-test-login.json`，用本机编辑器查看，勿贴到聊天、证据或Git。先用`Apply_新`检查首次申请；其余账号与每批最多三项预期见[指南](evidence/acceptance/1.3/manual-check-guide.md)。Ctrl+C停止，重启重置前置。A本次11项本人检查及明确接受已记录，重启工具仅供以后隔离复现，不新增人工结果。



## 不使用个人数据的1.2人工检查



已有依赖时，从项目根执行：



```powershell

npm.cmd --prefix frontend run build

uv run --frozen python scripts/verify_auth_runtime.py --worker --port 8012

```



打开[隔离登录页](http://127.0.0.1:8012/login)。工具强制临时库/MockSMTP/CSRF，经真实注册API创建`Login_甲`和`Login_乙`两个虚构none/member账号；仅工具测试密码为`FictionalAuth_甲`。不是生产默认账号，无成员或管理权，不发真实邮件、不触碰个人库；Ctrl+C停止，重启重新准备。邮箱、独立窗口、逐步预期及未执行人工记录见[指南](evidence/acceptance/1.2/manual-check-guide.md)。



## 第一次启动（Windows PowerShell）



先安装本机工具种子：Python 3.14.5、uv 0.13.9、Node 24.16.0（npm 11.13.0）。不需要安装BMAD才能运行应用。以下所有命令从项目根执行：



```powershell

Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'

uv sync --frozen --group dev

npm.cmd --prefix frontend ci

uv run python backend/manage.py configure-local

uv run python backend/manage.py init-db

npm.cmd --prefix frontend run build

uv run python backend/manage.py serve --mode bootstrap

```



打开 **http://127.0.0.1:8000/register**：先填写系统登录名、本人可收信邮箱和密码，再在同页填写验证码。注册成功自动回到 **/login**，明确提示邮箱已验证、须由本人登录且尚无成员资格。现在可用邮箱或系统登录名与同一当前密码登录，进入 **/account**“我的账号”摘要，再进入 **/membership**“成员资格”办理本人申请/查看结果；“退出登录”回登录页。已有注册账号可直接打开 **http://127.0.0.1:8000/login**，不必再次真实注册。登录、读取和退出不发邮件。未配置邮件时给出“邮件依赖未配置”，不会创建正式账号或假发码。



首页和`/setup`仍是运行准备，注册/登录/我的账号/成员资格入口均可深链接刷新；未知API/静态资源保持JSON404。终端按Ctrl+C停止。



`configure-local`仅首次使用，在已忽略的`instance/config.toml`生成两个独立随机秘密，不输出秘密、不覆盖旧文件；已有配置时跳过。`init-db`应用0001元数据、0002账号/注册、0003当前申请/最小已核对资料和0004唯一head/保护约束，只升级结构，不创建账号或head。0003/0004仅在隔离库验证升级，本轮未改个人库。本机原0001库已通过自动backup后升级，证据见[local-upgrade.json](evidence/acceptance/1.1/local-upgrade.json)。请先停止已有旧服务再串行运行迁移。构建产物`frontend/dist`被忽略，UI改后重新构建。



## 开发两终端



终端一从项目根执行：



```powershell

uv run python backend/manage.py dev --mode bootstrap

```



终端二从项目根执行：



```powershell

npm.cmd --prefix frontend run dev

```



只打开 **http://127.0.0.1:5173/**。Vite将相对`/api`代理到本机5000端口，Flask调试器关闭，所有进程只监听127.0.0.1。不要把Vite启动当成Waitress演示。若5000占用，终端一加`--port 5001`，终端二先设置`$env:BACKEND_PORT='5001'`；Vite默认5173严格占用检查，亦可`run dev -- --port 5174`，浏览器使用实际端口。演示可用`serve --mode bootstrap --port 8001`改端口。



## 配置与正常模式边界



后端先读固定的`instance/config.toml`，再读同名进程环境变量，代码内测试覆盖仅用于测试。`.env.example`是脱敏键名示例，**应用不自动读取.env**；TOML示例见[config.example.toml](config.example.toml)。`DATABASE_PATH`相对项目根解析，默认`instance/app.sqlite3`，不放前端目录或网络共享盘。必需秘密缺失、过短、相同或仍是占位符会拒绝。两个秘密需长期保留；改动会分别影响会话/未完成验证流程。



本轮起QQ SMTP适配已实现，配置仍只在本机`instance/config.toml`填写。QQ网页版先到设置中的账号/账号与安全，启用IMAP/SMTP或POP3/SMTP服务，按QQ当前身份核验流程生成授权码。只在本机保存，不发到聊天、截图、日志或Git。



确认QQ账号设置支持后，在本机配置末尾填写（同名键只能出现一次）：



```toml

SMTP_HOST = "smtp.qq.com"

SMTP_PORT = 465

SMTP_TLS_MODE = "ssl"

SMTP_USERNAME = "在本机填发件QQ邮箱"

SMTP_FROM = "在本机填相同发件QQ邮箱"

SMTP_APP_PASSWORD = "只在本机填QQ邮箱授权码"

SMTP_TIMEOUT_SECONDS = 15

```



465/SSL使用证书验证；也支持账号实际允许的STARTTLS配置，不使用明文SMTP。不要把QQ登录密码当授权码。配置后重启bootstrap服务；只显示配置是否齐备，未发送前不能声称真实可用。自动测试强制MockSMTP，不会使用此配置。



**真实发信另需确认收件地址和“故事1.1注册验证”用途后才进行。** 配置完成不等于授权助手发信；页面“获取注册验证码”和“重新获取验证码”都会发起真实SMTP。六十秒前服务器拒绝不发新码；合法生成新码即废旧，发送失败也不恢复。接受仅说明邮件服务接受，真正收信和用码完成另留证。



重发时需再次填写注册密码用于本次资料；直接输入已收验证码完成无需再填密码。返回修改资料/刷新会丢失页面流程能力，重新办理仍受同邮箱60秒限制。最终提交结果不明时先点“核对注册结果”，不自动重复注册。



`test`必须显式设置，工厂先分配临时文件库和模拟SMTP，忽略传入的真实数据库目标/发送通道且强制CSRF启用。`bootstrap`提供运行准备、CSRF、故事1.1注册、1.2登录/本人摘要/退出及1.3本人申请/结果/补正/重申；共享/管理能力在bootstrap保持关闭。T-02本机命令为`uv run --frozen python backend/manage.py bootstrap-head --mode bootstrap --login 指定系统登录名`，显示实际目标并交互核对版本/平台账号/课题组/脱敏来源，默认不确认。已有head拒绝覆盖。完成后停止bootstrap，用`serve --mode demo`正常启动并以原密码登录。无效/缺失head时development/demo退出1；demo还必须存在前端构建。个人库执行前须按T-02指南单独确认。



## 迁移和故障处理



停掉所有应用进程后，**单个终端串行**执行`uv run python backend/manage.py init-db`。迁移按连续编号校验SHA-256，校验已有脚本与SQLite user_version；后续旧库升级先用SQLite backup写同目录带UTC时刻的`.bak`，整批DDL/版本元数据在显式事务中共同提交或回滚。不要改已应用脚本、手工改版本或删库来“修好启动”。当前迁移链为0001/0002/0003/0004/0005；测试里的0006未来迁移探针只在临时目录，不属于应用迁移。



结构不一致、脚本失败或库损坏时，保存原库/备份和错误，停止正常服务并核对迁移。恢复须在停服后先备份当前状态，将已有备份恢复到另一本机路径，用该路径运行校验并核对当期业务关系后再切换DATABASE_PATH。T-02原有账号/申请/profile/head验证保留；故事2.8新增完整虚构业务库SQLite backup、另路径恢复及正常启动/登记规则验证，证据见evidence/acceptance/2.8/report.md。个人库未操作，不提供个人库自动恢复命令。


编号迁移由根`.gitattributes`的`/backend/migrations/*.sql text eol=lf`固定Git提交规范化与后续检出为LF，覆盖后续同目录SQL，不改全局`core.autocrlf`。迁移仍严格计算原始字节SHA-256，SQL内容、空白或注释被改动也会拒绝。请编辑器保存SQL为UTF-8/LF；属性不会立即改写已存在的CRLF工作区文件，`.gitattributes`必须与源码一起交付。当前0001本来就是LF，现有本机库保存相同摘要，无需改SQL或库。将来如遇已有CRLF工作区，先保存本地改动并核对原始LF文件/库摘要，再重新检出对应的已核验版本；不要直接批量转换历史脚本、运行`git add --renormalize .`或改库摘要掩盖异常。仅凭本属性不能保证兼容历史上用CRLF摘要初始化的数据库；本次未发现该类库，也未自动转换任何库。



真实Git隔离仓库回归入口：`uv run --frozen python -m pytest backend/tests/test_git_checkout.py backend/tests/test_migrations.py -v -s`。它实际执行Git入库过滤和`checkout-index`，验证旧库跨检出、后续CRLF迁移转LF、原始摘要不变及真实修改拒绝；不对主项目暂存或提交。首轮“需修改”、[fix-001修复](evidence/reviews/T-01/fix-001/report.md)、[第二轮复审通过](evidence/reviews/T-01/round-02/report.md)及[A人工接受](evidence/acceptance/T-01/manual-acceptance.md)分别保留，不将后续通过倒改为首轮通过。



## 实际验证与人工验收



```powershell

uv run --frozen python -m pytest -v -s

npm.cmd --prefix frontend test

npm.cmd --prefix frontend run build

# 每次指定新的输出目录，失败证据不覆盖

uv run --frozen python scripts/verify_membership_runtime.py --output .analysis/membership-new-check

uv run --frozen python scripts/verify_auth_runtime.py --output .analysis/auth-new-check

uv run --frozen python scripts/verify_registration_runtime.py --output .analysis/registration-new-check

uv run --frozen python scripts/verify_runtime.py --clean --output .analysis/clean-new-check

```



注册验证脚本仅在隔离进程中强制MockSMTP、固定虚构码和临时数据，不连接真实SMTP；正式应用没有测试收件API或固定验证码。使用已安装稳定Edge的独立无界面配置，验证页面和键盘，并实际丢弃最终响应再核对已保存结果。该自检不能代替A亲自操作或真实QQ收信。



最新结果、失败与重测入口为[1.1最终收口](evidence/acceptance/1.1/closeout.md)及[第二轮复验](evidence/reviews/1.1/round-02/report.md)，[原开发报告](evidence/acceptance/1.1/report.md)保留原时点结果。原T-01的38项后端/4项前端、两轮评审、人工接受均保留在[原收口](evidence/acceptance/T-01/closeout.md)，不重写历史。Windows若阻止`pytest.exe`，用相同锁定pytest的`python -m pytest`入口，不更改系统策略。



真实QQ收信并用码完成记录见[真实邮件结果](evidence/acceptance/1.1/real-mail-summary.md)。A的[逐批人工记录](evidence/acceptance/1.1/manual-acceptance.md)包括精确1280×720/100%、1440px参考及640窄窗、两步键盘、长地址、到期/五错、刷新/重发/旧新码、失败/未知及结果不明后核对；已按实际反馈验收并明确接受。异常检查使用[独立test/MockSMTP验收工具](evidence/acceptance/1.1/manual-tools/README.md)，其模拟收件箱不会向真实邮箱投递，不属于正式产品页面。原不完整尝试和补验分别留证，无需无理由重复真实收信或已通过项目。完整NFR-1、E1-R1—R4及1.8/1.9各自真实邮件按后续故事接续；NFR-2不适用1.1。T-02已按本轮范围接受；课程CONCERNS、实验门禁及外部价值验证继续保留。



## 原规划阶段资料（历史背景）



本仓库用于 BMAD 课程作业。题目为“跨课题组服务器资源使用登记与协调系统”。产品简报与PRD均已由本人批准，UX及架构文档已定稿；业务实现和验收留待后续阶段。



## 规划阶段进度记录



- Git、Node.js、npm、Python 和 uv 已验证可用。

- BMad Core 和 BMad Method 均已安装，版本固定为 **6.12.1**。

- 已集成 Codex，安装了 29 个技能。

- BMAD 的聊天语言和文档语言均为中文。

- 本地 Git 仓库已初始化，主分支为 `main`。

- 当前采用逐步确认的操作方式，不启动并行子 agent。

- 产品简报已于 2026-11-20 由本人最终确认，状态为 `approved`。

- PRD已于2026-11-21由本人最终批准，状态为 `final`；收口规则已纳入，已顺序核对输入及检查文稿，没有独立或并行评审。

- UX两份主文已于2026-11-21整理为`final`，包含12种页面、权限与异常、共用组件，以及本人选定的深蓝/蓝紫配色和左侧文字导航；按D-066补充两页静态参考并顺序完成完整性、权限异常及视觉检查。UX中确认的两项业务补充已按D-045、D-052回写PRD。文档定稿和检查不代表已做用户测试或业务验收。

- 已辨认三个业务方向、十二类候选完整目标，正式史诗和故事尚未拆分，课程数量未记为最终达标；他人使用价值、管理员参与及持续更新意愿仍未验证。

- 架构采用Vue3、Flask分层单体、sqlite3/SQLite、签名Cookie加当前权限核验、本机统一提供及QQ SMTP。七条实质ADR、数据/接口/测试/运行契约已形成；按D-080授权补齐验证码重发失败规则并同步PRD/UX，D-082为用户密码实质修改，工时最新按D-086三周多且不确定记录。全部顺序执行，无独立或并行评审。



环境历史记录见 [evidence/environment.txt](evidence/environment.txt)，本轮版本观察在架构目录。PRD及架构的应用验证条件是计划，不是通过结果；尚未实现业务代码或开展应用验收。架构阶段只在临时数据库核对SQLite机制，未替代NFR；历史环境与当前PATH可能不同。



## 架构设计



| 材料 | 路径 |

| --- | --- |

| 架构交付入口 | [架构README](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/README.md) |

| 主文与七条ADR | [ARCHITECTURE-SPINE.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md) |

| 数据、权限、事务、邮件和接口 | [technical-contract.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md) |

| 测试与两项NFR | [verification-plan.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md) |

| 后续本地启动合同 | [local-runbook.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/local-runbook.md) |

| 顺序检查报告 | [validation-report.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/validation-report.md) |



## UX与静态参考



| 材料 | 路径 |

| --- | --- |

| UX交付与检查入口 | [UX README](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/README.md) |

| 统一视觉规则 | [DESIGN.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md) |

| 页面、流程、权限与状态 | [EXPERIENCE.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md) |

| 选定服务器详情静态参考 | [server-detail.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/server-detail.html) |

| 确认与降级提醒静态参考 | [dialog-states.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/dialog-states.html) |

| 管理主页面静态参考 | [management-home.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/management-home.html) |

| 成员资格页静态参考 | [membership.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/membership.html) |

| 三项顺序检查报告 | [validation-report.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/validation-report.md) |



静态参考数据为虚构，用户选图、文稿或渲染检查不等于原型操作、用户测试或功能验收。真实参与、邮件、工时及技术细化等事项见EXPERIENCE末节。



## PRD与过程材料



| 材料 | 路径 |

| --- | --- |

| 已批准的PRD | [prd.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md) |

| 选项影响、证据及十二目标承载分析 | [addendum.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/addendum.md) |

| 逐轮过程记录 | [.memlog.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/.memlog.md) |

| 记忆审计及四份输入核对入口 | [memlog-audit.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/memlog-audit.md) |

| 七维质量检查 | [review-rubric.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/review-rubric.md) |

| 顺序结构与文字检查 | [editorial-review.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/editorial-review.md) |



## 产品简报与过程材料



| 材料 | 路径 |

| --- | --- |

| 已确认产品简报 | [brief.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/brief.md) |

| 事实细节、范围比较与课程评估 | [addendum.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/addendum.md) |

| 逐轮事实、假设与决定 | [.memlog.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/.memlog.md) |

| 人工判断与关键取舍 | [decision-log.md](decision-log.md) |

| 顺序文档检查与记录审计 | [editorial-review.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/editorial-review.md) |



## 目录说明



| 路径 | 用途 |

| --- | --- |

| `_bmad/` | BMAD 安装文件、配置、脚本和工作流目录 |

| `.agents/skills/` | Codex 使用的 BMAD 技能入口 |

| `_bmad-output/` | 产品简报及后续 BMAD 产物的输出目录 |

| `evidence/` | 实际环境检查和后续验证证据 |

| `BMAD作业_单人逐步操作手册.md` | 本地提供的课程操作指南，不代表其中的任务已完成 |



## 复现 BMAD 开发环境



1. 准备 Git、Node.js（包含 npm/npx）、Python 和 uv，已验证版本见环境记录。

2. 在项目根目录运行指定版本的安装命令：



   ```powershell

   npx.cmd bmad-method@6.12.1 install

   ```



3. 核对安装目录；选择官方 BMad Method 模块和 Codex 集成。聊天与文档语言选中文，不安装额外社区模块和旧版兼容技能。

4. 安装完成后，让 Codex 读取 `.agents/skills/bmad-help/SKILL.md`，核对安装记录和实际工作流入口。



`_bmad/config.user.toml` 和 `_bmad/custom/config.user.toml` 属于本机个人配置，已被 Git 忽略。重建环境时应重新填写称呼和语言等个人选项。



教师讲义 `BMAD讲义+作业.pptx` 和临时分析目录 `.analysis/` 仅保留在本机。项目范围确定并完成实现后，再补充应用启动、测试和验收方法。





2026-11-24T00:01:04.755551+08:00 故事1.4 fix-002：接续原评审round-02新增P2 S14-REVIEW-004，草稿绑定账号/申请版本/当前资格，所有目标快照统一核对；同版本保留，版本或状态变化清旧决定/原因/字段并要求重新核对。新增反例修前106通过/7失败，修后最终117前端/构建、两模式真实503→恢复v1→另一会话拒绝→本人补正v3→列表重选清旧草稿、空决定不POST及人工重新填写保存v4通过；原三项修复Edge与原审核正常链路/重启两模式回归通过。系统Python缺依赖的工具失败及虚拟环境重跑、新反例和原历史全部保留。004仅开发自检通过，待原评审独立关闭；原001—003已关闭、首轮及第二轮需修改不回写。规格in-review/原生review，人工检查/接受空，2会话/累计PC7/ADR0和已验收23点保持；个人分钟/等待/消息数缺测留空。不读写个人库、真实邮件0，不开始下一故事或Git暂存提交推送。交接evidence/reviews/1.4/fix-002/recheck-request.md，最新完整差异delivery-01，修复增量fix-only.patch。





2026-11-24T00:06:46.232070+08:00 故事1.4 fix-002最终边界接续：交付核对发现本轮新增的retry新版分支清草稿后未重绑当前pending版本，重新填写也被拦住；新增118项中117通过/1失败后修复，最终118前端/构建通过。两模式retry真实新版→新填写手动保存、004列表重选最终重测、原三项Edge及原审核完整runtime/重启最终重测均通过。原117项及delivery-01/report.md/final-checks.json是较早时点，全部保留；最新report-02.md/recheck-request-02.md/fix-only-02.patch/delivery-02/final-checks-02.json。本次边界遗漏属于004同一草稿归属修复的开发修正，不独立关闭004、不重复PC/会话。首轮/第二轮需修改、原三项关闭、review/in-review、A检查接受空、23点/2会话/PC7/ADR0保持；个人工时/等待空，个人库/真实邮件/下一故事/Git写入0。





2026-11-24T00:31:43.406428+08:00 A明确开始1.4隔离人工检查，每批最多三项。已核对原人工M-01—M-12全空，当前已记录本人完成0；另建第三轮复验代码的隔离副本（旧构建与当前不一致，旧副本保留），原API五账号/MockSMTP+T-02真实CLI，无审核状态fixture。新入口evidence/acceptance/1.4/manual-session-01/start.py，说明manual-check-guide-02.md；启动机器自检通过但未算A结果，8014留给本人启动。第一批M-01—M-03待反馈；M-13—M-15追加覆盖原因保留、新版清草稿与重新填写、身份核实，导航在M-03覆盖。仍review/in-review、A接受空/23点、2会话/PC7/ADR0；个人工时/等待缺测空，个人库未读写/真实邮件0，不开始1.5或Git写入。





2026-11-24T01:57:54.224786+08:00 故事1.4人工M-01—M-15已逐批收到A符合预期反馈，重点原因保留/新版清草稿及重填/身份核实/管理导航均有本人确认，原误操作定位和指导遗漏/补查及锁释放历史保留。产品源码与第三轮复验保持一致，四项产品问题已独立关闭。最终验收汇总evidence/acceptance/1.4/final-acceptance-summary.md，等待A单独明确是否接受；不是接受或done，review/in-review、accepted_at空、累计23点/2会话/PC7/ADR0保持。未重跑既有测试套件；人工正常demo隔离/MockSMTP，真实邮件0，个人库未读写，未开始1.5/冻结候选或Git写入。





## 本次Git提交与上传



本轮助手未暂存、提交或推送。A自行执行的[准确文件清单、校验及上传步骤](evidence/experiment-a/run-01/git-handoff-01/README.md)已准备。为保留历史证据原字节，暂存命令单次使用-c core.autocrlf=false，不修改全局配置或项目规则；随后校验暂存blob与本机清单一致。



## 故事2.7开发自检送review

原服务器清单停用与该台全部当时未结束登记原子管理关闭已实现；包含资格撤销遗留和管理者本人，保留self及其他服务器。P11普通确认/取消、原ID当前结果核对及P07已知终态保护就绪；系统不控制AutoDL、不宣称已释放资源，重新启用留2.8。

[逐AC自检报告](evidence/acceptance/2.7/report.md)、[真实基线/完整源码差异/新增全文/指纹](evidence/acceptance/2.7/delivery/manifest.json)、[新聊天独立评审请求](evidence/acceptance/2.7/independent-review-request.md)、[每批最多三项本人指南](evidence/acceptance/2.7/manual-check-guide.md)。当前review/in-review，不是人工接受，累计仍15条107点。O26-01、Git六项/D22-01、R1—R3、未来义务及实验A原观察截止继续保持。

本人检查仅在独立评审后，项目根PowerShell运行`uv run --frozen python scripts/server_disabling_manual.py prepare`，再`start`、`open-login`及`open-browser --profile head`/`--profile owner`。工具新建虚构隔离副本，随机工具口令只在本地私有文件查看，不入聊天或Git；限定本工具`stop`并`status`核对进程，勿改用个人库。当前最终源码/构建、角色及启停/重启机器预检通过，服务已停止，人工结果空。

自动复验使用`uv run --frozen python scripts/run_server_disabling_check.py 新标签 -- python -m pytest --ignore=backend/tests/test_git_checkout.py -v -s`，`npm test --prefix frontend`及`npm run build --prefix frontend`；两模式入口`uv run --frozen python scripts/verify_server_disabling_runtime.py --output 新证据目录`。标签和输出目录须全新以保留失败。Git六项不执行、不计通过；本轮全套旧预期失败与针对性复验的具体范围见报告，不将去重覆盖冒称最后一次全套全绿。


## 故事2.7正式接受（D-210，2026-12-03）

A在最终验收汇总后明确“接受故事2.7”（D-210）。独立首轮评审通过、有保留项，新增待修产品缺陷0项；M01—M15实际反馈齐备。原生/规格done，本故事13点，累计16条120点；第二轮接受6条52点，剩4条42点。Git原六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及未来启用/角色/E1-R4/全系统义务继续。实验A仍观察至2026-12-07T19:56:03+08:00，未结算。原失败/修复/重测、评审及人工澄清/定位历史保持。本次只同步文档状态，源码/构建/规则/迁移/锁及索引保持，虚构服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.8；史诗/回顾状态不变。

[接受收口](evidence/acceptance/2.7/closeout.md)、[接受决定](evidence/acceptance/2.7/acceptance-decision.json)、[逐AC人工/技术汇总原件](evidence/acceptance/2.7/manual-session-01/final-acceptance-summary.md)、[已接受材料指纹](evidence/acceptance/2.7/accepted-manifest.json)。此前review及未验收描述保留为阶段历史，当前状态以本次决定及原生跟踪为准。系统只维护清单和人工登记，不控制AutoDL、不宣称已释放真实资源。


## 故事3.1开发自检送review（2026-12-04，D-213）

当前head可从管理→角色与交接，在独立P12同页核对有效普通成员并确认任命；被任命者沿原会话核实后取得普通管理能力及原成员能力。任命只改原账号管理身份，目标revocation_seq/demotion_seq及head版本按D-112核对；旧身份/旧目标/未知结果/悬挂请求不自动重放。没有开放降级或交接。

[逐AC自检报告](evidence/acceptance/3.1/report.md)、[失败与重测](evidence/acceptance/3.1/failure-history.md)、[完整差异/新增全文/指纹](evidence/acceptance/3.1/delivery/manifest.json)、[新聊天独立评审请求](evidence/acceptance/3.1/independent-review-request.md)、[每批最多三项人工指南](evidence/acceptance/3.1/manual-check-guide.md)。当前review/in-review只表示开发自检交付，独立评审及A人工0/15、接受空；累计仍17条128点，余3条34点，不标done。

最终后端收集935项：当时全套932通过，新增三项以竞争/联动专项通过，未最后重跑全套935；前端540/最终构建、最终后端任命/bootstrap90项、最终runtime-04两模式Edge及重启通过，具体范围见报告。Git六项未执行、D22-01、O26-01、未来正式降级/交接/最终全系统义务及R1—R3保持，实验A继续至北京时间2026-12-07 19:56:03，不提前结算。

本人副本已新建并预检、仍未任命且已停止。评审通过后在项目根PowerShell运行`.\.venv\Scripts\python.exe scripts/administration_manual.py status`再`start`，用`open-login`仅本机查看新虚构口令，用`open-browser --profile member`先保留甲原member会话，再用`open-browser --profile head`打开独立head窗口。限定本工具`stop`/`status`，不换个人数据库。再次prepare会新建副本，原人工操作开始后不要重复prepare。

自动复验：`.\.venv\Scripts\python.exe scripts/run_administration_check.py 新标签 -- python -m pytest backend/tests --ignore=backend/tests/test_git_checkout.py -q`，空npm配置前端测试/构建同runner；两模式入口`python scripts/verify_administration_runtime.py --output 新证据目录`（使用项目.venv）。标签/输出目录须新建以保留失败。没有Git暂存/提交/推送或规则修改。


## 故事3.1首评R31-01开发修复，等待原评审复验

独立首轮结论“需修改”保持，R31-01为P2/open。当前操作有效性、已核实身份代次、页面生命周期及后续键盘/指针/当前DOM焦点共同约束异步定位，旧选择/任命不抢焦点；当前错误反馈和恢复仍定位，焦点保护不取消许可读取或自动重放写入。

[修复报告及执行范围](evidence/reviews/3.1/fix-001/report.md)、[完整故事差异/修复增量/指纹](evidence/reviews/3.1/fix-001/delivery/manifest.json)、[发给原评审聊天的复验请求](evidence/reviews/3.1/fix-001/recheck-request.md)。原开发交付和首评材料原字节保留；当前继续review，不代表问题已独立关闭。原人工副本未操作，但构建已变化，不应按旧指南直接开始；待原评审通过后再重新准备、预检并逐批本人检查。
