# 架构顺序检查报告

2026-11-21（Asia/Shanghai）。架构文档可用于后续故事拆分和开发准备；没有剩余需用户选定的核心路线或未处理的上游范围冲突。**这表示文档定稿，不表示应用已实现、依赖已运行或业务验收通过。**

主文为[ARCHITECTURE-SPINE.md](ARCHITECTURE-SPINE.md)，配套[技术契约](technical-contract.md)、[测试方案](verification-plan.md)、[运行约定](local-runbook.md)。依据最新PRD、正式UX及D-067—D-086；D-080已明确授权定向修改上游，其余原批准历史保留。

## 检查方式及调整

遵用户“顺序工作、不启用子agent”要求，将技能默认的子agent提炼、逐输入核对、量规与两项配置评审改为同一助手顺序执行；因此**不宣称独立评审**。先确定性lint，逐输入核对，再量规、技术现实性、数据与状态分歧，最后结构/文字。明确缺陷在交付前已修正，不把能自行修正的问题留给用户批准。

| 检查 | 结果与证据 |
| --- | --- |
| 机械底线 | [lint-spine.json](lint-spine.json)为ok，未填模板、AD编号、Binds/Prevents/Rule和版本字段0发现 |
| 来源与需求 | [reconcile-inputs.md](reconcile-inputs.md)：15FR、32BR、2NFR及12页/7流程均有落点，后续决定覆盖早期候选 |
| 架构量规 | [review-rubric](reviews/review-rubric.md)：职责、数据、权限、状态、环境和Deferred有定义 |
| 技术资料 | [review-reality](reviews/review-reality.md)：官方资料/登记及本机观察有据，未把声明兼容当实测 |
| 分歧检查 | [review-consistency](reviews/review-consistency.md)：已补密码重置/登录竞争、flow归属、错误计数、SMTP晚回调、SPA错误及head初始化等边界 |
| 文稿 | [editorial-review](reviews/editorial-review.md)：按用户所需保留完整ADR理由，主文与契约分工明确 |
| SQLite机制 | [sqlite-mechanism-check.json](sqlite-mechanism-check.json)：临时文件/独立连接基础约束和事务通过；首次连接关闭导致的清理失败修正并重跑，非FR/NFR验收 |

## 已修正与保留限制

已修正：注册临时flow账号可选的图关系；唯一head不能只靠主键声称至少一名；重置期间旧密码验过后不能签发新版本登录；写事务不能隐式提前提交；错误码计数不能回滚；新旧码偶然相同及过期回调；SMTP接受后QUIT失败不能误判failed；旧请求不得结束新记录；前端失权后丢弃旧响应；Python连接需显式关闭；运行布局和应用非发布包模式；最新工时背景。

无剩余文档阻塞项。保留真实依赖：QQ发件账号的开启/授权/额度/TLS与实际收信；管理员参与和核对依据；初始主管理员人选；Python3.14与所列运行包的完整安装、应用启动及前端构建；Windows Edge实际验收和全部FR/NFR测试；其他成员价值/持续更新反馈。各项在主文Deferred指定负责人和重访条件，不当作现在已通过。

七条ADR都有问题、备选、选择/Rule、未采用及理由、Binds/Prevents、影响与验证；普通选项不同于助手建议不自动记作否决。D-082准确记用户密码实质修改和异步澄清；D-086保留三周多且不确定，不把两周估算作固定截止。

最终结构、链接、编号及旧文档边界的可重复检查记录见[document-checks.json](document-checks.json)。本次没有业务源码、正式故事、真实SMTP发信、AutoDL操作、子agent或Git暂存/提交/推送。
