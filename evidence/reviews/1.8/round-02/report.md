# 故事1.8独立复验：S18-REVIEW-001

**独立复验通过，S18-REVIEW-001关闭；未发现本次修复引入的新问题。** 当前普通pytest入口已自动隔离配置与环境，无需首轮评审wrapper。结论限定于本次已核对源码和实际执行范围，不表示故事人工验收或真实QQ收信完成。

本轮在原独立评审聊天顺序执行，无子agent。首轮有保留结论、首次隐式配置读取事件、387项受保护重跑及原始材料均保持原字节；当前关闭状态另存于[finding-resolution.json](finding-resolution.json)，不回写首轮findings.json的历史open/defer。

## 范围与指纹

先完整读取根AGENTS.md、项目规则主文、fix-001/recheck-request.md，再核对修复报告、完整差异／新增文件、修前指纹及最终核对；重读正式故事1.8全文、实施规格、verification-plan、相关运行配置契约和当前状态。适用PC-15/16及测试隔离约束，其他故事／未来联动边界不变。

[scope-check.json](scope-check.json)记录实际核对：

- HEAD／真实基线均为 `823de9ab3ca313d9bbb418d137f168154676326a`，main，项目索引无暂存。
- 301个交付文件、12个保护文件、2个派生文件和47份原评审／原交付材料的大小、SHA-256均匹配；最新清单与实际工作区一致，包含新增测试源码。
- 完整故事补丁23个源码文件，1761行新增／60行删除，122932字节，SHA-256 `fe12d350966152af38021100984c72f7f57af2c851c8a7d9a5c2b14a56a344c9`；从真实基线在新临时目录重放后逐份匹配。
- fix-only.patch为两份测试源码，10993字节，SHA-256 `36cca0e3169d5e3574824fbd9e9a1337aa68b594025ec178532f285c02227f7d`；独立重放通过。
- 相比修前22份源码，只有backend/tests/conftest.py变化，新增backend/tests/test_test_isolation.py；原21份故事源码保持。产品配置加载器、业务、前端、迁移、锁和规则未改变。

## 修复检查

公共conftest在测试模块收集前安装审计钩子，清理APP／SMTP等环境、禁用真实SMTP构造并设置空临时配置根；autouse前置在每项测试再次隔离，因此不依赖某个测试主动请求app fixture。app fixture显式依赖该前置。

文件／SQLite直连及file URI的检查在对应审计事件中执行，网络／SMTP连接与构造有独立防护。原test_restart_preserves_identity_and_consumption及test_startup_refuses_bad_hash的bootstrap调用使用临时配置根，不能再继承项目个人config.toml或未覆盖的SMTP字段。正常产品配置加载顺序保持原样。

新增测试具有真实子进程副本、正确的instance/config.toml虚构根、污染环境及数据库哨兵；普通子进程的观察器未修改配置根／环境／SMTP。故意越界的观察记录发生于拒绝前，不能把其config_reads／connections计数解释为已读内容或已连接。FakeSMTP协议分支继续显式注入并执行，未通过跳过邮件测试取得通过。

关键位置：backend/tests/conftest.py的private_path、audit、clean_environment、收集期初始化及isolate_configuration；新增测试全文与其子进程观察器、正常工厂正向断言及八项防护反例已逐项审阅。

## 本轮独立执行

首先运行[独立虚构验证工具](verify_ordinary_pytest.py)。它只复制应用／迁移／必要测试源码，在新临时目录写入虚构配置、.env及不可作为SQLite打开的哨兵，注入虚构APP／SMTP污染环境。观察器不替提交代码清环境、改配置根或替换SMTP；最后一层审计兜底仅用于阻止负向用例在提交防护失效时产生副作用，其英文异常不能满足用例对公共防护中文异常的断言。

| 独立检查 | 实际结果 | 证据 |
| --- | --- | --- |
| 真实基线旧conftest对照 | 原两个bootstrap触发测试通过但发生3次虚构配置打开；正常工厂隔离断言预期失败，2通过／1失败，退出1。数据库／网络尝试0，全部哨兵保持。证明反例能检出原缺陷，不使用真实个人材料 | [baseline-control.log](baseline-control.log) |
| 修复后普通发现 | 95通过／退出0。包含原注册、迁移、16项SMTP协议模拟、真实迁移／CSRF正向工厂和收集期断言；配置、个人库、网络尝试0，兜底未触发，全部哨兵保持 | [ordinary-discovery.log](ordinary-discovery.log) |
| 原注册重启入口单项 | 普通pytest文件／用例选择，1通过；配置、数据库、网络尝试0，无wrapper | [single-registration.log](single-registration.log) |
| 原迁移错误入口单项 | 普通pytest文件／用例选择，1通过；配置、数据库、网络尝试0，无wrapper | [single-migration.log](single-migration.log) |
| 独立故意越界 | 9通过：二进制读、os.open、.env、SQLite直连／URI、强制配置加载、SMTP／SMTP_SSL构造和socket连接。均由提交防护在副作用前拒绝；最后一层兜底0次；虚构哨兵保持 | [side-effect-guards.log](side-effect-guards.log) |
| 项目普通全量入口 | **390通过，133.87秒，无skip**。直接执行uv run --frozen python -m pytest -v -s，无wrapper／附加pytest隔离参数／观察插件。调用环境注入虚构污染值，虚构数据库哨兵前后SHA-256一致；TEST_ISOLATION越界尝试为空 | [backend-all-01.log](backend-all-01.log)、[调用记录](ordinary-full-invocation.json) |

独立虚构用例的完整观察结果见[ordinary-entry-results.json](ordinary-entry-results.json)。9项故意越界的观察器记录为4次open、2次sqlite3.connect和1次socket.connect尝试；SMTP构造在产生网络事件前被公共替身拒绝。这些均发生在虚构副本内，不是实际访问个人材料。所有case的tripwires为空。

95／1／1／9项是独立虚构子套件；开发新增的3项父用例在390项普通全量内还各自执行78／1／8项子测试。两类数量不累加成项目全量测试总数。旧conftest对照的预期红灯日志保留，不改写为通过，也不计为修复后失败。

普通全量覆盖原387项及新增3项；16项SMTP协议测试全部通过。账号／注册／换邮箱／验证码／正式撤销／权限／真实独立连接并发／回滚／迁移回归均在本轮执行。本轮未读取真实个人配置或凭据、未访问个人数据库、真实发信0；不为确认首轮是否包含凭据而回查原配置内容。

## 结论与历史接续

S18-REVIEW-001由本次实际验证关闭：根因已由公共pytest前置修复，两个原触发入口及普通全量／文件选择均无需外部隔离wrapper；虚构对照能检出旧缺陷，正向用例正常执行，文件／数据库／SMTP与网络防护在副作用前生效，相关既有回归通过。本轮没有新增产品或验证问题。

首轮报告及findings仍保留当时的有保留／open/defer；首轮首次隐式读取事件不因当前修复而撤销。开发fix-001中的最初虚构根放错、正确根红灯、CLI参数失配、CRLF补丁及GBK诊断失败与后续重测也全部保持。原始材料指纹的复验结果见[final-checks.json](final-checks.json)。

本轮仅新增round-02复验工具、日志及结论，没有修改产品或既有测试源码、首轮材料、修复交付、人工记录、规格或冲刺状态；项目Git无暂存／提交／推送。既有checkout测试在临时仓库使用索引构造LF夹具，不触碰项目索引、不产生commit。

## 未执行及未来义务

- 未重跑前端180项、构建、Edge／两模式运行或人工smoke。产品及前端源码指纹未变，首轮这些结果仍是原时点证据，不写成本轮重跑。
- 真实QQ收信及用真实码换绑仍待另行明确隔离测试库绝对路径、收件地址、用途和数量并由A确认。模拟协议／MockSMTP成功不替代真实收信。
- A本人检查仍0/12，最终接受及accepted_at仍空。故事保持review／in-review，本故事8点未计入，累计已验收42点；本次关闭问题不等于故事done。
- 1.7/2.1继续冻结，不开始其他故事。1.9旧邮箱reset_grant／找回、1.7真实关联修正、史诗2真实登记归属／终态／当前联系、史诗3真实任免／交接及完整NFR，继续由对应故事接续，不预先计通过。
- 未取得个人有效分钟、等待时间或准确会话ID，不从测试墙钟时间反推工时。本轮是原评审聊天复验，不冒称新增开发聊天或人工验收。
