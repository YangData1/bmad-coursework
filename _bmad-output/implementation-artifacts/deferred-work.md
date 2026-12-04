# 延后事项接续

## Deferred from: code review of spec-2-5-update-own-plan（2026-12-03）

- **D22-01 / medium / defer，未关闭**：沿2.2原编号接续，非2.5新增缺陷。独立核对固定`backend/tests/test_git_checkout.py:49/151`的0006_probe仍与现有迁移链重号，源码未变；原Git检出六项内部会git add/checkout-index，本轮明确排除未执行。231源码/3构建/15保护文件与索引核对不替代真实检出；后续仍需明确允许隔离仓库暂存的任务中适配探针并执行原六项。见[2.5独立首评](../../evidence/reviews/2.5/round-01/report.md)。不因记录延期而关闭问题。

## Deferred from: code review of spec-2-4-end-own-registration（2026-12-02）

- **D22-01 / medium / defer，未关闭**：沿故事2.2原独立评审编号接续，非本次新增缺陷。`backend/tests/test_git_checkout.py:49`固定写入`0006_probe.sql`，当前已有0006—0008迁移，迁移解析器要求从0001连续编号，因此未来迁移探针仍重号。原Git检出六项含临时仓库`git add/checkout-index`，本任务禁止暂存，整模块未执行；指纹一致不代表检出通过。后续须在明确授权隔离仓库暂存的任务中适配探针并执行原六项，不由本记录自动关闭。原始证据：`evidence/reviews/2.2/round-01/report.md`；本次影响核对：`evidence/reviews/2.4/round-01/report.md`。


## 2.5接受后的债务接续（D-205，2026-12-03）

故事2.5已明确接受并done；R25-01由原评审round-02独立关闭。**Git六项仍未执行，D22-01仍medium/defer/open，固定0006_probe重号未修**；不因接受或指纹一致关闭。未来服务器修正/停用启用/管理关闭、角色/E1-R4及全系统义务继续对应故事；本次不开发2.6。[接受收口](../../evidence/acceptance/2.5/closeout.md)。


## 2.6接受后的保留项接续（D-208，2026-12-03）

故事2.6已明确接受并done；R26-01由原评审round-02独立关闭。O26-01仍open/root-cause-unknown，间歇身份核实失败/清草稿风险继续披露；人工首次普通选择后未能直接输入的现象另存、原因未定，等待目标加载后的明确复查符合，不能据此归因或混同O26-01。

Git六项仍未执行，D22-01 medium/defer/open、固定0006_probe重号未修；指纹一致不放行Git检出/旧库启动/未来迁移门禁。2.6原ID修正当期联动已有证据，未来2.7真实停用/统一关闭、2.8启用与状态版本链、3.x角色/E1-R4及全系统最终NFR/完整恢复继续补验，不计未来能力通过。实验A至2026-12-07T19:56:03+08:00观察，不结算，不开发2.7。[接受收口](../../evidence/acceptance/2.6/closeout.md)。

## D22-01独立关闭与全系统接续（2026-12-05）

用户带回[evidence/reviews/D22-01/round-01/report.md](../../evidence/reviews/D22-01/round-01/report.md)：新增待修0，D22-01独立closed/verified，原六项实际6/6通过；按明确指令同步当前问题状态。上述各阶段的defer/open/未执行保留原时点，不回改旧评审或失败。当前维护规格done不改变20条业务故事点数或史诗状态。

最新head完整库备份/另路径恢复、真实完整检出加已评审补丁、锁安装/引导/两模式/重启机器结果及264项AC/FR/NFR/跨故事合并，见[本批矩阵](../../evidence/system-verification/2026-12-05-02/system-verification-matrix.md)。只剩本批恢复本人三项补核尚空，O26-01继续open/root-cause-unknown，不代填风险接受或关闭；现实价值/课程门禁、R1—R3回顾和实验A原截止仍保持。


### 恢复本人补核结果接续（D-221，2026-12-05）

A对本批M1—M3回复“都符合预期”，最新head另路径恢复本人核对完成；反馈后全表/归属/角色和同端口新PID重启/停服只读核对一致。此前“待反馈/尚空”为当时状态，不回改历史报告。D22独立关闭保持，O26继续open/root-cause-unknown，风险接受与全系统无保留接受未作，不关闭史诗/冲刺/项目或提前结算实验A。证据见evidence/system-verification/2026-12-05-02/manual-confirmation-01/report.md。


### O26课程交付风险接受接续（D-222，2026-12-05）

A已明确选择B，仅接受当前已验证候选和本次课程交付的身份核实失败/中断/未保存名称或说明草稿丢失风险。O26继续open/root-cause-unknown，保留自然再现后的脱敏取证、定位、修复及独立复验责任，不代表生产适用或全系统无保留通过。影响/未知范围/恢复与草稿限制见根KNOWN-LIMITATIONS.md及02批risk-decision-01/decision.json。D22独立关闭、原失败及未决历史保持；不自动关闭史诗/冲刺/项目或提前结算实验A。
