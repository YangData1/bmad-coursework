# D22-01及2026-12-05系统验证材料独立评审

2026-12-05，北京时间。本聊天未参与送审修复或开发自检。**评审通过，未确认新增待修问题；D22-01具备关闭条件，本报告独立确认为closed/verified。O26-01继续open/root-cause-unknown。**结论仅覆盖本次测试设施修复及材料证据边界，不构成全系统验收。

使用已安装的[bmad-code-review](../../../../.agents/skills/bmad-code-review/SKILL.md)，完整读取根AGENTS.md、项目规则主文，完成定制/配置解析、规格及上下文收集、完整差异、边界路径、验证缺口、规格符合性核对与分流。依A明确要求，同一评审聊天顺序执行，无子agent；没有声称完成默认的多个上下文隔离评审者。用户授权连续评审与记录，覆盖默认再次确认、凑最低问题数、修代码、回写规格、done/冲刺同步等步骤。没有修改送审文件或原问题记录。

## 真实基线、差异与保护

- 基线和评审前后HEAD均为`bb6ef6a6c1e20128467847f933f063ac08599a96`，main。主项目暂存差异为空，索引SHA-256保持`33a288710c994a8db7fccf4e1d0f48d06684a9e744ce2e924232231c521ff0fe`。
- 从HEAD原文与当前文件独立重建完整两文件源码补丁，包含未跟踪新增测试的全部95行；总计166行增加、17行删除。与送审补丁逐字节一致，SHA-256为`6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6`。见[实际完整补丁](actual-source.patch)、[真实Git跟踪差异](tracked-git-diff.patch)。未把仅有一份已跟踪差异当成全部送审内容。
- 两份最终测试SHA-256分别为`af37238fb2bab9d20f95f3fae7d179b9f6f6d0429b6a4743f70a1fbd7c4282cb`、`f235ae7382e923b44543d87b78ced758515bed4ab607884a7465424aa7442ccf`，与d22-delivery及最终普通入口命令记录相符。修前测试和conftest快照均与真实HEAD原始字节相同。
- 完整解析baseline.json的433项并逐文件复算，变化仅`backend/tests/test_git_checkout.py`。final-manifest的86项大小和摘要全部一致。另核对3.3接受指纹：318源码中仅该测试变化；3构建和12接受文档全部保持。0001—0008 SQL、迁移器、配置加载器、应用工厂、.gitattributes、锁、批准规则、规划及状态均未改变。
- 仅新增本评审目录及全新隔离根：`D:\UserData\Documents\ChatGPT\_codex-isolated-validation\d22-review-20261205-75d46e681f72`。在任何临时Git操作前验证了绝对路径、目录不存在、位于主项目外且不覆盖开发临时根；最终helper也在每次git init前输出并核对仓库绝对路径。修前副本由评审记录器先核对所在临时根。没有主项目add/commit/push、Git配置或历史修改。

前后保护证据：[初始核对](initial-audit.json)、[最终核对](final-audit.json)。原送审目录全部文件另纳入评审开始/结束指纹，不覆盖或重写历史。

## D22-01独立执行与判断

实际使用项目现有Python3.14.5、pytest9.2.0及SQLite3.50.4；未安装或升级依赖。最终入口是普通`python -B -m pytest -p no:cacheprovider -vv -s`，指定原六项、子进程隔离、迁移及公共隔离四个模块。记录器仅在外部清理继承环境、指定临时路径并收集结果，**没有安装父审计钩子、pytest_guard或额外测试保护插件**；公共conftest及测试自身护栏按普通入口执行。禁用pytest缓存仅避免写入评审目录外缓存。

| 实际独立执行 | 退出/结果 | 证据 |
| --- | --- | --- |
| 当前最终源码普通入口 | exit0，23/23，22.05秒；其中原六项6、子进程5、迁移9、公共隔离3 | [命令/源码指纹/逐项结果](ordinary-final-command.json)、[完整日志](ordinary-final.log)、[JUnit](ordinary-final.xml) |
| HEAD修前测试，新隔离源码副本 | pytest exit1，5通过1失败；0006_probe与0006_servers重号，迁移器连续编号拒绝 | [命令](before-six-command.json)、[日志](before-six.log)、[JUnit](before-six.xml) |
| 修前helper＋最终虚构污染回归，新隔离副本 | pytest exit1；观察到仅虚构config.toml被读取，DB_BUSY_TIMEOUT_MS=-1导致ConfigurationError；无数据库连接/网络尝试，哨兵保持 | [命令](before-pollution-command.json)、[日志](before-pollution.log)、[JUnit](before-pollution.xml) |
| 原开发JUnit/命令/日志、独立运行留下的真实索引/检出SQL及v8/v9文件复核 | exit0；六个真实索引及checkout目录存在，v8备份与v9全部旧记录一致 | [核对脚本](evidence_audit.py)、[结构化结果](evidence-audit.json) |

记录器自身exit0表示成功记录结果，表中修前exit1均为实际pytest退出码，保留为预期检出的缺陷，绝非产品通过。

| 原六项 | 本次修前副本 | 本次最终源码 |
| --- | --- | --- |
| autocrlf=true原库检出、校验、不升级、启动、原库字节保持 | 通过 | 通过 |
| autocrlf=input同上 | 通过 | 通过 |
| autocrlf=false同上 | 通过 | 通过 |
| 无属性保护负对照：真实检出CRLF及校验拒绝 | 通过 | 通过 |
| 输入CRLF归一化；真实内容变化后validate/upgrade/启动拒绝，原库不改 | 通过 | 通过 |
| 未来CRLF迁移、原库升级及备份 | 编号冲突失败 | 通过，v8→v9 |

核对依据与限制：

1. `next_probe_path()`调用实际迁移器`scripts()`；该函数先验证从0001连续编号再返回链，当前8条，故下一条0009。不是仅数未校验目录文件。现有SQL及摘要计算没有修改，也没有增加忽略摘要错误或降级启动分支。未来测试增加对全部旧迁移记录、备份无probe表、升级后probe表及新版本启动的实际断言；独立读取本次临时v8备份/v9库确认一致。
2. 原六项helper确实依次执行临时仓库`git init`、`git add`、`git checkout-index`；当前普通入口日志留有六个预检绝对路径，并留存六份真实索引及检出SQL。hash/blob值只是附加比对，没有替代实际检出或应用启动。既有库为按当前链创建的虚构v8，不是覆盖所有历史业务版本的升级矩阵；app源码为复制，SQL为真实检出，**不是完整HEAD干净检出**。
3. 子进程独立清理APP/SMTP/Git/Python继承环境，在导入app前安装自己的文件/SQLite/网络审计及SMTP构造器拒绝，配置根改为临时空根。虚构污染的sitecustomize观察器仅记录，网络拒绝为另一个名称的兜底；最终观察为配置读取0、仅一次指定临时库连接、网络尝试0，库和哨兵字节不变。file、SQLite URI、SMTP、SMTP_SSL四个负对照均要求`CHECKOUT_CHILD_ISOLATION`，且不允许`WITNESS_NETWORK_FALLBACK`冒充提交护栏。这些行为与本次修前污染失败一起支持新子进程范围修复有效，未重新打开S18公共隔离问题。
4. 启动helper使用非test的**bootstrap**工厂及真实迁移校验，并非已建立有效head的demo/development或Waitress服务；它足以验证迁移摘要启动门禁。正常模式head检查仍保留在未改的应用工厂中，本次不据bootstrap成功扩大正常运行结论。

复用开发历史的独立解析结果为：git-before-01为5绿1红；isolation-before-01为1红；git-after-01为原六项绿、新URI断言红；git-after-02及ordinary-after-01/02分别23绿。原开发最后一轮命令确为`-m pytest`、outer_guard=false，最终测试指纹一致。没有跨轮相加。URI失败原日志保留，本次核对支持其为URI表示比较错误，最终解析规范化没有放宽“只能连指定库”条件。

## O26-01材料核对及保留处置

本次读取采集器全文、原失败日志/截图、03轮两模式原始trace/results/command，并复算计数；**没有重跑Edge、启动采集服务或读取开发副本库/内部口令**。O26的第三连接结果是开发执行证据，已核对对应源码和记录，未冒称本评审重新执行。

- 每模式12项观察实际分为：1次原生Target切回（trusted blur/visibilitychange/focus）、10次脚本focus、1次真实PATCH回包人为挂起。只有第一类包含原生切回；后两类不能称为自然用户操作，回包挂起含时序控制。
- 另列network/http/parse三种注入；HTTP为合成503，解析为合成200无效JSON，两个fake request_id在轨迹明确标识。与报告相符，不能据此确定历史故障来源。
- demo/development原始轨迹分别153/154条，每模式42次context-response，其中40次非注入200带真实request_id/no-store，另2次合成响应。网络注入没有HTTP响应。每模式只有一次PATCH，含挂起/释放/解析；观察计数、恢复标志及源码摘要与材料相符。
- 原runtime-04/development的edge.log、failure.json、failure.png、normal.log、vite.log五份附件仍与2.6首交付evidence-manifest摘要一致。原截图为“未能核实当前身份，请重试”，历史失败缺少对应context请求状态/解析/request_id及完整生命周期，仍不能定位原因。
- 01轮工具导入失败及02轮null.focus失败继续保留，不能升格为历史根因复现。03轮成功和受控恢复均不能关闭O26-01。采集序号不等于应用内部身份代次；包装fetch/json及有限观察窗口也不支持“异常概率为零”。

因此**O26-01继续open/root-cause-unknown**，保留间歇身份核实失败及草稿丢失的未量化可用性风险，不代填A风险接受；原已关闭R26-01焦点问题不受本结论改变。

## 分流、未执行范围与交接

没有确认新增decision-needed/patch/defer问题，不为数量制造问题。D22-01由本次独立证据支持closed/verified；O26-01是既有未决观察，继续保留。已排除“固定编号仍冲突”“父pytest替子进程隔离”“hash/blob替代实际检出”“后续成功证明原异常解决”四个疑虑，依据分别见上述动态链/独立反例/实际索引与运行/历史及注入分离核对；它们不是四个新增缺陷。

仅在本新目录记录独立决定，供带回原处理聊天同步。没有改写原首评、原开发待审结论、规格in-review、故事/冲刺状态、规则或deferred-work。修前失败、开发URI失败、O26原异常及工具失败全部保留。本评审辅助审计首次因早期command缺少outer_guard字段出现KeyError，记录见[evidence-audit-attempt-01.log](evidence-audit-attempt-01.log)；仅修正评审工具对历史格式的读取后成功，不是测试/产品失败。

未执行：1099后端业务/619前端完整回归、构建、NFR并发重跑、人工操作及接受、真实收信、AutoDL、个人配置/凭据/数据库操作、最新head完整库另路径恢复、当前HEAD完整干净检出/锁安装/从零引导/两模式/重启、全FR/NFR证据矩阵合并及课程门禁。接受源码/构建同指纹支持按影响复用既有证据，不把本次23项计作全系统通过。

不关闭史诗、冲刺或项目；R1—R3效果留第二轮回顾。实验A仍观察至**2026-12-07 19:56:03北京时间**，本次不结算。
