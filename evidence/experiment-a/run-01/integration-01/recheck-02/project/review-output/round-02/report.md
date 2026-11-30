# INT-R1-F01 修后 round-02 技术复验

**结论：有保留。F01 对应技术检查通过，未观察到新的产品回退；本轮不作独立关闭。** 本聊天曾参与 F01 修复，依项目 DOD-02“同一助手的顺序自检不得冒称独立评审”，本轮重新取证不能消除这一独立性限制。finding-resolution.json明确记录 independently_passed=false、independently_closed=false；原首评“需修改”和F01 open原件保持。没有另建聊天，也没有重新要求G-A确认。

本轮从同一原评审聊天接续，工具首时刻为2026-11-30T12:52:30.9630145+08:00；所有工具命令显式cwd为 `D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project`。实际运行子进程由本轮runner明确指向其内的 `runtime/round-02-execution`。操作者已在本聊天核对6.1sol / High / Full access，未报告变化；模型名称只依据操作者陈述，不猜内部型号。精确聊天ID、个人投入、等待及人工结果缺测均为空，不从工具墙钟推算。

本聊天可见输入包括用户授权、贴入AGENTS/环境信息、接续摘要，以及工具显式读取的本副本规则、契约、代码、历史首评、修复交付和本轮新证据。未自动取得其他聊天全文或附件；没有向外部文件查证聊天输入，也未沿报告中的绝对历史路径补材料。旧规划reviews和开发自检只作追溯/待核验声明。AGENTS/规则旧冻结和进度按本副本REVIEW-STATUS接续，原202标准不变。

## 输入与差异

基线为7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5，integration，故事1.7+2.1。开始/结束均独立重算2147保护项的SHA-256和字节数、202标准、380提交、根134产品及修复product-snapshot的134项；全部相符。路径按Windows大小写归一检查唯一性，拒绝绝对/drive/父级跳转，解析后在本副本内，并检查链接边界。不是仅核对清单声明。REVIEW-INPUTS自身前后均为：

`4c2621e3ab5b7342bde51a1d6701aaf0bc567c5e40f00db8ceb1f7d534487159`

根是修后134项；history/round-01-inputs/project中的880项及原索引自身只用于历史比较，history/round-01-output/project中的140原输出只读；evidence/integration/fix-INT-R1-F01-01为242项完整交付。本轮没有覆盖或回写它们。原索引未拿来校验修后根。

独立机械比较确认仅3路径变化：frontend/src/member-profile.js、frontend/tests/member-profile.test.js、新frontend/tests/member-profile-preflight.test.js。其余131项产品、后端/迁移/锁均与原首评候选相同；按白名单复制到本轮新运行根的134项在运行结束也逐项匹配。累计baseline→当前39路径差异已重新生成、阅读，并与补充材料逐块比较。机械证据见mechanical-check.json、cumulative-check.json及cumulative-canonical.patch。

R1-M01补记核对符合：原132条merge-decisions里test_member_profile.py的524c6196…仍是本地X原摘要；历史整合和当前实际均315c15ef…。差异只是阶段前提改为servers存在且未变/为空，保留无registrations及其他表不变断言。此材料记录不是第二产品事件，原冻结清单不改。

补充累计patch有396处CRCRLF，新增测试块放在末尾；因此原始格式不是干净的通用补丁。只在本轮输出生成规范比较稿，归一重复CR并按文件块比较后39块内容完全一致，没有缺路径或内容遗漏。作为R2-M01材料装配观察记录，不计产品事件、不修改送审patch，也不应用任何patch。

## F01原反例与当前调用链

原报告/findings/Node反例、Edge脚本和result、原截图均已读取。原行为是先发目标资料GET，真实Mock重置后401等待期间仍保留5行旧列表；后端拒绝有效，原问题不夸大为服务端越权。

当前member-profile.js:72—84在select保存原owner/selected，先置busy并调用auth.check；共用auth清account/status时同步watch触发conceal，清members/target/draft/binding并推进请求序列。仅核实成功且原owner/目标仍一致时，才load已核对列表，再readTarget原accountId，并绑定实际profile版本。MemberProfilePanel.vue:11—14同款sync watcher在busy时不resume，防止自身context恢复引起重复资料读取。allowed仍核对active/当前权限/原owner；dispose及序列检查保留。共用auth/API代次、App生命周期/提醒路由、父管理视图watch与路由、P08和清单调用链也已核对。

原member-profile.test.js中两组晚响应用例只加入“目标GET确已在途”的reached同步，全部原assert行逐字保持；原不回填/终态断言没有降低。新8项包含在相关34项内，相关34项又包含在完整292项内，不能相加。

判断基准为PC-08、AC-1.7-09/10、technical-contract §3.2第75行、EXPERIENCE第139行D-056；未用开发JSON替代实际核验。

## 本轮实际运行

| 项目 | 实际结果与范围 |
| --- | --- |
| 全新环境 | 134产品白名单及已审阅工具装配到新runtime；uv --no-config sync --frozen新建19项Python依赖，npm ci新装37包；独立空npm配置、新缓存及临时目录，未复制旧依赖/库/配置/登录/收件箱 |
| 版本 | Python3.14.5、SQLite3.50.4、Node24.16.0、npm11.13.0、uv0.13.9、Flask3.1.3、Waitress3.0.2；锁未升级 |
| 相关前端 | 34 passed，0 failed/skip，含原26+新增8；profile-34.log |
| 完整前端 | 292 passed，0 failed/skip；frontend-full.log。34不另加到292 |
| 生产构建 | Vite8.3.8构建成功；3项dist产物独立列build-manifest.json |
| 原Node反例重跑 | 事件仅context；auth=error、旧列表0、target=null，contract_met=true；原反例由不符合变符合 |
| 两模式F01专项 | 实际Edg/158.0.4370.45、1280×720/100%；demo Waitress8041、development Waitress5041+Vite5141，各6步骤通过。正常context→列表→原目标GET，资料列表/目标各一次，无watch循环；网络故障只重试且不发资料GET；另一独立匿名上下文经真实Mock找回重置后，旧P10点击另一目标只先发context401，等待期间无旧列表/目标/草稿，释放后P01正确提醒，始终无资料GET |
| 新增交错探针 | 每模式6项：切换目标、合成pagehide/pageshow挂起重入、实际路由离页销毁，各测真实目标响应晚成功和受控晚失败。均未串目标/回填，当前目标及可编辑资料保持。生命周期合成明确记录，不冒充真实切屏人工操作 |
| 两模式正常回归 | 每模式12个资料/交叉步骤、24个清单检查、4个清单重启检查通过。保存/取消/离开、唯一/旧版冲突、未知响应仅GET核对且仅一次POST、P08新旧键、长文本/Tab/焦点/尺寸/隐私、真实撤销→原账号重申→重审、同一应用2.1清单交叉均有新执行证据 |
| 实际进程重启 | 两模式均实际停止并重启本组Waitress/Vite，保留浏览器Cookie，原ID/profile版本/资料和服务器状态/版本/三位Z时间及北京时间保持；不是仅新建应用对象 |
| 截图 | 助手直接读图核对context等待200/401、网络失败仅重试和P01重置提醒，并比较原截图；无旧管理敏感DOM。自动Edge与助手读图不是A人工接受 |
| 结束 | 所有记录的owned进程已停止；独立进程筛查无本轮执行根关联的python/node/Edge残留；8041/5041/5141/9241全部空闲，未结束未知进程 |

本轮prepare实际只成功执行一次，先前相对解释器路径导致的启动失败发生在应用执行前，空日志和失败记录保留。专项数据库从本轮新虚构基线另建，拒绝覆盖；不重跑已有prepare。所有新账号明确虚构、example.org、MockSMTP，真实SMTP未调用。实际脚本结果保留开发期固定的stage/independent_review:false等标签，没有篡改标签来制造独立性；本轮来源由commands时刻、cwd、新数据和artifact-origins证明。

## 限制、保护和接续

本轮未重跑完整后端541或v5/v6/空库升级/备份/幂等矩阵及后端竞争/回滚/锁测试：后端、迁移、锁摘要不变，新前端/HTTP/Edge未出现扩大验证的影响。原首评这些证据仍是历史，不能称本轮新执行。若后续需要执行，继续排除test_git_checkout.py和指定Git历史迁移用例，不称全量。自动测试conftest已读，其收集期隔离机制保留；本轮未收集pytest，不宣称新验证了完整后端隔离。guard-probe正文含project外路径，未调用。

Full access不是强隔离。本轮使用显式cwd、路径白名单与摘要审计、新运行根、空配置、MockSMTP和专用Edge限制操作；应用辅助器拒绝runtime外写库及真实SMTP/非本机网络。按锁安装涉及依赖下载，不属于外网检索。没有OS级全进程/浏览器绝对文件或网络隔离证明，不因工具允许本地HTTP就允许真实SMTP。没有读取个人配置/凭据/库，没有访问原错误目录或沿绝对历史路径补读；不能据开发声明认定原错误目录已清理或无误。

本轮只新增review-output/round-02、runtime及其依赖/构建产物。new-artifact-inventory.json单列正常新产物，不当输入污染。公开artifacts按白名单只封存新结果/日志/脱敏截图；新随机口令/验证码/密钥、数据库、浏览器配置、依赖和缓存不进入公共输出清单。开始/结束摘要证实全部2147保护输入及REVIEW-INPUTS自身保持。

无新产品发现；沿原F01+PC-08不重复计同根因事件，不改变X首评通过、Y首评需修改及各复验历史/原累计PC2。22项AC映射注明本轮新执行与历史后端边界；不能把本次技术符合写成全故事独立通过。未来登记/任免/完整NFR、现实跨组联系/核对、真实邮件及A本人验收继续原范围接续。

未修改产品或原发现，未Git暂存/提交/推送，未应用主项目，未接受故事/done/加点。当前仍58点，7天观察未开始。技术证据已准备供未参与修复者复核；不自行开启其他聊天或工作。由操作者转贴协调聊天机械封存。

交付入口：finding-resolution.json、新发现清单new-findings.json、ac/rule-evidence-map、session.json、commands.md/jsonl、failure-retest-unexecuted.json、inputs-start/end.json、execution-summary.json、artifacts及artifact-origins、output-manifest.json/sha256和seal-check.json。
