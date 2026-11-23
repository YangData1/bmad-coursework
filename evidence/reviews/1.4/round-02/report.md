# 故事1.4第二轮独立复验

**结论：需修改。原3项已逐项复验关闭；相关状态检查新增1项P2（S14-REVIEW-004），open，未修复。** 首轮始终“需修改”，其报告、问题表、反例及全部文件保持原字节。规格in-review、原生1.4 review，A人工检查及接受留空，累计已验收业务23点，不计本故事8点。

复验由原评审聊天`01a20805-5805-7dd1-887d-633c743a0bb4`顺序执行，无子agent。实际基线/HEAD为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，main；故事1.4及修复仍为完整未提交工作区。首次可靠落盘观测为2026-11-23T23:33:15.430259+08:00，本轮记录观测为2026-11-23T23:42:58.775964+08:00，均为Asia/Shanghai，不据此推算个人工时或准确聊天起止。

## 输入及范围

已读取最新[修复交接](../fix-001/recheck-request.md)、[修复报告](../fix-001/report.md)、fix-only-03及完整source.patch、实际改后源码/回归/探针；重新加载根AGENTS和完整规则主文，核对正式1.4全部11AC、身份/版本/失败UX与导航、当前规格/冲刺/README。契约沿首轮已读正式来源，其原指纹继续核对；没有重选架构或修改规则。

最新`fix-001/delivery-03/manifest.json` SHA-256为`aeefb314c8194ac3a3f39216f7093de23a49817c6751d8c4eb3a66602d04dd88`。**579条输入/派生指纹全部匹配，无额外/缺失修改，暂存区为空**；首轮清单内134项文件匹配，首轮manifest自身另验指纹。完整source.patch从真实Git基线在临时目录重放成功；仅修复fix-only-03也独立重放成功，见[input-audit.json](input-audit.json)和[fix-patch-replay.json](fix-patch-replay.json)。原字节核验与允许CRLF/LF的重放比较分别记录，不以规范化比较冒充原字节一致。

与首轮相比已有产品源码仅`frontend/src/membership-review.js`和`App.vue`改变；新增1个恢复测试及3个工具文件。后端、auth.js、原迁移0001—0004、SQL LF、锁、规则保持。复验过程没有修改产品、产品测试或开发工具；新探针只写本轮证据目录/.analysis。

## 原三项复验

| 原事件 | 本轮实际核对 | 结论 |
| --- | --- | --- |
| 001 P2：确定拒绝后主动核对丢原因 | 两模式真实SQLite持写锁超过5秒→503；重核同一head/同一pending v1，只GET恢复完整reason/decision并明确尚未保存，POST仍1次。手动保存才第2次POST；本人真实读到拒绝原因。真实createAuth+同步watch的3类确定错误、详情读失败后重试通过 | 关闭原触发；所有读取入口的版本保护另见004 |
| 002 P3：空账号未处理异常 | 非busy真实context清空顺序不再放行undefined owner；前端105项与两模式实际Edge `unhandled: []`，核实期间旧内容隐藏 | 关闭 |
| 003 P3：P10导航无高亮 | 两模式P09/P10均恰有“管理”选中；普通成员/失权不显示管理入口，原页面层级保持 | 关闭 |

独立本轮原件：[demo结果](edge-01/demo/edge/result.json)、[Vite结果](edge-01/development/edge/result.json)、[模型复验](independent-state-result-02.json)；结构化关闭表见[finding-resolution.json](finding-resolution.json)。复用的开发探针输出`independent_recheck:false`固定标签保留；它们由本轮实际运行，独立性按本聊天ID/新目录/指纹判断，不改开发工具结论字段。

## 新确认问题 S14-REVIEW-004 · P2

**列表重新选择同一账号，旧审核草稿被自动绑定到补正后的新申请版本。** 来源为AC-1.4-07的旧审核/新内容保护、EXPERIENCE旧版本重新核对规则，以及修复交接第1项“不把旧决定套新版本”；关联PC-13。

位置：`frontend/src/membership-review.js:50-62`只在账号ID变化时清草稿，随后直接采纳读回快照；`:121`把当前target.version配到既有草稿。

本轮用真实注册/登录/本人申请API及T-02 CLI建立隔离head/申请人，三个独立Edge配置执行：

1. 管理页基于pending v1填写未通过原因，真实写锁使POST返回503；释放锁后主动核对，确认原修复能恢复v1未保存草稿与列表。
2. 另一合法管理会话真实拒绝v1→v2，申请人从本人P04读到原因、补正平台/课题组，真实提交为pending v3。
3. 原管理页点击列表中**同一账号**的“核对申请”；页面取得新平台`IndependentCorrectedPlatform14`和版本3，审核选择仍为未通过、原因仍是v1的旧草稿，且此前未保存提示已清空。
4. 手动点击保存，实际请求带`expected_version: 3`及旧原因，返回200，申请落库rejected v4。第三连接确认新平台/课题组保留，账号资格仍none、profile/head及其他账号保持。

两模式均确认：[demo逐请求结果](selection-02/demo/edge/result.json)、[Vite逐请求结果](selection-02/development/edge/result.json)、[第三连接before/after](selection-02/results.json)、[新版仍带旧草稿截图](selection-02/demo/edge/old-draft-on-new-version.png)、[保存后截图](selection-02/demo/edge/old-draft-saved-as-v4.png)。模型从两个入口作对照：retry会清旧草稿，select不会，见[independent-state-result-02.json](independent-state-result-02.json)。只有锁超时是故障准备；正常拒绝、补正、选择和保存均是真实产品流程，无approved/rejected fixture、无模拟BUSY响应。

影响是旧人工核对决定静默沿用于已补正的新资料，用户不必重新选择决定就可保存错误的旧原因。**没有自动POST重放、后端越权或绕过数据库版本校验**；服务端正确接收到前端拼出的新版请求，问题在草稿版本归属。相关select/submit旧逻辑首轮已存在，本轮相关状态检查才发现，不声称修复新引入。

建议为草稿绑定原account_id+application.version，在select及所有新快照采纳入口统一核对；版本/状态改变则清旧选择/原因并要求重新核对，同版本仍保留本次失败恢复能力。补上“恢复v1草稿→外部真实拒绝/补正v3→列表重选”的回归。当前恢复测试的新版分支只走retry；已有目标切换测试换的是另一账号，未覆盖同账号新版本。验证缺口并入同一事件，不另凑问题。

## 实际执行与相关回归

| 本轮命令/验证 | 实际结果 | 原件 |
| --- | --- | --- |
| `npm.cmd --prefix frontend test` | 105通过，0失败/跳过；含初始无owner恢复、详情暂失败再核对、版本/状态变化、换账号/失权/切目标/暂停/晚响应及未知提交 | [frontend.log](frontend.log) |
| `npm.cmd --prefix frontend run build` | 成功，当前产物用于demo | [build.log](build.log) |
| `python scripts/verify_review_fix.py --output …/edge-01` | 两模式原3项触发及权限/版本/生命周期保护通过 | [edge-01/results.json](edge-01/results.json) |
| `python scripts/verify_review_runtime.py --output …/runtime-01` | 两模式原API→真实CLI→通过/拒绝/本人结果/补正重审→未知/晚响应→重启保持；1280/1440/640、键盘/焦点、降级提醒与旧pending提示清理通过 | [runtime-01/results.json](runtime-01/results.json)、[demo](runtime-01/demo/edge/results.json)、[Vite](runtime-01/development/edge/results.json) |
| `python -m pytest backend/tests/test_membership_review.py -v -s` | 35通过；锁后权限/版本/平台独立唯一、相反决定/双连接竞争、真实补正两序、三对象回滚及第三连接 | [backend-targeted.log](backend-targeted.log) |
| `python scripts/verify_auth_context_return.py --output …/auth-context-01` | Waitress/Vite各5个准确context时序通过，原POST不重放、失败与再次挂起可恢复 | [Waitress](auth-context-01/waitress/result.json)、[Vite](auth-context-01/vite/result.json) |
| 本轮新入口调查 | 模型及两模式真实Edge确认004；不是产品通过 | [selection-02/results.json](selection-02/results.json) |

实际Edge158.0.4370.33，Python3.14.5/SQLite3.50.4与锁定前端环境沿首轮；本轮过程输出与源指纹对应。原301后端全量/IDNA7组/完整旧注册及本人申请专门脚本本轮未另完整重跑，不能说本轮全301通过。后端/IDNA源码保持，35项相关后端及本轮真实注册/申请/审核联动执行已明确列出。

## 原失败与记录边界

首次新分支探针selection-01误以为503后列表仍在，点击不存在按钮而失败，尚未证明用户可达。已保留原日志/截图、selection-probe-v1；修正探针为先正常恢复v1草稿与列表，selection-02两模式才确认用户可达及实际落库。初版模型的直接select也只算初探，最终证据为补齐恢复步骤的*-02。见[tooling-history.json](tooling-history.json)，此工具失败不记产品缺陷。保存会话记录时另因故事编号不能唯一定位实际会话行而停止；已保留record-01-failure.json及首版脚本，仅接续未完成记录，不重复追加问题或指标。开发修复中的原失败/工具误断言/CRLF补丁错误和首轮全部反例均原样保留。

新发现没有直接修复。001—003按原事件关闭，不重复累计PC；004为另一草稿版本根因，新增1个event+PC13对，历史累计7对，ADR0。原首轮“需修改”、两个实际故事聊天、个人工时/等待/准确消息数空缺保持；不计done后返工。规格追加关闭/新待办，README/当前跟踪与CSV仅记录本轮真实结果，不动冻结契约或原生review。

个人库/真实配置未读取或修改，真实SMTP 0；仅临时隔离库/MockSMTP/虚构账号，随机口令不入证据。普通admin/降级是已标识fixture，非正式任免；本轮没有1.5/1.6/3.x、服务器登记或冻结1.7/2.1工作。A本人检查/接受、完整NFR-1共享正向对照、NFR-2三十轮、E1-R1—R4未来真实联合段及现实价值仍待原计划。本轮新004未执行真实人工验收。

交接：另行明确修复004后，再复验本轮真实路径，并保持原三项关闭条件及相关保护；不为报告修改批准规格来降低要求。Git索引、提交/推送未操作。完整原输入保持与仅记录文件变化见final-checks.json/current-manifest.json；首轮和fix-001原件不覆盖。
