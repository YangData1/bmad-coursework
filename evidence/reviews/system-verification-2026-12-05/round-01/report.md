# 全系统验证材料独立复核报告

日期：2026-12-05，北京时间。对象：`evidence/system-verification/2026-12-05-02`及其引用的原始契约、历史执行、接受和独立评审证据。

**结论：送审材料复核通过，有既有保留项。未确认新增证据缺口或必须补跑的系统用例；最新head恢复和冷目录复现已覆盖原运行验证合同。O26-01继续open/root-cause-unknown，因此本报告不作全系统无保留接受，也不代替A决定是否接受该剩余风险。**

本聊天未参与送审材料生成或D22修复，按用户顺序独立复核，无子agent。开始时完整读取根AGENTS.md、规则主文，再依次读取指定README、系统矩阵、manual-confirmation报告。使用[bmad-review技能](D:/UserData/Documents/ChatGPT/软件工程项目/.agents/skills/bmad-review/SKILL.md)的质疑视角核对证据；用户指定报告形态及不改历史证据优先，不因技能最低问题数编造问题，不对历史原件做结构/文字改写。

## 已满足：版本、指纹及D22关闭依据

实际候选是 **main / bb6ef6a6c1e20128467847f933f063ac08599a96，加已独立评审的D22两文件补丁**，没有新的修复提交。不得改写成D22修复已进入原HEAD，也不得把重放后的候选叫作Git无差异提交。

- 补丁SHA-256：`6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6`。本次独立复算原交付补丁和D22独立报告的actual-source.patch，二者完全相同。
- 两文件为`backend/tests/test_git_checkout.py`和新增`backend/tests/test_git_checkout_isolation.py`；最终摘要分别为`af37238fb2bab9d20f95f3fae7d179b9f6f6d0429b6a4743f70a1fbd7c4282cb`、`f235ae7382e923b44543d87b78ced758515bed4ab607884a7465424aa7442ccf`。
- 本次逐文件重算：主项目、restore-source、delivery-checkout各322项（319源码/配置/测试，3构建），全部与候选清单匹配。
- 回到3.3原独立1099执行命令中的318项指纹，而非只相信新汇总：与3.3接受清单一致；到当前唯一变化是原Git测试，另新增隔离测试。业务、前端、迁移和锁没有变化，3份构建保持。
- 已完整读取D22独立关闭报告，并重新解析其ordinary-final.xml：23/23、失败/错误/跳过均0，其中Git原六项6、子进程隔离5、迁移9、公共隔离3。该报告明确保留修前5绿1红及污染负对照失败，也明确其helper当时只是真实SQL检出/bootstrap校验，不能冒充完整冷检出或正常两模式运行。本批另行补足后者，边界正确。
- D22-01的closed/verified有既有独立依据；本次只确认该依据成立，没有再次变更问题状态。O26与D22不混同。

机器final-manifest共170项，本次发现8份文档已在本人反馈后合法更新；8份旧字节全部可由manual-confirmation-01/before匹配。本人反馈manifest的26项全部匹配，原机器manifest摘要也匹配；其余机器证据无无法解释的变化。旧human_acceptance=null是原时点记录，不应倒填。详见[audit-results.json](audit-results.json)、[lineage-audit-02.json](lineage-audit-02.json)。

## 已满足：最新head完整备份、另路径恢复和本人确认

核对基准为原local-runbook§3/5/6、verification-plan§5/6和PC-07/15/16，并回查3.3全系统待验清单。原2.8恢复不能证明后引入角色周期的数据，本批补核确实针对最新版本重新形成了数据并恢复。

| 原合同义务 | 本批实际证据及复核判断 |
| --- | --- |
| 完整业务前置 | system_worker.py及restore-register/lifecycle的逐请求结果：6账号真实Mock注册/申请、CLI初始head、审批、self/停用管理关闭/未结束、三次交接、任免/撤销/重申拒绝补正重审、换邮箱和重置均走正式API/CLI。没有SQL造出正常角色周期。 |
| 最新归属及角色 | 归属slot1/account_id2/version4；原H ID1 active/member、auth_version1、revocation_seq1/demotion_seq1。8条登记为4未结束、2 self、2 server_disabled。 |
| 完整备份与另路径恢复 | restore-full.json保存10张表（含迁移、邮件挑战、flow及reset grant）的数量/内容摘要、完整sqlite_master结构摘要、外键/完整性和部分唯一索引。源→独立备份→另一恢复文件用SQLite Connection.backup；三个完整指纹相等，源库字节不变。不是直接覆盖源库或只拷部分业务表。 |
| 恢复后约束 | 恢复库直接降级当前head、非法slot、重复未结束登记3个探针均预期拒绝并回滚；指纹保持。正常启动另执行迁移/有效head门禁。 |
| 恢复后正常服务/重启 | Waitress、真实Edge读取及另一个PID重启，291288→286584，均使用同一另路径恢复库；B为head，H为member，目标服务器只列2条当前计划；前后完整指纹相等、上下文已停止。 |
| A本人操作 | M1—M3步骤、manual-results、反馈后只读记录及D-221相符。记录的A原话“都符合预期”限最新head/原H普通成员/同库重启停止；同端口62851、PID270864→290580及两个stop事件、当时0监听另有机器原件。本人页面观察与机器数据库/进程核对分开。 |

这些证据共同覆盖原恢复合同，无需重新要求A操作全部20故事或再次备份/恢复。准确点击时刻缺测如实留空；本报告确认已有本人记录的可追溯性，没有声称在本聊天重新见证A操作。M1—M3也没有被扩为O26风险接受或全系统接受。

本次复核只读取已有JSON/日志/源码及哈希，没有重新打开虚构库或个人库、启动服务、执行SQL探针或重新进行人工操作。上表中的运行和落库事实归属原执行轮次。

## 已满足：真实完整检出、锁定安装、空库引导和两模式

读取clean_delivery.py、batch.py、system_worker.py、runtime_checks.py、system_edge.mjs，并逐项核对39份命令元数据、安装/失败/启动日志、原Edge结果及前后指纹。

- 原命令确为本地仓库`clone --no-hardlinks --no-checkout`后完整检出指定HEAD，修正后status为空、依赖目录尚不存在；随后`git apply --check`及实际apply已评审补丁，候选状态仅预期的一个修改和一个未跟踪新增文件。冷构建后322项再次匹配。它是“完整干净基线＋补丁候选”，不是裸HEAD的修复认证。
- 实际新建.venv/node_modules，`uv --no-config sync --frozen --group dev --python ... --no-python-downloads`及`npm ci`均exit0；空用户/全局npm配置、独立缓存，未复制主项目依赖。19个Python包及37个Node包有安装原日志；npm升级notice未执行。环境原件记录Python3.14.5、SQLite3.50.4、Node24.16.0、npm11.13.0、uv0.13.9及框架版本。
- configure-local/init-db实际执行，初始accounts/head为0；无head正常demo启动exit1是预期门禁拒绝。之后Mock注册/本人申请、真实CLI引导和正式角色周期成功，不能用test模式工厂替代正常引导。
- 冷候选普通入口23/23有JUnit；不是1099业务集的新一轮运行。3份新构建与接受版同字节。
- demo构建同源运行和development真实Vite代理分别启动、停止、以新后端PID重启；demo为273016→292696，development为287984→282088。6份恢复/冷运行原始Edge结果与汇总相等，浏览器为Edg/158.0.4370.45；数据库完整指纹前后保持。development两个Vite进程也有停止记录。
- 39份命令中3个非零退出分别是长路径失败128、无head启动预期拒绝1、已有head再次bootstrap预期拒绝1；没有把后两项负对照当产品失败，也没有把长路径首轮计通过。

**长路径与运行边界披露准确。** 首轮checkout-head-01-command未设置core.longpaths，原日志为历史实验嵌套目录Filename too long/exit128；当时尚未叠补丁/安装。第二轮在同一无业务数据的可丢弃副本用单次core.longpaths=true完成相同HEAD检出，干净基线成立后才继续。现存clean_delivery.py已包含修正，首轮事实应以分轮command/log判断；材料保留了它们，无证据表明修改主项目或全局Git配置。

这里证明的是本机Windows上新目录、新项目依赖的复现。Python/Node/uv/Git/Edge仍是本机已有工具，不等于全新操作系统、离线安装、公网部署或任意平台认证。原合同要求干净目录，未要求重装操作系统；不为扩大证明范围另设补验。后续交付需保留长路径参数和完整补丁，不能只给裸提交号。

## 已满足：FR/NFR、264项AC和跨故事接续

**未发现索引漏项、明确错误复用或将未来功能提前计通过。** 本结论依据索引机械完整性、原始执行及关键跨故事路径核对；不把“有264行”单独当作264项行为重新执行的证明，也不声称进行了另一轮全代码逐行评审。

| 核对范围 | 独立复核结果 |
| --- | --- |
| 全部正式AC | 从正式epics重新解析264个唯一编号：史诗1为103、史诗2为112、史诗3为49。与ac-index逐行比较编号、标题、原汇总行号及整行字节，20份汇总摘要全部匹配，缺失/重复/错行均0。20份原接受决定确有本人接受记录，20故事162点保持。 |
| 旧汇总的未来义务 | 另提取37条带未来/待验等关键词的历史行；其中包括非义务用语，不等于37个未关闭项。针对真实撤销重申、reset grant、三类登记、停用/启用、真实角色周期回查后续测试及1099用例，不将早期fixture本身升格为真实联动。 |
| FR-1/2/3/8/13 | 旧grant在真实换邮箱后失效见test_password_reset.py的flow/grant两分支；撤销/重申/补正/重审及当前联系分别由membership、shared_server_plans_continuity、server_enabling_continuity和head_transfer_continuity接续。注册、换邮箱、找回的历史真实QQ本人收信/用码分别有1.1/1.8/1.9原记录，本批未重发。 |
| FR-4—7/9—12 | 创建唯一/多人同台、更新/结束两序、旧ID隔离、停用共同关闭、启用不复活及身份维护后原归属/三终态，均在原业务测试及后续continuity中有执行。最新完整恢复补充运行数据保持，不替代精确并发/时间测试。2.4原本人闭环继续复用，不要求再操作AutoDL。 |
| FR-14/15、E1-R4、F7 | head_transfer_continuity中three_states经真实创建/结束/停用启用形成；完整交接→降级→撤销→重申拒绝/补正重审含先收尾/未收尾两个分支；目标资料/邮箱/密码维护三分支、角色/归属周期和旧ack有对应测试。不是用角色fixture替代尚未实现的业务。 |
| NFR-1 | 从3.3原独立日志重新提取8身份×12检查=96项及12类角色，逐对象与nfr-evidence完全相同；有真实共享数据和有效读取对照。共享基本矩阵与管理增量分别列证，合法member/admin/原head读取不算泄露。history/晚响应/no-store/持久存储沿3.3原浏览器证据复用，不能只靠API或按钮隐藏。 |
| NFR-2 | 原日志30轮与verification/nfr-evidence摘要按字段投影一致；A/B/C各10。逐轮真实请求重叠、两个独立连接及第三连接均可复核；源码断言检查反馈、归属和全内容。没有把30轮当成30个额外pytest用例。 |
| 套件数字 | 原3.3独立JUnit实际1099通过、无失败/错误/跳过；前端原日志619通过。D22独立23与冷候选23各有自己的JUnit，均6+5+9+3，含重复的迁移和公共隔离12项。**不跨轮相加，不将390开发子集/1099仅收集倒写成开发当时全量通过，也不把1099+23或两轮23相加成总通过数。** |

当前业务/相关测试指纹支持影响范围内复用原独立执行；本批新增D22测试设施由专门独立评审和冷候选23覆盖。没有发现因此必须机械重跑1099/619/30轮、再次真实发信或重做全部本人验收的理由。

## 保留风险：O26原失败、未复现和受控恢复

O26是既有未决观察，不是本复核新增缺陷。状态继续 **open/root-cause-unknown，risk_acceptance=null**。

1. **原失败确实存在。** 独立读取2.6/runtime-04/development的edge.log、failure.json、normal.log、vite.log，查看原failure.png，画面明确“未能核实当前身份，请重试”。5份原件均重新对照2.6首交付evidence-manifest摘要相同。它是等待草稿保留时超时的真实历史异常，不得因后来成功改判为首次通过。原记录缺少该次context请求状态、解析、request_id及完整生命周期，无法事后补造根因。
2. **有限观察未复现。** 原03轮每模式实际12项=1原生Target切回＋10脚本focus＋1真实PATCH回包人为挂起；后两类不能叫自然用户切窗。01轮导入失败、02轮null.focus是已披露采集工具问题，不能当原故障复现。
3. **受控恢复有证据，但只证明恢复边界。** 独立重算demo/development trace为153/154事件；各42个context-response，其中40个非注入200且有request_id/no-store，另2个是明确injected的合成HTTP503和解析用200，request_id分别fictional-o26-http/parse。network注入没有HTTP响应；每模式仅1次PATCH。恢复为关闭敏感内容、明确重试、手动选原ID，无自动重放，未发现错目标或重复写入。

剩余风险是未量化的间歇身份核实失败、管理内容清理和未保存草稿丢失，会影响操作连续性；现有材料没有证明其频率为零或根因已消除，也没有据此证明越权泄露。采集器包装fetch/json及有限观察窗口限制仍成立。

建议保留原件和脱敏采集能力；若自然再现，关联同一会话的可见性/focus/pageshow、context网络/HTTP/解析、request_id、当前目标及写请求时序，先核对保存结果，再定位最小修复、保留修前失败并独立复验。不要自动重放、绕过身份核实，或仅扩大重复点击次数作为销项依据。若负责人希望先作带保留的技术接受，应另行明确处置该风险及接受范围；本报告不选择或代填这一决定。

## 必须补验、接受前事项与建议下一步

| 类别 | 本次判断 |
| --- | --- |
| 当前候选新增必须补验 | **未发现。** 指定的恢复、从零复现、矩阵及D22门禁均有充分证据，无需重做整套测试或本人操作。 |
| 无保留技术接受前 | O26未被解决或销项，不能宣称全部技术风险已消除。需继续取证/修复验证，或由负责人明确选择带保留接受及边界；风险接受不是测试通过，也不自动关闭O26。本次没有代作接受决定。 |
| 后续真实部署/课程/价值义务 | 现实初始head人选与平台核对、外部使用者反馈SM-2、课程教师/演示要求仍待对应真实证据；个人库升级/真实SMTP须按既有授权边界另做。它们不由虚构技术验证或本人M1—M3推定完成，也不在本次自行操作。 |
| 交付版本管理 | 后续原聊天继续引用“bb6ef6a＋指定补丁”，交付时携带补丁及长路径说明。以后若形成新提交/包或改变业务字节，再核对提交/包与候选对应关系并按影响复验；当前不要求为了版本表述而先提交。 |
| 收尾边界 | 保持20条done/162点，不自动关闭史诗/冲刺/项目。R1—R3效果留第二轮回顾；实验A仍至2026-12-07 19:56:03北京时间，不提前结算。 |

建议先把本报告及[交回摘要](handoff.md)带回原处理聊天，接续当前证据台账和O26处置；本复核目录作为新增独立意见保存，不覆盖原报告或回写旧结论。没有需要A立即重做的操作，也没有本次所需的新增发信/Git/个人数据库权限请求。

## 本次实际执行及保护

本次新增内容仅在`evidence/reviews/system-verification-2026-12-05/round-01`。执行是只读指纹/索引/JUnit/日志/trace解析及原截图查看，没有重跑应用套件、安装依赖、建立临时Git仓库或操作数据库；没有读取个人配置、凭据、真实邮件或AutoDL，没有暂存、提交、推送或改Git配置。

主要可复算输出：[audit-results.json](audit-results.json)、[commands-audit.json](commands-audit.json)、[lineage-audit-02.json](lineage-audit-02.json)、[supplement-results-02.json](supplement-results-02.json)、[o26-original-hashes.json](o26-original-hashes.json)。本复核解析工具的格式/编码错误及修正另见[tool-notes.md](tool-notes.md)，首轮工具输出保留，不冒称产品失败。

执行前/后输入保护分别记录于protection-before.json、protection-after.json；送审输入及源码保持，HEAD及Git索引不变，暂存为空。最终报告清单由本目录manifest.json记录，不修改原机器或本人封存清单。新增待修发现见findings.json（空数组）；既有O26风险按上文保留。
