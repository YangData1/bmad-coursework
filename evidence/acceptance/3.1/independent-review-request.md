# 故事3.1新聊天独立评审请求

在Codex选择项目目录`D:\UserData\Documents\ChatGPT\软件工程项目`，创建一个新空白聊天。当前开发聊天保留，用于评审后修复或人工验收；不复用本聊天自检充当独立评审，不启动子agent，不开始3.2。无需切换实验A的X/Y目录。

把以下请求完整发送到该新聊天：

```text
请对故事3.1“任命有效成员为管理员并分担管理工作”做新聊天独立首轮代码评审。中文，每批最多三个问题，顺序执行，不启动子agent；只评审，不自行修复、不代填人工、不标done、不关闭史诗/冲刺、不开始3.2，不暂存/提交/推送Git。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目。
先完整读取AGENTS.md、_bmad-output/project-context.md；再读正式epics故事3.1全部15项AC、D-112细化、相关PRD/技术/UX/验证契约，及第二轮计划/R1—R3。不要把历史规划中的未实施/旧点数当当前状态。

真实基线/HEAD：158e915b3b7ca58f1384b9f9aef3e52a13867cf2，main；标题feat: re-enable original server without restoring old registrations。实际改动在未提交工作区。
入口：_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md；evidence/acceptance/3.1/report.md、failure-history.md；delivery/source.patch、documents.patch、manifest.json、evidence-manifest.json。核对完整源码差异含全部新增全文，核实磁盘原字节指纹和冻结规格，而非只读开发报告或HEAD。

特别检查：当前head授权、写锁后当前操作者/目标资格/管理身份、D-112 revocation_seq/demotion_seq/head版本快照；任命仅改management_role且原身份/资格/资料/凭据/登记/head全保持；重复409不虚报新成功；真实撤销两序、真实改密与取锁竞争、角色/归属旧快照、并发及完整回滚。真实降级/交接的隔离前置不算3.2/3.3交付。

核对真正P12任命后目标沿原会话取得管理能力，实际审核/资料/普通资格维护/服务器联动，仍只维护本人登记；NFR-1真实共享数据及正向对照。检查旧页/在途/切目标/旧member响应不倒退、未知原ID核对、悬挂写/GET恢复、焦点保护与不自动重放。特别复核runtime-01停滞原因、真实createAuth修复及最终两模式Edge/重启。

开发记录：后端当时适用全套932通过，之后补充两项真实改密取锁竞争和一项真实新admin联动；最终收集935，去重全覆盖，不声称最后再跑全套935。分层收整后全部3.1+bootstrap90项通过；前端最终540通过/build-02通过；runtime-04是最终两模式Edge及各自重启。按影响选择必要复验，保留新日志及失败，不机械重复无关检查。只使用明确虚构隔离库/MockSMTP，不操作个人库/个人配置/既有凭据、不发真实邮件或操作AutoDL。

现有本地排除项保留且不纳入交付，无需再问：evidence/acceptance/2.7/backend-target-01.log；evidence/reviews/2.4/round-01/empty-npm-config/cache/；evidence/reviews/2.6/round-01/empty-npm-config/cache/；evidence/reviews/2.6/round-02/empty-npm-config/cache/。其他变动须说明。

Git原六项含临时仓库git add/checkout-index，按本任务禁止暂存继续不执行；D22-01固定0006_probe重号仍medium/defer/open，指纹不代替该检查。O26-01仍root-cause-unknown；未来正式降级/交接/E1-R4/最终全系统义务保持。实验A观察至北京时间2026-12-07 19:56:03，不提前结算。

输出真实可复核问题、严重性/定位/证据/影响；没有问题就如实说明，不为凑数编造。结论单独给通过、通过有保留或需修改，明确未执行/排除及风险。保存新evidence/reviews/3.1/round-01材料，不覆盖开发失败或独立历史；人工0/15、接受空、review/in-review保持，累计仍17条128点。完成后给可直接转贴回原开发聊天的摘要和报告路径。
```

评审结束后回当前已有开发聊天，转贴结论/问题及报告路径。需要修复时仍由本开发聊天处理，之后回原评审聊天复验；通过后再开展本人检查。开发自检未运行bmad-build内置子agent评审层，遵照用户及项目的独立新聊天方式，不把跳过层称通过。
