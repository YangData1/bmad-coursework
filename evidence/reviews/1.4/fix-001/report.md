# 故事1.4首轮问题修复交接

三项首轮产品问题已按A本次明确委托完成开发修复及针对性重测，**等待原评审聊天独立复验，尚未由评审关闭**。首轮结论仍“需修改”（P2×1、P3×2），原report/findings/反例及全部原字节保持。规格in-review、原生review；人工检查和接受未发生，不计8点，累计已验收业务23点；不开始1.5或冻结候选，不写Git索引/提交/推送。

## 基线与实际范围

真实HEAD/故事基线均为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，main；1.4及修复均为未提交工作区。此次环境默认目录已切换到Codex visualizations，所有项目读写/命令均显式定位`D:/UserData/Documents/ChatGPT/软件工程项目`。开发聊天仍为`01a207e5-2cca-73b0-9e91-5d0e1678f49d`，不是新增会话；本轮首次可靠落盘观测20:22:41 +08:00，之前读取未计时，不当作个人有效投入或消息精确时刻。见[preflight.json](preflight.json)。

本轮先完整重读根AGENTS/项目规则主文、首轮[report](../round-01/report.md)/findings、模型反例/真实503结果/数据库对照/原探针及截图；按来源核对正式1.4/AC09/11、技术授权/版本合同和UX普通输入/导航规则，继续原bmad-build修复路径。技能已在本开发聊天成功render过一次，本轮不重复render；用户明确顺序且等待原评审复验，不启动子agent或把自检当独立评审。既有工作区全部是本故事与已授权评审输入，不重置或丢弃。

产品只改`frontend/src/membership-review.js`、`frontend/src/App.vue`。新增响应式恢复回归测试和隔离Edge修复探针/差异工具；后端、已有auth.js、迁移0001—0004、依赖锁、规则及正式规格冻结块保持。不读取/修改个人数据库，不发送真实邮件；所有写入在临时副本/MockSMTP中。

## 三项对应修复

| 原问题 | 修复 | 实际验证 |
| --- | --- | --- |
| S14-REVIEW-001 P2：BUSY后重核丢原因 | 确定拒绝只记录原目标/申请版本；点击主动重核时短暂保留普通草稿副本，身份核实期间页面仍清理。重读当前授权、同一目标及当前pending版本后才恢复选择/原因，明确标“尚未保存”；目标暂读失败时不显示草稿，下一次主动核对可继续。版本/状态已变化则清旧草稿、显示当前结果，不给旧决定自动套新版本。未知提交仍先GET核对，不走确定拒绝草稿恢复 | 新真实createAuth+flush:sync测试；两模式真实写锁5秒503→手动GET核对→原因完整，只有原1次POST，数据库仍pending/v1/none/无profile；再次手动保存才第二次POST，申请人实际读到拒绝原因。版本变化/权限丧失/换账号/目标切换/切走/晚响应/重复读失败各有回归 |
| S14-REVIEW-002 P3：临时空账号异常 | allowed明确要求正整数owner和当前非空账号匹配，不再允许undefined===undefined。App身份区也明确要求非空账号。非busy核实临时空账号不会进入管理数据加载，保持身份核实期间敏感内容清理 | 修复前真实响应式测试捕获相同TypeError；修复后104前端全部通过，两模式Edge原流程unhandledrejection均为空 |
| S14-REVIEW-003 P3：P10导航未高亮 | “管理”链接依据已有路由meta.management标记selected，保留P09→P10页面及返回层级；不新增页面/权限入口 | 两模式Edge P09、P10的aside a.selected均恰为“管理”，原无权/失权导航仍隐藏 |

草稿恢复仍不决定服务端权限/版本：新POST照常先auth.check，携当前读回的版本，后端取锁后继续重验pending/版本/当前授权；没有自动重放。页面明确区分未保存草稿与当前已保存申请结果；版本变化后的旧决定不会自动关联新内容。

## 本轮真实失败与重测

1. [frontend-before-01.log](frontend-before-01.log)：91通过、4失败。新增三类确定拒绝→真实auth.check恢复原因测试，以及非busy空账号异常反例，均在修复前失败。
2. [edge-before-01](edge-before-01/result.json)：只改变首轮已读探针输出目录，保持反例断言；真实原API/T-02 CLI、SQLite持写锁→503，在本轮修复前重现丢原因、TypeError和P10无高亮，数据库before/after完整保持。工具退出0代表“反例复现成功”，不是产品通过。
3. 修复后先95项，再补版本/权限/目标切换/暂停/未知等边界达到103通过。继续补“重核身份成功但目标暂读失败→再次核对”发现同一P2恢复路径遗漏：[frontend-read-retry-before.log](frontend-read-retry-before.log)为103通过/1失败；补保留当前有权同目标的未显示草稿后最终104通过。不是新独立评审或新增PC事件。
4. 首轮修复Edge探针浏览器实际通过，但Python末尾误要求全部profile不变；探针后半段已真实批准账号5用于普通admin/降级fixture，合法新增profile，故汇总断言失败。见[edge-after-01.log](edge-after-01.log)和demo/edge/result.json。仅修工具断言为除该明确批准对象外原资料不变，保留真实批准的新增关联；另轮[edge-after-02](edge-after-02/results.json)两模式整体通过，不覆盖原失败。
5. 完整差异自检发现本轮retry改动引入首次无旧owner恢复遗漏，新增[frontend-initial-retry-before.log](frontend-initial-retry-before.log)为104通过/1失败。身份核实成功且没有待恢复草稿/原owner时允许按当前完整身份加载列表；有原owner和待恢复草稿时仍严格匹配原身份。修后最终105通过；[edge-after-03](edge-after-03/results.json)是最终源码两模式针对性复测。此前delivery-01保留当时时点，最新交付改为delivery-03，不覆盖原捕获。

## 实际验证

| 命令/范围 | 实际结果 | 原件 |
| --- | --- | --- |
| `npm.cmd --prefix frontend test` | 最终105通过，0失败/跳过；原91与新增14项均执行 | [frontend-final-02.log](frontend-final-02.log) |
| `npm.cmd --prefix frontend run build` | Vite8.3.8成功 | [build-final-02.log](build-final-02.log) |
| `python scripts/verify_review_fix.py --output …/edge-after-03` | 正常demo构建同源及development/Vite，两模式各真实503/草稿重核/手动再提交、导航、非busy清空无异常、真实版本推进后不复用旧草稿、生命周期清理、降级fixture原Cookie403 | [两模式结果](edge-after-03/results.json)、[demo](edge-after-03/demo/edge/result.json)、[development](edge-after-03/development/edge/result.json)及截图 |
| `python scripts/verify_review_runtime.py --output …/runtime-regression-01` | 两正常模式原API注册/登录/申请→T-02真实CLI→真实通过/拒绝/补正重审/未知/旧响应/窗口键盘/身份提醒/重启保持通过 | [runtime-regression-01](runtime-regression-01/results.json) |
| `python -m pytest backend/tests/test_membership_review.py -v -s` | 35通过，含权限/版本/平台竞争/真实补正旧审两序/锁等待/三对象回滚；后端本轮未改 | [backend-targeted.log](backend-targeted.log) |
| `python scripts/verify_auth_context_return.py --output …/auth-context-regression-01` | Waitress/Vite各5种准确登录context时序通过，原POST不重放/切走切回/失败恢复保持 | [Waitress](auth-context-regression-01/waitress/result.json)、[Vite](auth-context-regression-01/vite/result.json) |

实际Edge158.0.4370.33；新针对性探针1280×720/100%，原流程回归1280/1440/640窗口完整操作另证。正常head均经原API与真实CLI建立，非默认账号/网页自批准/直接SQL。普通admin与降级仍是明示隔离fixture，非3.x真实任免；版本变化由真实审核接口推进，额外前端BUSY模拟明确标识，不能混称全部故障都是真实数据库超时。

本轮未重复完整301后端、原IDNA7组或原注册/成员资格专门旧脚本；后端/IDNA源码未改，先前独立301及相关证据在round-01，原审核运行回归含真实注册/申请和结果接续。本轮没有无理由扩大或冒称未跑项通过。完整NFR、1.6真实撤销、E1-R1—R4/角色/登记后续仍按原故事；人工接受/现实参与/真实邮件均未执行。

## 差异与复验交接

- [fix-only-03.patch](fix-only-03.patch)：本轮修复前源码指纹/快照→当前，含新测试/工具，修复前指纹见preflight；不把完整1.4差异冒充仅本次修复。fix-only.patch保留早一轮原字节。
- [delivery-03/source.patch](delivery-03/source.patch)：真实Git基线→当前完整源码，含全部未跟踪新文件及当期evidence内可执行探针。旧日志/图片/历史补丁正文不递归嵌入源码差异。
- [全部文件](delivery-03/files.txt)、[原字节manifest/大小](delivery-03/manifest.json)、[证据清单](delivery-03/evidence-index.md)、[文档差异](delivery-03/documents.patch)/[过程差异](delivery-03/process.patch)。manifest不自散列，六份派生文件均在总清单；旧delivery-01及round-01保持。
- [交回原评审请求](recheck-request.md)：请在原评审聊天独立复验后决定是否关闭原三项，首轮仍需修改。本开发自检不替原评审勾关闭，不代填人工接受。

源码/文档/CSV仅按事实同步：同一个开发聊天+同一个评审聊天共2个，不因本次修复增加会话；PC6/ADR0沿既有事件保持，问题修复不新增计数；个人有效分钟/等待/消息数仍空。无规则变更、个人库/真实SMTP、Git暂存/提交/推送或1.5开工。


最终派生补丁检查接续：fix-only.patch/fix-only-02.patch在Windows经write_text转成CRLF，无法对修复前LF源码直接git apply；完整source.patch不受影响。修差异工具改write_bytes后生成fix-only-03.patch，临时目录重放通过，旧补丁不覆盖。首次采集stderr默认GBK解码失败也保留，第二次明确UTF-8取得原失败及重测输出，见fix-patch-replay-01-failure.json和fix-patch-replay-02.json。最终交付delivery-03，delivery-01/02仅是当时捕获，不用于最新源码指纹；工具修正不改变产品/SQL/锁/规则，也不算新增评审产品事件。
