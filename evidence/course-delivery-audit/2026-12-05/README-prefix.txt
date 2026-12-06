# 跨课题组服务器资源使用登记与协调系统

## 当前交付状态（2026-12-05）

代码基线为 `5f9d499403d66078275ed6ca05dff640e671a13b`，main，标题 `test: validate system delivery and document O26 risk`。20条故事162点全部正式接受；D-223已确认第二轮结束、三史诗及回顾done，三个回顾结论均为accepted-with-open-items；R1—R3效果已复核并done。本轮新增收尾与课程材料仍在未提交工作区。

O26保持 **open/root-cause-unknown**；D-222仅接受当前课程版本剩余风险，不等于修复、生产适用或全系统无保留通过。D22已独立closed/verified。实验A至 **2026-12-07 19:56:03北京时间**继续观察，不提前结算；10分钟演示视频尚未录制。当前不宣布课程交付全部完成。

| 当前入口 | 用途 |
| --- | --- |
| [课程要求核对](evidence/course-delivery-audit/2026-12-05/requirements-checklist.md) | 教师原页、用户例外、证据与缺口 |
| [课程总回顾](retrospective.md) | 两轮结果、个人反馈、度量及实验A阶段结论 |
| [第二轮正式收口](evidence/sprints/sprint-2/closeout.md) | D-223及三史诗accepted-with-open-items依据 |
| [系统验证矩阵](evidence/system-verification/2026-12-05-02/system-verification-matrix.md) | FR/NFR/跨故事与同版本证据复用 |
| [实际冷复现记录](evidence/system-verification/2026-12-05-02/README.md) | 完整检出、锁安装、空库引导、两模式/重启及恢复的真实执行 |
| [已知限制](KNOWN-LIMITATIONS.md) | O26影响、不确定范围及有证恢复办法 |
| [五项人工修改导航](evidence/course-delivery-audit/2026-12-05/human-change-navigation.md) | 五字段核对、具体缺口、关键摘录与本机原件位置；详证另链审计 |
| [10分钟录屏提纲](evidence/course-delivery-audit/2026-12-05/recording-guide.md) | 待本人录制的内容顺序，不是已录视频 |

## 单人职责与AI使用声明

本项目由A单人承担真实需求提供、范围与取舍决定、人工操作验收、课程材料核实和最终交付责任；不编造多人分工。AI协助需求/架构/UX/故事拟稿、代码与测试、证据整理和操作指导。技术评审使用新的未参与开发/修复聊天按实际参与关系记录；仍由AI完成，不称为另一位真人。AI自检不替代A操作、教师验收或现实用户效果。

A本次对除已证实验A工具/模型外是否使用其他工具回答“只使用了这一个”，按本人声明记录为 **Codex / 6.1sol**。四段已核实的规划原会话turn_context模型均为`gpt-6.1-sol`；实验A界面6.1sol、High、Full access由A当时核实，不外推所有会话设置。工具版本字段可核实为Codex Desktop会话CLI `0.169.1`与`0.171.0-alpha.13`；这是运行时字段，不冒充桌面UI版本；未核实的宿主/UI精确版本不猜测。BMAD版本记录为6.12.1，见本README历史环境部分。AI参与范围不因只用一个工具而缩小。[关键会话原文摘录及指纹](evidence/course-delivery-audit/2026-12-05/conversation-evidence/index.json)保留原AI建议、本人回复与消歧，非完整会话导出。

## 当前运行与复现说明

已验证环境种子为Windows、Python3.14.5、uv0.13.9、Node24.16.0/npm11.13.0和Edge；依赖以`uv.lock`与`frontend/package-lock.json`为准。实际冷复现用全新`.venv`/`node_modules`，执行`uv --no-config sync --frozen --group dev`、`npm.cmd --prefix frontend ci`、`npm.cmd --prefix frontend run build`，逐字节核对构建；完整命令和退出码在上述冷复现目录的`*-command.json`。历史复现当时是bb6ef6a加已评审D22补丁，当前5f9d499已收录对应代码，不能将旧证据改称本次新跑。

**当前迁移为0001—0008**（最后为`0008_usage_registrations.sql`）；不沿用下文历史“0001—0005、0006_probe为下一版本”的说明。D22真实检出测试已独立修正/关闭，原失败保留。Windows长路径曾真实失败，重试仅对单次Git命令使用`core.longpaths=true`，不更改全局配置。

评审用新隔离副本与虚构数据：先装锁、构建，再`configure-local`/`init-db`，完成虚构注册/申请与指定初始head的CLI引导后，方可用`backend/manage.py serve --mode demo`；开发模式需配合Vite代理。没有默认管理员，空库无head时正常启动预期拒绝。未配SMTP不能假装网页已收码；现有冷复现通过隔离MockSMTP和真实业务API准备虚构账号，未发送真实邮件。对应工具有本轮专用目录保护，**不能把本机历史路径脚本直接当成任意评审机器一键入口**。

目前README补齐当前入口、单人分工及AI声明；评审机器的可携带虚构演示准备步骤仍需整理/核实，故不标“教师机器复现已通过”。现有本人虚构环境操作指南是版本特定历史证据，不要求重做20条验收。任何个人库迁移、真实凭据或真实发信继续需要单独明确任务，本轮未执行。

## 历史记录（以下保留原文及原时点）

下方旧“当前”、旧基线、旧待验收/未关闭及旧运行步骤属于各阶段历史；现状以上方入口及接受记录为准。旧失败/修复/复验不覆盖，不能把本段前的当前状态倒写回旧证据。

