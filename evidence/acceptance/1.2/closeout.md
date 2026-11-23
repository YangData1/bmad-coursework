# 故事1.2最终收口

**A已明确回复“接受故事1.2”，执行规格和原生故事状态同步done，按已批准计5点。** 1.1/1.2累计已接受18点，另18条故事仍backlog，史诗1继续in-progress；不是冲刺结束或范围修订。接受后首次落盘观测为2026-11-23T13:24:09.410830+08:00（非个人点击/消息发送精确时刻），见[接受原话及汇总指纹](acceptance-decision.json)、D-139及[接受前11项AC/DOD汇总](final-acceptance-summary.md)。

## 实际结果与证据

邮箱或唯一系统登录名配合同一密码登录同一稳定账号，P05显示本人当前摘要，显式退出回P01。沿原输入规范、邮箱IDNA及原值scrypt，签名会话/CSRF/当前授权白名单，锁外哈希和锁内hash/version复核；页面先核实身份、清除旧内容/废弃旧响应、结果不明先核对、不重放密码POST。

| 范围 | 实际结果及证据 |
| --- | --- |
| [首轮](../../reviews/1.2/round-01/report.md)→[修复](../../reviews/1.2/fix-001/report.md)→[独立复验](../../reviews/1.2/round-02/report.md) | 首轮P2/P3各1项需修改；修复后round-02通过，[关闭原两项](../../reviews/1.2/round-02/finding-resolution.json)。原失败、工具中止/核对问题、修复前35/10及修复后45/0均保留，不回改首轮。 |
| 自动请求/状态及运行 | 最新独立复验179后端/45前端、构建、Waitress/Vite及原注册回归通过，0跳过。原IDNA、CSRF/Cookie/版本/受控竞争、退出和独立会话保持；当前源码与该复验一致，未为收口重复已通过测试。 |
| 修复后精确时序 | Waitress/Vite各5场景：POST之后context在途才挂起、结果不明核对在途、补读失败/再次挂起；新GET核实、POST一次，失败可键盘核对、无需刷新恢复。属于明确模拟时序/故障的真实Edge/HTTP/Cookie自动技术证据，不是A手工控制该时序。 |
| [A本人分批操作](manual-acceptance.md) | 九项分别确认符合：输入/错密、双入口/本人/无资格、键盘、退出/旧页、普通切回、独立窗口、长邮箱/窗口、受控失败/恢复及准确首页。实际Edge158.0.4370.33正式64位。逐项原话在manual-results；未提供的逐值视口测量、恢复按钮具体点击和个人时间不补造。 |

全部登录检查采用8012临时库/MockSMTP的虚构none/member账号，无真实发信/个人库操作。1.1已接受的真实QQ/注册不重做。登录不授资格或管理权，无head仍显式bootstrap；正常模式head保护保持。无新业务表/迁移/依赖，0001/0002及SQL LF属性不改。

## 状态和度量

DOD-01当前适用AC有实际证据；DOD-02两项独立复验关闭；DOD-04 A完成分批检查并阅读最终汇总后明确接受。故事/原生done、README、当前冲刺/准备跟踪、过程度量及决策接受同步。旧报告中的review/未接受、accepted_at空缺均是当时时点，原样保留，由本收口及acceptance-decision接续。

不同故事聊天仍2个：同一开发/修复/人工引导聊天、同一首轮/复验聊天。首轮仍需修改；累计PC事件对2为同一P2关联PC-08/13，ADR0，不与两个普通缺陷相加。个人有效投入、等待分钟、精确消息数和done后返工观察缺测保持空，不按点数或墙钟推算。

## 准确Git交付

HEAD和故事基线仍为`ff10927b0a1a5063864b91fe88a4106eacad82e3`。本故事实现/修复/收口均尚未暂存、提交或推送。

- [commit-paths.txt](commit-paths.txt)：本次准确逐文件提交路径，包含未跟踪的新源码/测试/工具及开发、两轮评审、失败/修复/本人验收/接受等原始证据。
- [git-delivery.md](git-delivery.md)：清单使用方法、排除边界及实际校验，不执行Git写入。
- [accepted-delivery-manifest.json](accepted-delivery-manifest.json)及[accepted-delivery-checks.json](accepted-delivery-checks.json)：最终文件原字节指纹、原历史完整性、状态/计分及清单核对，明确自哈希边界。
- [原完整故事差异](../../reviews/1.2/fix-001/delivery-02/complete.patch)、fix-only.patch和各轮manifest继续保留其时点；收口后的当前Git输入以本次清单/指纹为准，不用旧差异冒充包含最新接受文档。

原完整差异202,088,703字节和快照ZIP318,246,639字节超过GitHub单文件100MiB。**两份本机原件均保持原字节，不删除不覆盖**；对应可还原gzip分片入Git，原件精确路径加入.gitignore。见[large-artifacts.json](large-artifacts.json)、D-140及校验/另路径实际还原日志。所有原报告、失败/修复/复验/本人原话等证据仍直接纳入；本次只是两份派生大文件的无损交付表示，不更换架构/依赖，不记产品返工。

## 启动与后续义务

已有本机配置时，从项目根按[README](../../../README.md)启动，先停止旧服务，再串行检查迁移和构建：

```powershell
uv run python backend/manage.py init-db
npm.cmd --prefix frontend run build
uv run python backend/manage.py serve --mode bootstrap
```

打开[本机登录页](http://127.0.0.1:8000/login)，个人密码只在本机输入。隔离工具及公开虚构测试账号仍按原[指南](manual-check-guide.md)使用，不触碰个人库/真实邮件，无需重复验收。

完整NFR-1、E1-R1—R4、1.6撤销/1.8换邮箱/1.9真实找回与登录竞争、3.x真实角色/归属及D-056完整提醒仍随原故事接续；NFR-2不适用1.2。T-02未实施，1.7/2.1冻结。课程老师最终验收、外部用户价值及全系统恢复未由本次接受推定。

本轮完成当前故事收口后停止；不开始1.3，不自动提交或推送。
