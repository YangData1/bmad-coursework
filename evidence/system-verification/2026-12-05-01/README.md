# 本轮技术验证交接

基线bb6ef6a6c1e20128467847f933f063ac08599a96/main；所有修改未暂存/提交/推送。20条故事done、162点保持，史诗/冲刺/项目未关闭。根入口为AGENTS.md，规则主文完整读取后再接续。

1. [验证台账](verification-ledger.md)：15项FR、两项NFR、跨故事、权限、并发、恢复和干净运行的已有证据与缺口。
2. [D22修复报告](d22-report.md)：修前5通过1失败、虚构污染红灯、修复及最终普通入口23通过；[逐项结果](d22-results.json)、[源码差异](d22-source.patch)、[指纹](d22-delivery.json)。D22-01仍open待独立确认。
3. [O26取证报告](o26-report.md)：两模式各12项观察/3受控故障通过；原间歇异常未复现，O26-01仍open/root-cause-unknown。原失败、采集器工具失败及修正后新轮均保留。

[独立评审请求全文](independent-review-request.md)已准备；不是本聊天已完成独立评审。请在同项目的新空白聊天发送：

> 请独立评审本轮D22-01测试修复。先完整读取根AGENTS.md和规则主文，再读取D:\UserData\Documents\ChatGPT\软件工程项目\evidence\system-verification\2026-12-05-01\independent-review-request.md并按其范围执行。顺序工作，不启动子agent；不修改产品、原证据、主项目Git索引或配置。完成后给独立报告，交回原处理聊天。

本轮bmad-build使用小范围oneshot实现，自检后停在in-review；用户要求覆盖技能默认子agent、同聊天自动收口及自动commit。后续是否关闭D22-01由独立报告决定；O26未知根因不能随D22关闭。此刻无需A重复操作已具备同版证据的页面，也不要求风险接受。

下一批按独立结果处理必要修复/复验，再推进最新head完整库备份另路径恢复、当前HEAD干净检出/锁安装/从零引导启动，以及完整FR/NFR证据矩阵合并；尚未执行部分不得写通过。必要本人检查单独给目录、角色、步骤和预期，每批最多三项。

主项目索引及HEAD保护见[核对](protection-current.json)，433项保护文件中预期变化仅backend/tests/test_git_checkout.py；其余业务、规则、规划、SQL、锁和状态保持。新增测试、维护规格及本目录证据另列[最终交付清单](final-manifest.json)，不含个人材料、随机口令、数据库、依赖、缓存或旧大封存。既有四项本地排除保持，不再次询问。

R1—R3效果待第二轮回顾；实验A到2026-12-07 19:56:03北京时间再按实际观察结算。课程门禁、现实管理员/外部用户价值不由本轮技术通过证明。
