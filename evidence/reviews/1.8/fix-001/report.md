# S18-REVIEW-001修复报告：公共pytest配置隔离

**既有P2测试隔离问题已开发修复，待原评审聊天独立复验。** 不自行将问题关闭；[首轮报告](../round-01/report.md)和[findings](../round-01/findings.json)的defer/open及有保留结论保持原字节。故事仍review/in-review，人工0/12、accepted_at空、累计已验收42点，真实QQ验证待安排。

## 实际根因及修复边界

实际问题编号为S18-REVIEW-001。`test_restart_preserves_identity_and_consumption`和`test_startup_refuses_bad_hash`对`create_app`传入bootstrap模式、临时数据库及测试密钥，却没有隔离`app.config.PROJECT_ROOT`。`load_config`先读取该根的instance/config.toml，再合并环境及覆盖值，因而既有测试会保留未覆盖的邮件设置。test模式工厂的强隔离不能替代这些正常模式工厂的隔离。

本次只改变两个测试源码文件：

- `backend/tests/conftest.py`：收集测试模块前清理SMTP_*及应用模式、数据库、签名/验证码密钥、Cookie和DB超时环境，切到临时空配置根；每用例autouse再次清理并绑定各自空配置根。app fixture明确依赖该公共前置，直接调用create_app的测试也被覆盖，不要求调用者加wrapper。
- 同一公共前置内置审计：在open/os.open前拒绝项目instance（含backend/instance兜底）和个人.env文件；在sqlite3.connect前拒绝个人库直连或file URI；在SMTP构造、SMTP连接及socket连接前拒绝真实网络。记录只含事件类别，不记录凭据、请求内容或网络参数。邮件协议单元测试仍能明确注入原有FakeSMTP，均已回归。
- `backend/tests/test_test_isolation.py`：新增三项父用例，分别以普通全量发现、单文件及故意越界方式启动子进程。子进程副本只复制应用/迁移/必要测试源码，新建明确虚构配置及不可打开的数据库哨兵，并注入虚构污染环境。观察器只观察，不修改应用配置根或清理环境；它不能替公共前置完成隔离。子进程中的all为78项、single为1项、guards为8项，不把子进程数量重复累加到390项父套件总数。

没有修改产品配置加载器、换邮箱/注册业务、前端、迁移、锁或依赖。正常应用仍按批准顺序加载本机配置；本次保护只随pytest公共前置生效。进程内审计也拒绝未来测试误连真实网络，未来真实浏览器/网络运行仍用独立隔离运行脚本，真实QQ不从pytest执行。

## 真实复现、失败及重测

| 阶段 | 实际结果 | 证据 |
| --- | --- | --- |
| 原评审初次全量 | 387通过，但有实际隐式配置读取事件，不能作为无保留隔离证明 | [首轮原日志](../round-01/backend-all-01.log)及[原报告](../round-01/report.md) |
| 原评审受保护重跑 | wrapper下387通过；只证明该次受保护执行，不是永久修复 | [原安全日志](../round-01/backend-all-02-isolated.log)、[原隔离结果](../round-01/isolation-02.json) |
| 本次最初虚构反例 | 2项失败，暴露继承SMTP环境；当时虚构配置误放backend/instance，没有证明正确文件根读取，保留并明确此限制 | [red-01.log](runs/red-01.log) |
| 本次旧前置正确根复现 | 在全新临时源码副本写入instance/config.toml，使用Git真实基线的旧conftest；观察3次虚构配置打开、个人库0、网络0，子套件77通过/1失败，按预期红灯 | [red-fictional-correct-root-02.log](runs/red-fictional-correct-root-02.log) |
| 首轮针对性修复验证 | 20项通过：两项新普通入口回归、两个原触发测试、16项SMTP协议分支；当时尚有可选隔离CLI参数 | [green-targeted-01.log](runs/green-targeted-01.log) |
| 增加防护反例 | 3项父用例通过；包含8项子进程越界保护验证 | [green-regression-02.log](runs/green-regression-02.log)，早期虚构根限制同上 |
| 工具参数失配 | 不指定测试路径时嵌套conftest尚未注册可选--isolation-report，pytest参数解析退出4，没有执行业务测试 | [backend-all-01.log](runs/backend-all-01.log) |
| 去除额外选项的普通全量 | 390通过/无skip，内置隔离摘要越界尝试空；不需要wrapper或新参数 | [backend-all-02.log](runs/backend-all-02.log) |
| 正确虚构根最终针对性验证 | 普通发现及单文件的配置打开/个人库连接/网络尝试均0；哨兵字节保持；8项防护反例在产生副作用前拒绝 | [green-regression-03.log](runs/green-regression-03.log) |
| 最终代码普通全量 | 390通过/无skip，隔离摘要越界尝试空；包括全部原387项及新增3项 | [backend-all-03.log](runs/backend-all-03.log) |
| 首次修复补丁重放 | Windows文本写出为CRLF，git apply --whitespace=error拒绝；原补丁和失败保留 | [旧派生补丁](fix-only-attempt-01.patch)、[原重放失败](runs/patch-replay-01.log) |
| 诊断与补丁重测 | 首次诊断默认GBK解码失败；改用字节捕获/UTF-8解码，LF原字节补丁实际重放成功，逐份匹配两份测试源码 | [诊断失败记录](runs/patch-diagnostic-tool-01.log)、[重放通过](runs/patch-replay-02.log) |

最终命令就是`uv run --frozen python -m pytest -v -s`，不使用评审临时wrapper或额外保护参数。公共前置自动输出`TEST_ISOLATION`汇总。最初增加的可选参数因默认发现时不加载嵌套conftest而不可用，已删除，改为普通终端汇总；原失败日志不覆盖。

防护反例的观察器字段沿`config_reads`/`personal_database_connections`命名，但记录时点在审计钩子拒绝之前，表示**故意的访问尝试**，不表示文件内容已读或数据库已连接。3次文件、2次数据库和1次socket尝试全部在虚构子副本内；SMTP/SMTP_SSL构造由公共替身提前拒绝，未产生网络事件。8项均要求得到公共防护的“测试…”拒绝异常，若只有外部观察器拦住则用例失败。

本次没有再次读取真实个人配置、数据库或既有凭据，也没有为确认过去是否含凭据而回查内容。原开发全量也经过这两个既有正常模式入口，因此原开发报告中“未读取个人配置/既有凭据”的无保留表述不能作为可靠结论；保留原文和原指纹，在当前材料作此更正。既有测试显式使用临时数据库，原评审记录真实发信0；本次真实发信亦0。

## 差异、证据保护及复验

真实HEAD/main保持`823de9ab3ca313d9bbb418d137f168154676326a`，Git索引无暂存，无提交或推送。修复前快照见[preflight.json](preflight.json)，记录原round-01与delivery-01共47份文件的原字节摘要；修复后逐项复核一致。

- [仅本次修复补丁](fix-only.patch)：两份测试源码，按真实基线旧conftest及新增测试生成，已在临时目录重放；没有产品文件差异。
- [最新完整故事源码差异](delivery-01/source.patch)、[完整文件清单](delivery-01/files.txt)、[当前指纹](delivery-01/manifest.json)：覆盖真实基线以来全部新增/修改，原交付补丁不覆盖；不复制旧证据内容、不建ZIP或递归大封存。
- [最终核对](final-checks.json)：原评审/送审材料保持、产品源码及保护文件保持、原生review、人工0项、42点、索引未变；这些机械检查不替代独立复验。
- [给原评审聊天的请求](recheck-request.md)：请原评审确认S18-REVIEW-001是否可关闭，不在开发聊天冒称独立关闭或首轮无保留通过。

本轮未改前端/产品源码，未机械重复前端构建或Edge全流程；本轮完整后端已覆盖邮箱/验证码/真实撤销/权限/并发/回滚和SMTP全部既有测试。原两模式Edge及前端180项保留为原时点证据，不写成本轮重跑。

真实QQ收信、A本人12项检查及最终接受仍待执行；1.7/2.1冻结，其他故事不开工，不结束冲刺。个人有效分钟/等待/准确会话ID等缺测留空；本次是同一问题修复，不按红绿测试轮次重复增加PC事件或done后返工。
