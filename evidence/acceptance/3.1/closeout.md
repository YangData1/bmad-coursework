# 故事3.1正式接受收口

A在新版人工15项及必要补查、逐AC最终验收汇总后明确回复“接受故事3.1”（D-215）。原首评“需修改”和全部失败保留，R31-01已由原独立评审round-02关闭，新增待修产品问题0项。**原生与规格同步done，本故事8点，累计18条136点；第二轮接受8条68点，剩3.2/3.3两条26点。**

接受后首次显式工具时钟观测为`2026-12-04T14:59:40+08:00`，仅作接受记录代理，不是准确消息/点击时刻或个人工时；成功同步时刻见[接受决定](acceptance-decision.json)。

## 验收依据与历史保护

[逐AC最终汇总原件](manual-session-01/final-acceptance-summary.md)、[15项本人结果及差异](manual-session-01/manual-results.md)和[本轮会话指纹](manual-session-01/final-session-manifest.json)保持原字节；其中等待接受、review及human_acceptance=null是展示时状态，当前接受另存，不回填旧记录。本人完成正常选择/任命/取消/纠错焦点、原会话管理、本人登记/角色资格边界、重启和限定停止；精确竞争/晚响应/焦点竞争引用技术证据，不用普通点击冒充。

[原首评](../../reviews/3.1/round-01/report.md)仍为“需修改”；[原评审第二轮复验](../../reviews/3.1/round-02/report.md)及[当前问题状态](../../reviews/3.1/round-02/findings.json)记录R31-01独立关闭。复验实际前端555/构建、两模式原探针4组、实际DOM矩阵34组、两模式完整流程及各自重启通过；4/34存在重叠，不累加成38项独立AC。首评独立后端90与开发历史932+3分批覆盖、最终90重跑子集分开；最终935只是收集，**本轮及复验均未执行后端935全量**，不改写为通过。

M10首次在主管窗口操作的登记5差异、A澄清回到甲原窗口、M10-R2/M11-R1/M12-R1补查均保留。补查后口述“甲6/主管7”与只读归属相反，首次证据断言失败及按account_id重新核对通过分别保存。最后一批明确按甲ID2/登记7、主管ID1/登记6指导，A反馈符合；不清理额外主管记录，不把这些差异自动列为产品缺陷或篡改原反馈。未提供的CSS尺寸/缩放、每次点击时刻或工时仍为空。

## 版本、完整差异与文档增量

真实基线/HEAD仍为`158e915b3b7ca58f1384b9f9aef3e52a13867cf2`、main，标题`feat: re-enable original server without restoring old registrations`。3.1实现及焦点修复仍是未提交工作区，不以该HEAD冒充新功能提交或远端上传；未联网检查远端。

原已复验[完整源码差异/新增文件/修复增量及指纹](../../reviews/3.1/fix-001/delivery/manifest.json)继续引用，source.patch、documents.patch、fix-only.patch、fix-documents.patch不覆盖。本次仅修改README、规格/冲刺状态、史诗缓存、decision-log及进度文档六份；完整增量见[documents-increment.patch](closeout-01/documents-increment.patch)，当前文件指纹见[accepted-manifest.json](accepted-manifest.json)，收口核对见[final-audit.json](closeout-01/final-audit.json)。不生成ZIP或重复源码封存，仅保留六份文档修前副本供精确核对。

287份已复验源码/依赖和3份构建、规则、0001—0008迁移、锁文件、原评审/开发失败/人工会话及Git索引保持。索引SHA-256仍`10aa9b0535f950d474c8608992f8e84305cf4bca899677c4cf01b56083a10aef`，无暂存路径。未重跑同字节产品套件；只做接受前后文件/状态和停服核对。

新版虚构副本`.analysis/review-isolated-administration-manual-20261204T045642267194Z`仍停止，业务数据库摘要与人工结束时相同，原唯一head ID1/version1、甲ID2 active/admin保持；旧人工库不变。秘密和完整虚构库留在忽略目录，不复制到交付证据。既有`evidence/acceptance/2.7/backend-target-01.log`及2.4 round-01、2.6 round-01/02的npm缓存继续保留并排除。

## 保留义务及交接边界

- Git六项继续未执行；D22-01 medium/defer/open，固定0006_probe重号、真实检出/原库启动/未来迁移门禁未放行，接受不自动豁免。
- O26-01 open/root-cause-unknown，旧间歇身份核实失败的可用性风险与context网络/HTTP/解析、request_id及生命周期取证继续。
- 正式降级/交接、真实角色/归属周期、E1-R4余段、完整F7及最终全系统FR/NFR仍按3.2/3.3等原范围接续；本次只接受任命段，未开始3.2。
- R1—R3保持in-progress；本轮确有窗口/编号澄清和补查，不编造零重复、效果或满意度。
- 实验A按原安排观察至北京时间2026-12-07 19:56:03，不提前结算，不更改X/Y或补缺测工时。
- 只用虚构隔离环境；个人库/个人凭据、真实邮件、AutoDL和现实管理员均未操作，不声称全系统、教师门禁或外部价值验收。

史诗状态、回顾和冲刺收尾状态保持，不自动关闭；3.2/3.3仍backlog。没有暂存、提交或推送Git，没有修改项目规则。后续新任务从根AGENTS.md入口完整加载规则，接续本收口及原正式契约；接受3.1不自动授权下一故事。
