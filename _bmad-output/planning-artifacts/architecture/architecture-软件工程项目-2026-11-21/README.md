# 架构设计交付

2026-11-21，跨课题组服务器资源使用登记与协调系统。采用Vue3＋Flask分层单体＋sqlite3/SQLite，当前Windows本机、北京时间及Edge验收；QQ SMTP请求内发送，不占写事务。文档定稿，应用及真实验收待验证。

| 材料 | 用途 |
| --- | --- |
| [ARCHITECTURE-SPINE.md](ARCHITECTURE-SPINE.md) | 架构主文、职责、七条实质ADR、技术种子、覆盖及待验证依赖 |
| [technical-contract.md](technical-contract.md) | 数据对象/约束、输入、会话权限、管理和登记事务、验证码及接口 |
| [verification-plan.md](verification-plan.md) | FR/UX测试矩阵、NFR-1零泄露、NFR-2三十轮独立连接及异常验证 |
| [local-runbook.md](local-runbook.md) | 后续应交付的环境/锁、配置、初始化、唯一head、开发/演示及备份恢复合同；当前不是可运行应用说明 |
| [validation-report.md](validation-report.md) | 顺序检查、修正和证据限制，非独立评审/业务测试通过 |
| [input-audit.md](input-audit.md)、[reconcile-inputs.md](reconcile-inputs.md) | 实际目录/技能入口、权威输入及需求去向 |
| [.memlog.md](.memlog.md)、[根人工记录](../../../../decision-log.md) | 真实选择、实质修改、理由及过程；round-01至round-09保留逐轮候选 |

建议人工重点看：AD-4资格/角色/登录分开；AD-5更新检查版本但结束仍可随后生效；AD-6唯一head与首次引导；AD-7验证码/邮件失败；密码8—128、非纯数字、仅区分大小写；NFR-2三类各十轮；运行命令尚待业务实现。

D-080授权的[验证码重发修订](../../prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-verification-resend.md)已同步PRD/UX，其他已批准功能保留。本次没有正式拆故事、写完整系统、发信、操作AutoDL或提交推送Git。后续可把本架构作为规格伴随文档，再正式拆史诗/故事；不要仅凭七ADR、十二页或十五FR宣称课程故事数量达标。
