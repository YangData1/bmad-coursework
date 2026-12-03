# 新聊天独立评审请求：故事2.6

使用项目目录`D:\UserData\Documents\ChatGPT\软件工程项目`中的**新空白聊天**。本开发聊天参与规格、实现、测试和自检，不能冒称独立评审；新聊天只顺序评审并记录，不参与修复、不启动子agent、不暂存/提交/推送。普通故事只用当前目录，无实验A X/Y目录切换。

把下面整段复制到新聊天。完成后回到**本故事2.6原开发聊天**，提供评审报告路径及结论；若需修复，由本聊天处理并交回未参与修复的原评审聊天独立复验。未获明确委托，不开始人工验收或2.7。

```text
请使用已安装的 bmad-code-review，独立评审故事2.6“修正原服务器名称或识别说明并保留登记关联”。中文，每批最多三个问题，顺序执行，不启动子agent；如技能默认并行，以本请求为准。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md及_bmad-output/project-context.md，按来源读取epics.md正式故事2.6、相关PRD/技术/UX契约。历史proposal不替代正式主文，旧阶段冻结/数字以当前接受证据核对。

规格：_bmad-output/implementation-artifacts/spec-2-6-correct-server-details.md
开发报告/逐AC：evidence/acceptance/2.6/report.md
启动/依赖/计划：evidence/acceptance/2.6/start-and-plan.md
失败历史：evidence/acceptance/2.6/failure-history.json
任务/矩阵审计：evidence/acceptance/2.6/verification-audit.json
交付：evidence/acceptance/2.6/delivery/manifest.json、source.patch、documents.patch、evidence-manifest.json

唯一真实基线与HEAD：4770e726599a96be39b43f61b5913d10b08fc8db
分支main；本故事为未提交工作区，不能只看HEAD或只看git diff忽略新增文件。请验证基线存在，读取完整源码差异与全部新增全文，复核当前原字节指纹及构建，不把源差异的LF形式当磁盘原字节；不操作索引重建差异。

起始唯一已有未跟踪目录evidence/reviews/2.4/round-01/empty-npm-config/cache/是已确认保留排除的npm缓存，无需再问。其他差异分别核对本故事规格/源码/测试/脚本/证据/状态，不混入旧故事材料。

重点：正式13AC及PC规则；锁内当前管理权/CSRF/字段白名单；原server_id/enabled和全部登记整行保持；名称规范/同项原名/另一项重名；expected_version先验、两旧页与真实窗口focus保留旧版草稿但不自动套新版；同文件独立请求/连接及第三连接的改名/新增、本人创建/更新/结束两种次序；故障回滚/BUSY；未知先按原ID核对且不能反推历史；旧PATCH/GET持续悬挂时新目标可操作，旧成功/失败/finally不污染新目标、不解除新busy；实际两模式Edge/重启、长文键盘与身份/资料联动。

全部只用新虚构隔离库/MockSMTP，不能读取个人配置凭据、操作个人数据库、真实发信或操作AutoDL。后端普通pytest已由conftest隔离；复测使用已有.venv，npm用空用户/全局配置及独立缓存。命令与原输出见报告/command.json，保留新评审轮输出，不覆盖开发失败/修复历史。

原Git检出模块6项内部会git add/checkout-index，本任务继续明确排除；D22-01仍medium/defer/open，固定0006_probe重号未修。索引/保护文件一致不是该六项通过，不自行修复或关闭。

真实停用/启用/server_disabled业务链及角色任免/降级/交接尚未交付，fixture只证明合法旧状态保持/权限校验，不计后续故事通过。E1-R1/R2/R3接续当前已具备分支，E1-R4及全系统NFR/完整恢复仍后续。实验A观察至北京时间2026-12-07 19:56:03，不提前结算。已接受14条102点保持，规格in-review/原生review，不标done，不代填人工结果。

请先保存独立报告、逐项有证据的发现和影响/复现路径，不修改业务代码。没有问题如实写，不凑数量。结论及新证据存evidence/reviews/2.6/round-01/；本聊天不接替原开发聊天修复，也不开始2.7。完成后给出报告路径供A带回原开发聊天。
```

此文件仅准备准确交接，不表示评审已经执行或通过。人工指南另见`manual-check-guide.md`，实际记录空白见`manual-acceptance.md`。
