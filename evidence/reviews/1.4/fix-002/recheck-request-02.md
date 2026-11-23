# 最新交回原评审聊天：复验 S14-REVIEW-004（最终118项）

请在原评审聊天`01a20805-5805-7dd1-887d-633c743a0bb4`继续顺序复验，不启动子agent。项目根为`D:/UserData/Documents/ChatGPT/软件工程项目`。先完整读根AGENTS.md及`_bmad-output/project-context.md`，再按正式故事/契约核对；规则历史进度不代替当前状态。

真实HEAD/main与本地origin/main：`289a9a443a31e95a308a2eacaad70b3f2e02b939`；全部1.4仍未提交，索引空。原三项已在第二轮关闭，004开发修复待独立关闭。首轮和第二轮原报告/全部原件不改，规格in-review/原生review、A人工接受空、已验收23点、两聊天/PC7/ADR0保持。

先读[最终本轮报告](report-02.md)、[第二轮反例](../round-02/report.md)、[本轮增量](fix-only-02.patch)和[完整源码差异](delivery-02/source.patch)。[全部修改清单](delivery-02/files.txt)含未跟踪源码、探针/过程/证据；[manifest](delivery-02/manifest.json)、[证据索引](delivery-02/evidence-index.md)、[最终机械检查](final-checks-02.json)给出指纹/大小/补丁重放。不要只看Git默认diff漏掉新增文件，也不要把HEAD当当前源码。

重点复验三组：

1. **004原真实路径**：v1填写未通过→真实SQLite503→GET重核恢复同版本草稿/列表→另一合法管理会话真实拒绝v2→本人P04读原因/补正pending v3→原页列表重选同一账号。应显示新资料、空决定/无旧原因、版本变化重新核对提示；保存空决定无POST；重新人工核对并填写新原因后才能手动保存v4。第三连接检查新原因与账号/profile/head边界。
2. **同根因入口与本轮新增修复**：务必复验确定503后先外部拒绝/本人补正pending v3，再经retry读取新版：旧草稿清除后重新人工填写必须能手动保存，不能被空绑定静默拦截。新增失败frontend-boundary-before-01.log及两模式真实重测edge-boundary-after-01已保留。普通草稿和确定失败恢复草稿经select/load同账号新版、已处理状态、读失败后换入口、同版本状态/资格变化、同账号旧响应晚到。普通同版本重读仍保留输入，新版从不重用旧决定；提交成功只显示真实保存结果。检查所有target快照采纳及提交绑定。
3. **原关闭条件保护**：001同版本确定拒绝恢复及尚未保存提示；002非busy临时空账号无异常/无越权内容；003 P09/P10管理导航。维持暂停/失权/换账号/切目标/旧响应丢弃、未知先GET不重放、本人真实结果和正常通过/拒绝/补正重审。

本轮实际：修前106通过/7失败；交付核对新增retry新版重填被拦截的117通过/1失败已修，最终118前端/构建、004两模式Edge和第三连接、原三项Edge/审核runtime两模式及重启通过。首次工具解释器失败原件保留。本轮没有重跑后端35/301、IDNA及专门登录context，后端/auth/导航/迁移/锁/规则未改；历史结果仅按原记录引用，不冒称本轮执行。

当前工具可复跑（项目根，`.venv/Scripts/python.exe`）：`evidence/reviews/1.4/fix-002/run_selection_fix.py evidence/reviews/1.4/fix-002/edge-recheck-new`，输出须不存在。当前工具输出仅限fix-002根；**独立评审请另存工具适配到新评审轮，或复制后只修改输出边界**，保留来源指纹，不写旧目录。前端用`npm.cmd --prefix frontend test`及`run build`；原保护和runtime工具用`--output <新评审目录>`。所有准备使用隔离临时库、虚构账号、MockSMTP和T-02真实CLI；不读写个人库，不发真实邮件，不引入真实任免/撤销/下一故事。不要将`--expect-before`在修后退出失败误判为回归，它专用于旧缺陷存在的修前复现。

请保留round-01/round-02及fix-001/fix-002原字节，复验结果写新round-03；仅实际独立确认后关闭004，若新增问题据证据记录。开发自检不能充当复验，不代填人工检查/接受，不自动暂存提交推送。

此前report.md/delivery-01/117项是较早时点，原字节保留；本请求及report-02/delivery-02/fix-only-02/final-checks-02才是最新交接。新增边界工具run_selection_boundary.py同样只允许本轮新目录，独立评审适配另存新round-03，不覆盖开发证据。
