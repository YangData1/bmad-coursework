---
title: "史诗与故事拆分：输入清单核对"
status: workflow-complete
created: 2026-11-21
updated: 2026-11-22
workflow: bmad-create-epics-and-stories
currentStep: step-04-final-validation
stepsCompleted: ['step-01-validate-prerequisites', 'step-02-design-epics', 'step-03-create-stories', 'step-04-final-validation']
inputConfirmation: confirmed
requirementsConfirmation: confirmed
---

# 输入清单核对

实际工作目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。

已加载技能：`D:\UserData\Documents\ChatGPT\软件工程项目\.agents\skills\bmad-create-epics-and-stories\SKILL.md`。

最初核对步骤为[step-01-validate-prerequisites.md](../../../../.agents/skills/bmad-create-epics-and-stories/steps/step-01-validate-prerequisites.md)，当前已顺序进入[step-03-create-stories.md](../../../../.agents/skills/bmad-create-epics-and-stories/steps/step-03-create-stories.md)。技能配置解析成功，无前置/后置激活步骤及额外持久事实。项目配置使用中文；用户明确为零基础，交流按此说明，不沿用配置中的 intermediate 假定。

本记录保存输入发现和状态核对。用户已确认输入（D-087）、需求清单（D-088）、三史诗（D-089）、1.1—1.9和相应准备范围（D-090—D-098）、史诗1汇总及进入史诗2（D-099），以及故事2.1—2.3（D-100—D-102）、修订后2.4（D-105）和2.5—2.8（D-106—D-109）。前两步完成，当前第3步史诗2的8条故事已逐条确认；已确认故事20条、超过数量最低门槛，史诗2汇总及进入史诗3已获D-110确认，3.1—3.3另获D-111—D-113确认，D-112同时批准对3.1的既有字段目标快照细化；当前单条故事及史诗3/全套覆盖/依赖汇总已于D-114确认，规模方法/参照及首批四条已获D-115确认，第二轮四条已获D-116确认，第三轮四条已获D-117确认，第四轮四条已获D-118确认，第五轮最后四条已获D-119确认，20条估点全部确认，实验候选为AI建议且待实验设计确认；全部实施未开始。

## 拟纳入的直接输入

以下13份文件均已发现且非空。PRD及两份UX主文、架构主文均标记 `final`；PRD保留批准日期2026-11-21。配套文件是主文的细节和来源，不是另一套需求或架构。

| 输入 | 文件 | 核对说明 |
| --- | --- | --- |
| PRD | [prd.md](../../prds/prd-软件工程项目-2026-11-20/prd.md) | 已批准，含三次同日定向补充说明 |
| PRD补充 | [addendum.md](../../prds/prd-软件工程项目-2026-11-20/addendum.md) | 已读取；保留课程承载分析、选项和证据边界，不直接转换成已批准故事 |
| 生效修订 | [amendment-2026-11-21-reapplication.md](../../prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-reapplication.md) | 已读取；D-045，原账号重申、重审及普通资格恢复 |
| 生效修订 | [amendment-2026-11-21-server-reenable.md](../../prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-server-reenable.md) | 已读取；D-052，原服务器对象重新启用、旧登记不恢复 |
| 生效修订 | [amendment-2026-11-21-verification-resend.md](../../prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-verification-resend.md) | 已读取；D-080，合法新码生成即废旧、发送失败不恢复、结果未知如实提示 |
| UX视觉 | [DESIGN.md](../../ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md) | 已全文读取；正式视觉与组件契约 |
| UX行为 | [EXPERIENCE.md](../../ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md) | 已全文读取；正式页面、流程、状态、权限及可操作性契约 |
| 架构主文 | [ARCHITECTURE-SPINE.md](../../architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md) | 已全文读取；AD-1—AD-7及后续技术细化 |
| 技术契约 | [technical-contract.md](../../architecture/architecture-软件工程项目-2026-11-21/technical-contract.md) | 输入确认后已全文读取并提取 |
| 验证方案 | [verification-plan.md](../../architecture/architecture-软件工程项目-2026-11-21/verification-plan.md) | 输入确认后已全文读取并提取，未执行业务测试 |
| 运行约定 | [local-runbook.md](../../architecture/architecture-软件工程项目-2026-11-21/local-runbook.md) | 输入确认后已全文读取并提取；不是当前已可运行的应用说明 |
| 架构检查 | [validation-report.md](../../architecture/architecture-软件工程项目-2026-11-21/validation-report.md) | 已读取；文档定稿、无剩余核心路线选择；业务及环境验收待验证 |
| 人工决定 | [decision-log.md](../../../../decision-log.md) | 已读取既有D-001—D-086并接续核对至D-121；输入/需求/史诗及逐条故事确认按各自决定范围记录 |

## 支持材料的用途

- 已批准[简报](../../briefs/brief-软件工程项目-2026-11-20/brief.md)及其[补充](../../briefs/brief-软件工程项目-2026-11-20/addendum.md)：已读取，作为目标、课程背景和证据边界来源；不能覆盖后续批准需求。
- UX的[交付索引](../../ux-designs/ux-软件工程项目-2026-11-21/README.md)、[静态参考覆盖](../../ux-designs/ux-软件工程项目-2026-11-21/mock-coverage.md)、[检查报告](../../ux-designs/ux-软件工程项目-2026-11-21/validation-report.md)：均已读取，辅助完整性及证据边界核对。
- 已选静态参考为UX目录 `mockups/` 下的 `server-detail`、`dialog-states`、`management-home`、`membership` HTML/PNG；按需查看，仅为排版与状态参考，正式UX主文优先。不采用未选B参考，不把示意当业务实现。
- 已读取架构[交付索引](../../architecture/architecture-软件工程项目-2026-11-21/README.md)及[上游核对](../../architecture/architecture-软件工程项目-2026-11-21/reconcile-inputs.md)。相关 `input-audit.md`、各阶段 `.memlog.md` 及 `round-*.md` 在发现冲突或需追溯时读取，不把历史候选当已批准决定。

## 已识别的时间和版本接续

1. 上游明确记载15项FR、2项NFR、32条BR；UX为P01—P12、F1—F7、8个共用组件；架构有AD-1—AD-7。发现轮仅确认索引，输入获确认后已逐项提取到唯一主交付；这些数量仍不能推为故事数或课程达标。
2. PRD/UX部分早期责任表保留“两到三周”、技术“待细化”等历史措辞。最新批准架构及D-081—D-086已细化登录名、密码、六位码、北京时间、Edge/窗口基线和三周多浮动投入。后续提取明确引用接续来源，不自行倒改上游批准历史。
3. 旧服务器重新启用amendment末尾“确认形式尚未确认”是当时状态；架构上游核对已指出D-061及正式EXPERIENCE将其收口为统一小弹窗。正式提取仍须核对相关人工决定，不再把旧备注当当前未决选项。
4. 完整功能范围保留。沿用Flask分层单体、Vue独立前端/同源API、SQLite/sqlite3、编号SQL、当前权限核验、短写事务/唯一约束、独立唯一主管理员归属及QQ SMTP。若后续发现真实架构变更需要，应报告影响并由用户决定。

## 确认与下一步

用户原话：“确认输入清单”。未提出补充或排除文件，未另述理由。该确认仅针对输入，不等于批准后续需求提取、史诗、故事、规模或实验候选。

技能第1步§2要求："Before proceeding, Ask the user if there are any other documents to include for analysis, and if anything found should be excluded. Wait for user confirmation."

确认输入后，已按技能模板建立[唯一主交付epics.md](../../epics.md)，保留全部15FR及其验收、2NFR测量条件、32BR原文，整理32条AR和38条UX-DR，并建立FR到BR/AD/页面流程的来源入口。需求到正式故事的覆盖仍待故事设计，覆盖占位不提前填入虚构故事。

机械核对见[requirements-checks.json](requirements-checks.json)：编号连续且唯一、FR/BR原文与NFR通过标准一致、13项直接输入存在、主文12个来源链接有效、15个FR来源行覆盖全部32BR、状态仍待需求确认、无编号史诗故事。上述是文档核对，不是业务测试或正式就绪门禁。

用户选择C确认需求提取（D-088）后第1步完成，随后按顺序执行第2步并于D-089确认。requirements-checks.json保留为第1步等待确认时的检查快照，其中pending反映当时状态；当前状态以上方frontmatter、主交付及后续真实决定为准。本目录只保存过程/核对材料，不另建第二套epics或需求正文。

第2步三史诗结构及覆盖于D-089获批准，epicsConfirmation=confirmed。机械核对[epic-design-checks.json](epic-design-checks.json)保留为获批前快照，其中pending反映当时状态。第3步1.1—1.9及T-01/T-02分别于D-090—D-098确认，正式正文均在epics.md；原[1.1](story-1.1-proposal.md)、[1.2](story-1.2-proposal.md)、[1.3](story-1.3-proposal.md)、[1.4](story-1.4-proposal.md)、[1.5](story-1.5-proposal.md)、[1.6](story-1.6-proposal.md)、[1.7](story-1.7-proposal.md)、[1.8](story-1.8-proposal.md)、[1.9](story-1.9-proposal.md)提案仅作历史审阅稿。D-099确认史诗1汇总并进入史诗2，2.1—2.3于D-100—D-102、修订后2.4于D-105、2.5—2.8于D-106—D-109获确认；正文均转入主文，[原2.1稿](story-2.1-proposal.md)/[原2.2稿](story-2.2-proposal.md)/[原2.3稿](story-2.3-proposal.md)/[原2.4稿](story-2.4-proposal.md)/[原2.5稿](story-2.5-proposal.md)/[原2.6稿](story-2.6-proposal.md)/[原2.7稿](story-2.7-proposal.md)/[原2.8稿](story-2.8-proposal.md)仅留历史。3.1另于D-111获确认并转入主文、[原审阅稿](story-3.1-proposal.md)保留历史。3.2另于D-112转入主文、[原审阅稿](story-3.2-proposal.md)保留历史，并在3.1中补D-112批准后细化。3.3于D-113转入主文、[原审阅稿](story-3.3-proposal.md)保留历史。当前20条、技术准备不计数，全部未实施。主文新增2.8需求/AC覆盖和史诗2汇总，E1-R1/R2补真实启用后的旧终态/重申/资料保留，E1-R3补启用接口；2.7旧相反请求与2.6实际修正/启用链由2.8 AC-07/08接续，原R§5恢复验证由AC-15承接，全部实际验收未执行。史诗2为8条/112个AC，全项目20条/264个AC；其汇总/进入史诗3已获D-110确认。当前无待确认单条故事，3.1的15项原验收及D-112目标快照补充保持，3.2/3.3各17项验收已批准；主文已补史诗3和全套覆盖/依赖汇总，D-114另行确认该汇总；首轮规模口径及4条建议已获D-115确认，第二轮4条已获D-116确认，第三轮4条已获D-117确认，第四轮4条已获D-118确认，第五轮4条已获D-119确认，全部估点确认，实验1.7/2.1仅AI候选建议、待实验设计确认；仍须拆完整批准范围，不能宣称课程交付完成。

史诗1汇总时的核对见[epic-1-summary-checks.json](epic-1-summary-checks.json)：九故事转录一致、五主要FR和四条回归有落点、显式依赖无环、原12份非决策输入哈希不变；这是文档/规格核对，全部业务测试仍未执行，不能替代正式冲刺或就绪门禁。

进入史诗2首轮的历史核对见[story-2.1-checks.json](story-2.1-checks.json)：当时九条正式正文与历史审阅稿一致，2.1有12项Given/When/Then/And，本地链接/上游哈希及D-001—D-099核对通过；其中2.1待确认是D-100之前快照，不覆盖当前批准状态。首次转录核对误将实现状态元数据行计作正文差异，修正规则后通过，没有因此改动已批准正文。[story-2.2-checks.json](story-2.2-checks.json)/[story-2.3-checks.json](story-2.3-checks.json)/[story-2.4-checks.json](story-2.4-checks.json)均保留为各自获确认前快照，属于文档核对，不是业务测试或正式就绪门禁；最新轮记录见文末链接。

原发现轮未虚构取舍；输入D-087、需求D-088、史诗D-089、故事1.1—1.9对应D-090—D-098。D-097中的1.8邮箱唯一澄清为重复确认，不另编号；D-098为后来明确的1.9批准，D-099为史诗1汇总与进入史诗2的确认，D-100—D-102确认故事2.1—2.3。D-103明确实际收尾责任，原理由“不能一直占用着”；D-104明确关机对象为“自己账号下的实例／容器”、未另述理由；两者不是故事整体批准。修订后2.4另获D-105确认，2.5—2.8获D-106—D-109确认，各轮均未另述理由。D-110另行确认史诗2汇总并进入史诗3，未另述理由；D-111确认3.1任命故事，未另述理由；D-112确认3.2及3.1目标快照细化，未另述理由；D-113确认3.3唯一交接，未另述理由；D-114确认史诗3及全套汇总，未另述理由；D-115确认规模方法/参照及首轮四条点数，未另述理由；D-116确认第二轮四条点数及比较理由，未另述个人理由；D-117确认第三轮四条点数及比较理由，用户原话“确认第三轮估”、未另述个人理由；D-118确认第四轮四条点数及比较理由，未另述个人理由；D-119确认第五轮四条点数及比较理由，未另述个人理由；D-120选择第3步最终菜单C进入最终文档核对，未另述理由；D-121选择第4步最后C完成拆分工作流，未另述理由；下一真实选择从D-122接续，原检查报告保持其当时快照，不覆盖最新决定及主文状态。

AutoDL关机对象疑问已由D-104回答解决；这是对象范围用户事实，非平台接口/全部容器映射或实际隔离验证。2.4已获D-105批准，正常先关相关本人实例/容器、释放占用，再结束该服务器一条本人登记的提示保留；不改成逐容器登记、不加容器ID/检测/勾选证明。上游批准输入及既有正文保持。[对象澄清检查](story-2.4-scope-resolved-checks.json)、[首次澄清检查](story-2.4-clarification-checks.json)和原2.4检查均留历史快照，[2.5检查](story-2.5-checks.json)/[2.6检查](story-2.6-checks.json)/[2.7检查](story-2.7-checks.json)亦保留各自获确认前快照。[2.8提案检查](story-2.8-checks.json)保留为D-109前的快照，待确认反映当时状态。[史诗2汇总检查](epic-2-summary-checks.json)保持D-110之前的等待确认快照；[3.1提案检查](story-3.1-checks.json)保持D-111前的快照；[3.2提案检查](story-3.2-checks.json)保留D-112前的快照，待确认反映当时状态；[3.3提案检查](story-3.3-checks.json)保留D-113前的快照；[全套汇总检查](backlog-summary-checks.json)保持D-114前的pending快照；[估点第1轮检查](sizing-round-01-checks.json)保持D-115前快照；[估点第2轮检查](sizing-round-02-checks.json)保留D-116前快照；[估点第3轮检查](sizing-round-03-checks.json)保留D-117前快照；[估点第4轮检查](sizing-round-04-checks.json)保留D-118前快照；[估点第5轮检查](sizing-round-05-checks.json)保留D-119前快照；[规模汇总与候选检查](sizing-summary-and-candidates-checks.json)保留D-120前快照；最新见[最终文档核对](final-validation-report.md)与[核对数据](final-validation-checks.json)，非实际业务/实验或正式冲刺门禁。

## 规模确认与实验候选识别状态

D-114已确认全套故事/覆盖/依赖汇总，D-115确认估点方法/3点参照与首轮，D-116—D-118确认第二至四轮。本轮用户回复“确认第五轮估点”（D-119），确认2.8=8、3.1=8、3.2=13、3.3=13及相对比较理由，无修改、未另述个人理由。AI比较依据不写成用户个人理由，不重批原方法/数字；本确认不是步骤3最终菜单C或实验设计批准。

唯一正式点数/理由维护于epics.md，20条全部已确认，未估/待批数字均为零。当前四条仅移除实现元数据中的“未估点”并加D-119规模字段；原20条业务/264项AC、全部覆盖/依赖和建议顺序保持。第5轮提案归档，旧检查保持获批前pending历史。派生分布为3点1条、5点6条、8点8条、13点5条，T-01/T-02仍单列且未估点不代表零工作；未据此承诺工时、速度或三周工期。

新增[实验A候选比较](experiment-a-candidates.md)，AI建议X=1.7、Y=2.1，均未实现且原已确认各5点、AC分别10/12。两条是管理写入→成员读取，核心依赖相近且无直接业务前置，均有唯一/权限/独立连接竞争/回滚/未知先核对/Edge和持久化；同时明确X已有profile修正/版本/核对元数据与Y首次server/迁移/新页面、Y完整验收需1.9/1.8等差异。

候选为待实验设计确认，尚无用户候选/分组/基线冻结批准；D-119没有预批X/Y。D-114建议顺序不改，若未来为了同一代码基线延后1.7，其在1.8/1.9及更晚能力里的条件性回归须接续；2.1亦为最早服务器流程前置，实验安排或改选需在候选实现前确认，不将已实现故事事后叫对照。当前只记录比较和限制，不编实验口头输入/对照代码/目录或启动独立聊天。

用户在第3步最终菜单回复C（D-120），步骤3已完成并顺序读取step-04。六类最终文档核对及扩展需求/UX/链接/来源/估点检查均通过，未决文档检查0项；发现的旧确认/估点状态文字按既有D-114—D-120同步，264项AC原文保持。用户在step-04最后菜单另行回复C（D-121），主文置final、四步完成；不是正式冲刺/就绪门禁。全部故事/准备未实施，实验候选仍仅AI建议且待实验设计确认，无业务/测试/实验实现、依赖安装、真实邮件/AutoDL或Git暂存提交推送。下一真实决定D-122，AI候选及状态同步不另凑用户决定。


## 最终文档核对接续（D-120）

按技能顺序完成FR覆盖、架构实现约束、故事质量、史诗结构/共用文件变化、依赖及保存六类核对，详细证据见[最终报告](final-validation-report.md)。检查只认规格覆盖，不认实际运行/业务验收或正式冲刺就绪。

依据已批准架构，create-vue仅为创建工具，启动及安装/配置交付由T-01附着首批业务目标，T-02承接指定初始head；用户明确技术准备不计用户价值故事，所以不将1.1改为脚手架故事。各业务实体随首次需求引入。20条均可由一名开发执行者顺序推进，5条13点项沿已确认内部任务组织，不承诺单次会话/工时。共享身份、导航、P07及事务扩展有不同真实用户目标和分阶段回归依据，无需为减少共用文件修改而合并三史诗。

文档核对时发现主文历史进度/完成条件后缀仍含“第二轮待确认”“未估点”等旧状态，已依D-114—D-120作36项定点状态同步；未改任何AC、原目标/范围/依赖/数据规则或上游输入，历史提案/旧检查/旧决定保持原样。早期故事提及未来真实回归仍有必要，按全套接续表追踪，不解释为当前硬前置或已经执行。


## 最后确认与完成（D-121）

用户在step-04最后确认点回复C（D-121），无修改、未另述理由。唯一主文epics.md为final、步骤01—04全部完成，20条故事/264项AC、已确认点数、119条需求/153条追溯索引及原依赖保持。最终报告已接续本次完成决定；此前final-validation-checks.json仍保留等待确认的draft历史快照，当前状态见[完成核对](completion-checks.json)。

按技能要求调用bmad-help核对安装目录/配置/技能目录及产物状态，只给下一阶段建议，不自动启动正式冲刺/就绪门禁或业务实现。实验A候选1.7/2.1仍待实验设计确认，不视为冻结选题/分组/基线；全部业务及验收未实施、无业务依赖安装或Git暂存提交推送。
