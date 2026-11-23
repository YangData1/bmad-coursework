# 故事1.4 · S14-REVIEW-004开发修复交接

**004已开发修复并通过本聊天自检，仍待原评审复验关闭。** 原001—003在round-02已关闭；首轮、第二轮“需修改”及全部原件保持。规格in-review、原生review，A人工检查/接受空，已验收业务23点，不计本故事8点。

开发聊天`01a207e5-2cca-73b0-9e91-5d0e1678f49d`顺序执行，无子agent。真实HEAD/main及本地origin/main仍为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，故事1.4全部未提交；本轮开始[快照与指纹](preflight.json)。首次可靠观测2026-11-23T23:53:20.305255+08:00，记录观测2026-11-24T00:01:04.755551+08:00，Asia/Shanghai；不是准确聊天起止或个人工时。

## 根因与修改

已完整读取根AGENTS、规则主文、[round-02报告](../round-02/report.md)、findings及两个入口模型对照、两模式真实反例/第三连接；沿正式AC-1.4-07/09/10/11和UX版本重新核对规则。首轮已有select/submit逻辑遗漏草稿归属，不称fix-001引入。

产品仅改`frontend/src/membership-review.js`：

- 草稿绑定账号ID、申请version和当时资格；所有目标快照采纳共用校验。同账号同pending版本保留输入；版本/状态/资格变化清决定、原因、字段及旧恢复凭据，明确提示按最新内容重新核对。
- 确定拒绝后重核同版本、暂读失败后恢复仍保留未保存草稿与原归属；列表重选/load不能把旧草稿套新版。提交只允许与当前快照匹配的草稿。审核成功清草稿后采纳实际返回结果。
- 维持当前授权、身份暂停/失权清理、目标及响应代次保护；未知结果先读取，不自动POST重放。后端、auth.js、App导航、迁移0001—0004、SQL换行/摘要、规则与锁保持。

测试新增12项（修前先新增8项，后补4项），覆盖普通编辑/503恢复两类草稿经select/load到同账号v3、已处理状态、同版本重读、暂失败后换入口、同版本状态/资格变化、同账号旧响应晚到。交付工具只扩展指定fix-NNN根，默认fix-001兼容；新探针在本轮目录。

## 真实失败和重测

| 执行 | 实际结果 | 证据 |
| --- | --- | --- |
| 新反例修前前端 | 113项：106通过/7失败；原105及新增1项通过 | [原日志](frontend-before-01.log)、[当时新增测试差异](frontend-before-cases.patch)、[版本对应](frontend-provenance.json) |
| 修前Edge第一次 | 系统Python缺项目依赖，configure-local失败；非产品结论 | [日志](edge-before-01.log)、[详细错误](edge-before-01/demo/configure-local.log) |
| 用.venv另轮修前Edge | demo/Vite均真实复现旧v1草稿附v3，手动保存成v4；退出0表示反例复现 | [第三连接](edge-before-02/results.json)、[demo](edge-before-02/demo/edge/result.json)、[Vite](edge-before-02/development/edge/result.json) |
| 修后前端 | 113项通过；再补4项，最终117通过/0失败/0跳过 | [113项](frontend-after-01.log)、[最终117项](frontend-after-02.log) |
| 构建 | Vite成功，demo用当前产物 | [构建日志](build-01.log) |
| 004修后真实Edge | 两模式：同版本恢复/重选保留；外部拒绝v2、本人补正v3后列表重选清旧草稿/有提示；空决定无POST，重新填新原因才手动保存v4 | [demo](edge-after-01/demo/edge/result.json)、[Vite](edge-after-01/development/edge/result.json)、[第三连接](edge-after-01/results.json) |
| 原001—003保护回归 | 两模式真实503→同版本GET恢复、暂空账号无未处理异常、P09/P10“管理”选中；当前权限/暂停/版本变化清理通过 | [结果](original-fix-regression-01/results.json)、[demo详情](original-fix-regression-01/demo/edge/result.json) |
| 原审核正常链路回归 | 两模式真实注册/申请→T-02真实CLI→通过/拒绝/本人结果/补正重审、未知/晚响应、窗口/键盘/提醒和重启保持通过 | [结果](runtime-regression-01/results.json)、[demo详情](runtime-regression-01/demo/edge/results.json) |

运行命令均从项目根，Python使用`.venv/Scripts/python.exe`；前端`npm.cmd --prefix frontend test`及`run build`。004探针：`evidence/reviews/1.4/fix-002/run_selection_fix.py <新输出目录>`，修前加`--expect-before`。原保护` scripts/verify_review_fix.py --output <新目录>`，正常链` scripts/verify_review_runtime.py --output <新目录>`；输出不可存在。原首轮/第二轮反例脚本没有修改。

新Edge探针每模式三个隔离Edge配置，实际版本158.0.4370.33。临时副本原API注册/登录/本人申请，MockSMTP，停止bootstrap后T-02合法CLI建立head；另一管理会话用同一合法head原账号，没有任命/直接改SQL。只有锁超时是故障前置；拒绝、本人读原因、补正和保存全是真实业务。第三连接确认v4使用**新核对原因**，新平台/课题组保持，账号资格none、profile/head/其他账号不变。新分支没有状态fixture；原保护/runtime中的普通admin/降级仍是明确异常fixture，不冒充正式任免。

截图：[新版清草稿](edge-after-01/demo/edge/new-version-draft-cleared.png)、[必须重选决定](edge-after-01/demo/edge/new-version-requires-new-decision.png)、[新决定保存](edge-after-01/demo/edge/new-decision-saved-as-v4.png)。列表与详情各是读取时的快照，实际处理仍以当前目标版本为准。

## AC接续与验证边界

| AC | 本轮接续 |
| --- | --- |
| 01 管理入口/当前目标 | 原保护及runtime两模式，004同账号读取v3详情通过 |
| 02 通过三对象 | runtime真实通过及第三连接；后端事务实现保持 |
| 03 原因/隐私/补正 | 004真实拒绝/本人读原因/补正/新原因保存；原保护权限分支通过 |
| 04 原账号重获批 | 后端及原测试保持，沿round-02后端35项证据；本轮未重跑该专项，真实撤销仍待1.6 |
| 05 平台唯一竞争 | 后端及原测试保持，沿round-02后端证据，本轮未重跑并发专项 |
| 06 当前权限 | 原保护失权/清理/403通过；锁内服务端复核实现保持 |
| 07 旧版本/补正竞争 | 本轮004两模式真实反例与修后重测、模型select/load/晚响应；后端独立并发沿round-02 |
| 08 原子性 | 后端保持，沿round-02中段回滚及第三连接证据，本轮未重跑故障注入 |
| 09 错误/未知 | 本轮真实503、GET恢复、清旧草稿提示/空决定阻止POST，runtime未知/晚响应通过 |
| 10 本人联动 | 004及runtime均真实审核/本人读原因/补正/重新核对；fixture没有替代 |
| 11 UX/键盘/保持 | 本轮两模式导航/新反馈截图，runtime三窗口/键盘/重启；未代替A人工验收 |

完整原AC覆盖见[开发报告](../../../acceptance/1.4/report.md)及[第二轮报告](../round-02/report.md)。本轮没有重跑35后端专项、301后端全量、IDNA专门脚本、完整旧注册/登录context专项；这些代码保持，前端117含原输入/身份回归。不得把历史通过称本轮全量通过。未来1.5/1.6/1.7/2.1/史诗2/3真实联合段、完整NFR-1/NFR-2、现实人工核对/价值和A本人接受仍待原计划。未启动/预生成冻结候选。

## 交付与状态

[原评审复验请求](recheck-request.md)；[本轮修复源码增量](fix-only.patch)；[从真实HEAD起完整源码差异](delivery-01/source.patch)；[完整清单含未跟踪](delivery-01/files.txt)；[证据清单](delivery-01/evidence-index.md)及[原字节指纹/字节大小](delivery-01/manifest.json)。源码与本轮补丁均在临时目录实际git apply核对，结果见[最终检查](final-checks.json)。旧差异/ZIP只列路径与摘要，不递归嵌入，不新建ZIP；manifest不散列自身。

个人库及现实秘密配置未读写、真实SMTP0。原评审目录/fix-001按preflight逐字节保护；issues沿004未resolved，原001—003关闭保持；同一开发聊天不增会话，PC7/ADR0不重计。个人分钟/等待/准确消息数空缺；未done不计done后返工。无暂存、提交、推送。**本报告是开发自检，不是新聊天独立评审，也不是A人工接受。**
