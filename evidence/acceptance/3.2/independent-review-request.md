# 故事3.2新聊天独立评审请求

在**同一项目目录的新空白聊天**执行。该聊天必须未参与本故事开发/修复；无需复制项目或切换实验X/Y目录。此文件是交接请求，不是已开始或通过的评审。

目标目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。
完成后回**本故事原开发聊天**，转贴实际报告路径、结论和问题编号；需要修复仍在原开发聊天处理，再回原评审聊天独立复验，不由开发聊天自行关闭问题。

下面整段可直接转贴：

```text
请使用已安装的bmad-code-review，独立评审故事3.2“降级管理员并立即收回管理权，保留成员能力”。中文、顺序工作，每批最多三个问题，不启动子agent，不自动修复、不暂存提交推送Git、不标done或代填人工验收，不开始3.3。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md和_bmad-output/project-context.md，再按来源读取正式epics故事3.2全部17项AC、D-112及相关PRD/技术/UX契约。读取完整实施规格_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md、第二轮计划及R1—R3，并接续3.1独立关闭的R31-01焦点保护。

本故事真实基线完整HEAD为323820e704002d5b372215d0295cd0c61606a21c，main，标题feat: appoint active members as administrators。所有3.2变更是该基线上的未提交工作区；请自行核对当前HEAD/分支/状态/索引和完整差异，不能仅看开发摘要。

交付入口：evidence/acceptance/3.2/report.md、delivery/manifest.json、delivery/source.patch、delivery/documents.patch、delivery/evidence-manifest.json、before-state.json、spec-approval.json、failure-history.json、matrix-audit.json和verification-summary.json。新增源码全文在source.patch，原字节大小/SHA-256在manifest；确认差异覆盖当前工作区全部新增与修改源码。只读取本故事新证据，不将旧故事结果复制为本轮结论。

重点独立核验：锁后当前操作者/目标/唯一head及D-112两序号快照；降级仅角色与demotion_seq共同保存；原Cookie管理拒绝但active成员/本人能力仍可用；P01所展示提醒快照签名绑定/旧ack不吞新事件、重新任命不误报member、撤销及改密正确分支；真实3.1任命再正式降级、多周期/等待失权、七类管理写入及本人三类写入两序、三类登记/身份维护/重申/失败回滚；悬挂/晚成功与失败、切目标/结果不明核对、真实DOM焦点在新核实或后续用户活动后不被旧响应抢走。不得以SQL角色fixture替代正式任免联动。

适用自动测试、两模式稳定Edge/各自重启及受影响回归请按风险独立执行；使用新的标签和输出目录保留历史。scripts/run_administration_demotion_check.py是开发日志入口，独立证据另写evidence/reviews/3.2/round-01，不覆盖开发或旧故事证据。区分实际执行、仅收集、重跑子集和去重覆盖，不累加成虚假全量。

只使用明确虚构隔离库/MockSMTP，不读取个人库、个人配置或凭据，不真实发信或操作AutoDL。backend/tests/test_git_checkout.py原六项继续不执行，其内部有git add/checkout-index，受本任务禁止；D22-01 medium/defer/open和O26-01 open/root-cause-unknown继续披露，不因测试通过销项。以下既有本地项保持并排除：evidence/acceptance/2.7/backend-target-01.log，以及evidence/reviews/2.4/round-01、2.6/round-01、2.6/round-02下empty-npm-config/cache/。其他变动单列。

故事当前应为review/in-review，独立评审/本人接受尚空，累计接受18条136点、3.2/3.3余26点；不关闭史诗/冲刺。R1—R3、Git六项/D22-01、O26-01、真实交接/E1-R4余段和最终全系统义务保留。实验A观察至2026-12-07T19:56:03+08:00，不提前结算。

先保存真实评审报告及问题清单，再给结论和复验建议；不要求凑缺陷数，同一开发聊天的自检不算独立评审。报告中给出实际来源、完整差异/指纹核对、命令与版本/结果、未执行及影响；保留所有失败。完成后让我回原开发聊天接续。
```

本人指南位于`manual-check-guide.md`；独立评审后由原开发聊天先核对版本/构建与全新前置，再一次发最多三项。当前机器准备不能代替本人反馈或接受。
