# integration / round-03 未参与修复者独立复核

**结论：本轮独立复核通过；沿原 INT-R1-F01 独立通过并关闭。未发现新的产品问题。** 本结论针对原问题及受影响回归，不等于A本人接受、故事done、全系统NFR完成或主项目应用。原round-01“需修改”和round-02“技术通过但独立性有保留／未关闭”均保留原字节。

## 角色、授权与输入边界

工具开评时刻：2026-11-30T13:36:38.3010249+08:00；实际顶层cwd为 `D:\CourseLabs\ExperimentA\run-01\integration-independent-review\project`，全部顶层命令显式指定该workdir。运行子进程明确使用其内全新 `runtime/round03/project`，不是历史报告中的运行根。

本轮操作者明确确认：界面为6.1sol / High / Full access；本聊天新建为空白、未分叉、未贴附旧修复会话全文。本聊天可见记录未实际执行INT-R1-F01产品修复，未见继承修复会话的明确证据。项目参与关系据操作者确认＋本聊天可见记录核对，满足本轮开评前提；不猜内部型号，不将材料准备时的false改成true。旧G-A和整合授权直接接续，没有重问。

当前可见输入为本聊天用户指令/环境/操作者确认，本project规则、状态、正式原契约、产品和净基线，明确提供的历史首评/修复及技术复验材料，以及本轮新生成证据。未见修复聊天全文、分叉上下文或旧聊天附件。历史报告“本聊天／我”归属历史作者，不归属当前阅读者；阅读修复代码/报告是评审输入，不能据此推定参与实施。本轮只写评审工具和新证据，未修改送审产品源码或测试作为修复交付。

平台底层会话谱系和完整上下文隔离未核实，不把该限制当作否定操作者项目参与关系确认的单独理由。精确聊天ID、消息数、个人有效分钟、等待分钟均为空，未从时间差推算。详见session.json。

## 输入与差异核验

基线 `7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`；integration，故事1.7＋2.1。开始和结束均实际读取字节并独立重算SHA-256：2289保护输入、202标准、383提交、根134产品及修复134快照、111净基线、242修复交付全部匹配；另核验修复封存内239项清单，余3项自引用排除文件由保护索引覆盖。路径按大小写归一检查唯一性，解析限制在本project且无reparse越界。结束还独立核对本轮运行副本134产品，全部原字节保持。

REVIEW-INPUTS.json自身开始/结束均为 `bb113c0c4b98a370eb477fc383fccf7a28885430aa0383eaac45155882543574`，结束实际512532字节。证据见input-start.json、input-end.json；不是只核对声明。规则主文旧冻结/进度按本轮授权和REVIEW-STATUS接续，原202标准未修改或降低。

独立比较原133项候选和当前134项产品，仅以下3路径变化：

- frontend/src/member-profile.js：选择前核实身份。
- frontend/tests/member-profile.test.js：目标GET已在途的同步点。
- frontend/tests/member-profile-preflight.test.js：新增8项F01专项。

其余131项既有产品及后端、迁移、锁与原首评候选相同。原资料测试所有assert行逐字相同，未降低终态或不回填断言。独立差异见independent-f01.diff及mechanical-check.json。

baseline至当前共39变化路径；本轮重新生成LF稿，与送审稿逐文件块比较，39块完全一致。整文件顺序不同：送审稿将新增测试块放末尾，本轮按路径排序。送审LF稿CR为0，旧累计patch的396处CRCRLF原件保留。R1-M01清单滞后及R2-M01材料补记均只作已有材料观察，不凑成新产品问题；没有应用或重放任何patch，不声称LF稿可字节保真应用。

## 原反例、实际调用链与关闭依据

已读取原report/findings、Node反例源码及JSON、真实Edge反例源码及JSON并查看原截图。原Node事件只有目标资料GET，核实故障后仍authenticated且旧列表2行；原Edge真实Mock重置后先发目标GET401，等待时旧资料列表5行仍可见。后端拒绝有效，原问题没有被夸大为服务端新数据越权。

当前member-profile.js:72—84先保存原owner/目标，置busy后auth.check；auth清account/status时，资料模型同步watch触发conceal，清members/target/draft/binding并推进列表/目标代次。核实成功且原owner、当前管理权、所选目标均保持才重读列表和该原目标，采用实际profile版本。组件MemberProfilePanel.vue:11—13的同步监听在busy期间不resume，避免该次核实导致重复资料加载。allowed、active、owner、selected与请求序列检查、dispose保持；auth/API身份代次、App生命周期/身份提醒、父管理视图watch、路由、P08及2.1清单调用链均已追踪。

判断依据是PC-08、正式AC-1.7-09/10、technical-contract §3.2及EXPERIENCE身份变化/D-056；不是开发报告或round-02结论本身。本轮新增证据支持：

1. 原Node反例脚本原字节复制到新运行根后重跑：只有context，auth=error、旧列表0、target=null，contract_met=true。
2. 两模式实际Edge：延迟context200期间敏感DOM已隐藏；成功后资料列表和所选原目标GET各一次，焦点回正确目标，无重复加载循环。
3. 核实网络失败只提示核对重试，无资料GET、无撤销误报；恢复后能重试并选择。
4. 另一独立匿名上下文经真实Mock找回/验证/完成重置，旧P10选择另一成员：先context401，等待期间无旧列表/目标/草稿表单，不发资料GET；释放后正确回P01重置提醒。回登录路由会再做一次context，这是路由核实，两次均无资料请求，不冒称总流程仅一个context。
5. 两模式实际目标切换、合成pagehide/pageshow、实际路由离页销毁，各测目标响应晚成功与受控晚失败，均不串目标或回填。
6. 本轮独立只读模型探针36场景：context/列表/目标各在途时，交叉挂起、退出、换账号、降级、撤销、销毁及晚成功/失败；无晚回填、绑定串对象或额外业务请求。身份变更由模型注入，不冒充尚未交付的真实任免业务。

本轮与原作者实施无参与关系的开评依据成立，且以上独立运行证据支持修复有效，因此finding-resolution.json记 independently_passed=true、independently_closed=true，沿原F01＋PC-08处理，不重复计同根因事件，不回填X/Y原首评或原PC历史。

## 本轮实际运行与历史边界

| 项目 | 结果及范围 |
|---|---|
| 新环境 | 按134产品白名单装配，uv --no-config sync --frozen新建19项依赖；npm ci --ignore-scripts新装37包；原锁不升级，空npm配置、新缓存/temp/随机秘密、example.org及MockSMTP；未复用旧库/配置/登录收件箱/浏览器资料/依赖 |
| 实际版本 | Python3.14.5、SQLite3.50.4、Flask3.1.3、Waitress3.0.2、Node24.16.0、npm11.13.0、uv0.13.9；实际Edge Edg/158.0.4370.45 |
| 前端 | 专项34 passed，完整292 passed，均0失败/跳过；34含新增8且包含在292内，不相加 |
| 构建 | Vite8.3.8生产构建成功，3项dist摘要见build-manifest.json |
| 两模式F01 | demo Waitress8041；development Waitress5041＋Vite5141；每模式6步通过，详见artifacts/f01-edge-*/result.json |
| 晚响应 | 每模式6步Edge探针通过；另36模型场景单列，不加到产品292计数 |
| P10/P08及交叉 | 每模式12步：未保存/取消/离开、空白及唯一、旧版、丢响应仅GET核对且一次POST、P08新旧键、长特殊文本/Tab/焦点/窗口/隐私、真实撤销→原账号重申重审、同应用2.1清单 |
| 清单 | 每模式24检查＋4重启检查；请求顺序、核实等待/失败、未知不重放、原ID/初始状态版本、UTC三位Z与北京时间保持 |
| 实际进程重启 | 两模式实际停止并重启Waitress/Vite，保留浏览器Cookie，第三连接核对profile、原ID/版本/资料以及清单字段；不是仅重新create_app |
| 读图 | 查看原反例、新200/401等待、网络故障和P01提醒、1280列表及900表单截图；无旧敏感DOM，长文本和主要操作可定位。自动Edge/读图不等于A本人检查或完整无障碍认证 |
| 后端/迁移 | 本轮未收集或重跑541及完整迁移/竞争/回滚/锁矩阵。原首评JUnit实际541、0失败/错误及迁移结果已只读核对；仅作为同字节代码的历史执行证据，见historical-backend-evidence.json |

22项AC的新运行与历史边界逐项列于ac-evidence-map.md/json。本轮没有因数量扩大测试，也未声称全后端或全NFR新通过。若将来确需补后端，仍保留指定Git模块ignore和迁移deselect，不能称全量。

## 过程、保护与交接

工具先审阅再复制到新运行根，所有适配及SHA见tool-adaptations.json。含外部路径的guard-probe未调用，且已从本轮适配副本移除。部分复用整合工具结果保留independent_review:false等原固定标签；本轮独立证据身份由操作者确认、当前记录、新时刻/cwd/数据及artifact-origins决定，不拿旧开发JSON改名当新执行。

首次装配脚本父目录缺失、初始中文管道编码、部分回传截断及包装器打印Unicode失败均在failure-retest-unexecuted.json披露。前端34/292及构建子命令实际退出0、完整日志已存，仅包装器打印失败；读取原UTF-8日志核验后未重复跑测试凑数。无产品运行失败；过程问题未隐藏或混算产品缺陷。

仅新增runtime及review-output/round-03。公开artifacts只按白名单复制本轮结果/日志/脱敏PNG，不纳入新虚构口令/验证码/密钥、数据库、浏览器配置或依赖缓存。input-end证实全部保护输入及索引自身保持，运行副本134产品也保持。原round-01/02及修复交付原件未改。

所有自有服务和专用Edge已停止；process-end.json筛查本轮运行根关联python/node/msedge残留为空，8041/5041/5141/9241无监听且连接检查空闲。未结束未知进程。Full access不是OS强隔离；采用明确读取范围、白名单、新运行根、应用内限制与摘要/进程审计，仍不能证明所有系统/浏览器进程绝对文件或网络隔离。按原锁下载依赖不属于外网检索。未沿历史绝对路径补读外部项目，未访问其他聊天、个人配置/凭据/库、真实SMTP或AutoDL；不使用外部探针证明身份或隔离。

A本人接受、现实跨组联系/核对、真实邮件、未来登记/任免及完整NFR仍按原范围接续。两故事继续review/未人工接受，仍58点，7天观察未开始；未done、加点、应用主项目或Git暂存提交推送。新报告和关闭依据封存后停止，供操作者带回协调聊天机械封存，不自行访问或开启其他聊天。

交付入口：finding-resolution.json、new-findings.json、session.json、commands.md/jsonl、failure-retest-unexecuted.json、execution-summary.json、input-start/end.json、process-end.json、mechanical-check.json、ac-evidence-map、visual-check.json、artifacts及来源、output-manifest.json和侧摘要/回执。
