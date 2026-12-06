# 发给原“课程复现-代码评审”聊天的复验请求

请返回原 **“课程复现-代码评审”** 聊天粘贴以下内容；不是另由本开发聊天关闭问题。

```text
请复验原首轮RCD-01/RCD-02，两项P2。先完整读取根AGENTS.md与_bmad-output/project-context.md，保留首轮“需修改”、问题open及全部失败历史，不因开发自检通过直接关闭。

同一项目：D:\UserData\Documents\ChatGPT\软件工程项目
主基线main / 5f9d499403d66078275ed6ca05dff640e671a13b，修复仍未提交。
请读：
- evidence/reviews/course-demo/round-01/report.md与reviewer-failure-history.md（原件未改）
- evidence/course-reproduction/fix-01/report.md、failure-history.json、delivery-manifest.json、final-audit.json
- fix-only.patch（相对首评候选的修复增量）及candidate-full.patch（相对HEAD的完整候选，含新增源码/测试全文）；核对当前真实文件，不能只审HEAD。

RCD-01：新增scripts/build_frontend.mjs，frontend/package.json只改build入口，无锁/依赖改变。构建前后输入摘要与输出绑定于dist/course-build.json；Python的frontend_inputs与复制白名单分开。请实际核对修改可见前端源码而不build时，原目录serve及新目录prepare均在监听/写入前拒绝、提示npm.cmd --prefix frontend run build，原数据不变；重新build且另建新目录后可见新页面并正常登录。检查输入/产物与元数据类型边界，不把仅新prepare盖旧dist当作修好。

RCD-02：元数据对象/字段类型检查及配置、迁移/SQLite异常的针对性转换。请复核短密钥、损坏虚构库、[]/错误字段、坏TOML、错误迁移版本及坏账号元数据：非零、无Traceback、可理解的非秘密原因和保留现场/另建新目录提示、未监听、原目录所有文件字节保持。不得通过删除/覆盖旧数据恢复，不把原库未打开误称已修好。

开发20项专项在主项目及冷候选分别实际通过；已完整新检出叠修复、锁安装/构建、prepare、RCD-01源码变更拒绝/重建可见标题链路、最终同版四账号Edge、同库新PID重启、冲突拒绝/真实Ctrl+C停止。未重跑全系统/20故事。可复用同字节旧业务/NFR，按影响补必要独立验证，明确你实际新执行和复用的边界。

本次按用户最新澄清，实验A继续观察，不立即结算、不固定等待12月7日。待复现评审/修复、材料与录屏准备就绪后展示清单，由A确认X/Y共同实际截止；若提前截断保留原7天方案并披露局限，缺测不填0，不改首交付/首评/修复。不要沿用首轮报告末尾旧等待安排作为当前任务。O26仍open/root-cause-unknown，D-222风险边界保持；五项人工修改审计结论不变，不造新否决，不上传完整本机JSONL。

请顺序执行、无子agent，不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送、不录屏、不改业务/规则/迁移/锁。只用全新虚构目录，口令/秘密/库不进入报告。保留原round-01，复验结果另写evidence/reviews/course-demo/round-02/，给出两个实际编号各自的独立结论与必要补验。未验证不得关闭，不自动标整个项目或课程完成。结束后将报告路径带回原开发聊天。
```
