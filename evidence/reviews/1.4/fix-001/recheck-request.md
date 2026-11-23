# 请原评审聊天复验故事1.4三项问题

请回到原评审聊天`01a20805-5805-7dd1-887d-633c743a0bb4`，使用原已加载的bmad-code-review接续复验。项目根`D:/UserData/Documents/ChatGPT/软件工程项目`；先完整读取根AGENTS和`_bmad-output/project-context.md`，再读首轮`evidence/reviews/1.4/round-01/report.md`及三项反例，和本轮[修复报告](report.md)。中文、每轮最多三问，顺序无子agent。

真实HEAD/基线仍`289a9a443a31e95a308a2eacaad70b3f2e02b939`、main；1.4及修复未提交。请先核对[当前原字节manifest](delivery-03/manifest.json)、[全部修改文件](delivery-03/files.txt)，不能以仅已跟踪git diff评审。完整源码差异见[delivery-03/source.patch](delivery-03/source.patch)，仅本轮修复见[fix-only-03.patch](fix-only-03.patch)。原始round-01、开发/修复早一轮delivery-01及旧失败完整保持，不重写首轮“需修改”。本次开发自检不是独立复验结论。

请逐项复验：

1. **S14-REVIEW-001 P2**：原真实SQLite写锁503后，主动重核当前权限/同目标/同pending版本，选择和完整未保存原因可继续编辑，页面明确草稿尚未保存；只一次POST，手动再次保存才新POST。读取暂失败后再核对仍可恢复。同版本允许，版本/状态变化不把旧决定套新版本；换账号、失权、目标切换、真正pagehide/pageshow和晚响应不能回填草稿；未知提交保持先读三对象/不重放。服务端原锁内授权/版本/唯一/三对象事务保护仍需保持。
2. **S14-REVIEW-002 P3**：使用真实createAuth及管理页flush:sync监听复验非busy核实，account临时null/status旧authenticated/旧management时不加载管理数据、不抛未处理Promise异常。检查浏览器unhandledrejection，身份未完整不得展示旧资料。
3. **S14-REVIEW-003 P3**：P09和P10的管理导航都selected，沿正式层级；失权/普通成员不展示管理入口。

产品仅改membership-review.js和App.vue；新增回归`frontend/tests/membership-review-recovery.test.js`、隔离Edge探针和最新差异工具。后端、auth.js、原迁移/锁/规则未改。请独立核对修复最小范围与相关旧保护，不将开发报告直接当复验。

可使用下列命令，新证据输出另存`evidence/reviews/1.4/round-02/`，不得覆盖fix-001或round-01：

```powershell
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_review_fix.py --output evidence/reviews/1.4/round-02/edge-01
uv run --frozen python scripts/verify_review_runtime.py --output evidence/reviews/1.4/round-02/runtime-01
```

需要时重跑35项后端审核或登录准确context回归；开发本轮最终105前端/35后端审核/构建、最终edge-after-03两模式针对性Edge和原审核完整运行回归、两路径登录准确context均通过。还请核对首次身份失败无旧owner后重试可读列表的回归；本轮先104通过/1失败，修复后105通过。新增失败/工具误断言及修后另轮证据见报告。独立复验要注明实际执行/未执行范围，不冒称本轮已重跑全301后端或完整NFR。

只用隔离临时库/虚构账号/MockSMTP、T-02真实CLI；不读改个人库、不发真实邮件，不输出口令/授权码/秘密，不提前任免/撤销/登记/1.5或冻结1.7/2.1。普通admin/降级和受控前端错误是标注的异常前置，不冒充真实已交付业务。

复验后逐项记录原事件是否关闭、证据和实际范围；有新增问题如实记录，不直接修复。首轮始终“需修改”，规格in-review/原生review保持，人工检查及接受空，累计23点；不暂存、提交、推送或开始下一故事。个人工时/等待/消息数缺测留空；不重复累计同一PC事件。
