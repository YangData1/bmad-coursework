# 故事1.4修复最终交接 · fix-002第二次捕获

**S14-REVIEW-004已开发修复，最终自检通过，等待原评审对话复验；004仍open。** 最新入口为本报告、[复验请求](recheck-request-02.md)、[本轮增量](fix-only-02.patch)及[完整源码差异](delivery-02/source.patch)。原001—003已在round-02关闭；首轮、第二轮“需修改”及全部原件保持。规格in-review/原生review，A人工检查与接受留空，累计23点。

实际基线/HEAD/main、本地origin/main仍为`289a9a443a31e95a308a2eacaad70b3f2e02b939`；全部1.4是未提交工作区。开发聊天`01a207e5-2cca-73b0-9e91-5d0e1678f49d`，顺序、无子agent，未新增聊天或独立评审。初始可靠观测见[preflight](preflight.json)，本次记录观测2026-11-24T00:06:46.232070+08:00（Asia/Shanghai），不是个人工时。

## 最终行为与新增自检修复

完整根因、正式来源与11项AC接续见[首次修复报告](report.md)；批准需求/架构/规则未改。产品仍仅改`frontend/src/membership-review.js`，草稿绑定账号ID+申请版本+当时资格，所有快照入口统一核对。select/load读到新版或已处理状态清旧决定/原因/字段，提示重新核对；同版本保留普通编辑和确定失败恢复。未知先GET，不重放；身份/失权/目标/旧响应保护保持。

交付核对时发现本轮新引入的遗漏：retry恢复入口读到pending新版后，清草稿同时清除了绑定，管理员重新输入也被提交保护静默拦截。新增回归得到**118项中117通过/1失败**，见[原失败](frontend-boundary-before-01.log)、[当时源码指纹与来源](boundary-failure-01.json)。修复是在清旧草稿后经同一快照入口采纳当前版本，重新填写的草稿有正确归属；不会恢复旧原因。最终**118项通过**，新增测试累计13项。该开发遗漏如实保留，不冒称原评审发现或已独立关闭。

此前[report.md](report.md)、117项日志、fix-only.patch、delivery-01和final-checks.json是较早时点，原字节保留；不能拿较早manifest代表现在源码。最新文件均另存02，不覆盖已捕获失败/报告/差异。

## 最终实际验证

| 检查 | 真实结果/证据 |
| --- | --- |
| 前端全量 | [frontend-after-03.log](frontend-after-03.log)：118通过、0失败/跳过。修前7项失败及新边界1项失败均保留 |
| 构建 | [build-02.log](build-02.log)成功；最终demo采用该产物 |
| 004列表重选原真实路径 | [edge-after-02](edge-after-02/results.json)：demo/Vite均真实SQLite503→恢复v1未保存草稿→另一合法head会话真实拒绝v2→本人读原因/补正pending v3→原页列表同账号重选，清旧草稿并提示。空决定保存无POST；手动重新填新原因后才保存v4，第三连接正确 |
| 新增retry新版边界 | [edge-boundary-after-01](edge-boundary-after-01/results.json)：两模式在503后先由外部真实拒绝/本人补正到v3，再由retry重核。清旧草稿/空决定无POST，重新填写可手动保存v4；旧原因未保存，账号/profile/head/其他账号保持 |
| 原001—003及权限保护 | [original-fix-regression-02](original-fix-regression-02/results.json)：最终两模式同版本恢复及尚未保存提示、临时空账号无未处理异常、P09/P10恰有管理导航选中；暂停/失权/当前403/版本状态变化保持 |
| 正常审核及本人联动 | [runtime-regression-02](runtime-regression-02/results.json)：最终两模式原API注册/登录/申请→真实T-02 CLI→真实通过/拒绝/本人原因/补正重审，未知/晚响应、三窗口/键盘/提醒、第三连接和重启保持通过 |

两种模式Edge158.0.4370.33、隔离副本/虚构账号/MockSMTP。004与新增边界各用三个独立Edge配置；只有锁超时是故障前置，拒绝/补正/保存全走真实产品。正常head由T-02真实CLI产生，另一审核会话同一合法原账号，没有默认账号/直接SQL提权/网页自批准。原保护/runtime中的普通admin/降级仅沿用明确异常fixture，不冒充任免故事。

最终截图：[列表重选清草稿](edge-after-02/demo/edge/new-version-draft-cleared.png)、[空决定字段提示](edge-after-02/demo/edge/new-version-requires-new-decision.png)、[新版新原因保存](edge-after-02/demo/edge/new-decision-saved-as-v4.png)；retry对应图片位于edge-boundary-after-01各模式edge目录。

命令从项目根运行：`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`；Python均使用项目`.venv/Scripts/python.exe`，004工具`evidence/reviews/1.4/fix-002/run_selection_fix.py <新目录>`，新版retry工具`run_selection_boundary.py <新目录>`；原保护` scripts/verify_review_fix.py --output <新目录>`、正常链` scripts/verify_review_runtime.py --output <新目录>`。工具原始输出、退出码及source指纹见各日志/results。原系统Python缺依赖的失败及修前两模式反例继续保留，不重定义为产品通过。

## AC与未执行边界

本轮重点AC-07旧版本、AC-09失败/手动重核、AC-10真实补正联动、AC-11反馈/键盘/保持；AC-01/02/03/06由最终正常链/原保护复验。逐项11AC表见report.md；AC-04原账号重获批、AC-05后端平台并发唯一、AC-08中段回滚及后端锁内复核沿未改后端及round-02相关35项证据，本轮未重跑后端专项或301全量。IDNA/原注册与准确登录context专门脚本本轮未完整重跑，代码保持；118前端含旧输入/身份保护。不能说本轮全301/全系统通过。

未来1.5/1.6/1.7/2.1及史诗2/3真实联合段、完整NFR-1/NFR-2、现实人选/人工核对/采用价值及A本人接受仍待原范围；没有开始或预生成冻结候选。隔离正常链不替代人工验收。

## 最新差异与记录

[本轮修复增量](fix-only-02.patch)从fix-002修前快照起，含未跟踪新增探针；[完整源码差异](delivery-02/source.patch)从真实HEAD起，包含全部1.4及历史评审可执行探针。[全部修改文件清单](delivery-02/files.txt)含未跟踪文件；[证据索引](delivery-02/evidence-index.md)、[指纹与字节大小](delivery-02/manifest.json)、[最终检查](final-checks-02.json)给出原字节摘要、真实补丁重放/历史保护。旧补丁、ZIP及历史报告只列路径与指纹，不递归嵌入；不新建ZIP。manifest不散列自身，完整源码及修复补丁均已在临时目录实际重放。

004沿原event+PC13，未填resolved_at；原三项关闭保持，同一开发聊天不增会话，累计PC7/ADR0不因本次修正重复计算。个人有效分钟/等待/准确消息数缺测留空，未done不算done后返工。个人库/秘密配置未读写，真实邮件0，无暂存提交推送。**最终结果是开发自检通过，尚非原评审独立复验或A接受。**

最终机械检查首次因工具把带reason属性的冻结标签误作无属性标签而IndexError，未得检查结论；修正选择器后重跑，规格原文未改。[工具失败原件](final-check-tool-01.json)保留，不计产品问题或PC/ADR。
