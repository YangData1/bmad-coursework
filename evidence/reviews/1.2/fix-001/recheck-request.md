# 故事1.2修复后的复验请求（发回原评审聊天）

项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。现在委托复验S12-REVIEW-001（P2）及S12-REVIEW-002（P3）的fix-001修复，仍使用本评审聊天和已安装bmad-code-review。中文、每轮最多三问、顺序无子agent；不自动修复/标done/人工接受/提交推送，不进入1.3。

1. 先完整读取根AGENTS及`_bmad-output/project-context.md`，按来源回查epics故事1.2完整范围和AC-08/09、T§3.2、UE身份核实/未知结果、PC-08/13。读取原`evidence/reviews/1.2/round-01/report.md`、findings及context/home复现，首轮“需修改”必须保留，不能用本轮通过回改首轮。
2. 核对实际目录、HEAD与故事基线`ff10927b0a1a5063864b91fe88a4106eacad82e3`。实现和修复均未提交；以`evidence/reviews/1.2/fix-001/delivery-02/manifest.json`、files.txt、complete.patch、review-input.zip核对当前完整工作区和逐文件摘要，包含未跟踪新增源码/测试/工具/证据。修复前实际状态另有fix-001/preflight.json和before-sources；`fix-only.patch`只作修复聚焦，不代替完整故事输入。若指纹漂移请报告具体文件，不沿用旧delivery-01当当前实现。
3. 读取`fix-001/report.md`，实际核对auth.js提交收口/待核实队列、App.vue生命周期调度与遮挡，及SetupView.vue文案。修复要求仍是废弃旧响应、不重放密码或登录POST、未核实不展示本人内容、失败/结果不明可核对恢复；不能仅靠刷新。三个产品文件之外不应有本轮业务改动，后端/迁移/锁/SQL LF及IDNA均保持。
4. 新目录保存复验，例如`evidence/reviews/1.2/round-02/`；不要覆盖round-01或fix-001任何原始记录。运行`npm.cmd --prefix frontend test`（开发最后45 passed）及构建。按风险执行原登录/注册回归；后端未改且fix-001后端179 passed，是否重跑由实际复验范围决定，记录真实命令及未执行项。
5. **必须执行准确时序**：`uv run --frozen python scripts/verify_auth_context_return.py --output evidence/reviews/1.2/round-02/context-return`。工具为Waitress及Vite各5场景，真实1.1 API/临时库/MockSMTP/CSRF/独立Edge，无真实邮件。延迟的是POST成功后context返回应用前，切走再切回，然后释放旧context；应发新GET、废弃旧内容、不重放POST并自动恢复。另核实结果不明分支、新核实失败/再次被挂起时有可用核对按钮，键盘点击后不刷新恢复；首页`/`与`/setup`说明准确并保留bootstrap共享/管理关闭。
6. 检查修复前回归35通过/10失败以及before-edge真实复现，修复后45/0及两路径结果，确认测试覆盖的是首轮context时序，而不是只延迟登录POST。first工具中止单列，退出0的before-edge只表示“复现到了缺陷”，不能算产品通过。
7. 按原event_id记录复验/关闭或仍需修改，不新建重复PC事件。首轮两个独立问题，同一P2关联PC-08/13为两个event+PC对，ADR0；历史度量保持。复验结论/证据放round-02并按真实情况同步issues/spec/metrics，同一评审聊天不另计会话数。个人工时未测留空。A人工接受仍未发生，不计故事完成点数。

无真实SMTP或个人数据库操作，不索取密码/授权码；active/admin/head和hash/version仍只限批准测试前置。T-02、1.3、换邮箱、找回、冻结1.7/2.1和未来联合回归不提前实现/计通过。完成后给出两项问题各自实际复验结论及剩余人工义务，继续review。
