# F03实际失败、修复及重测记录

所有操作顺序执行，无子agent。阶段记录见session.json；工具命令在commands.log及唯一命名command-output。初始Get-Location/包摘要核验及指定顺序阅读在initial-verification.log；保护快照在protected-before.json及source-before.json。源码编辑使用apply_patch，实际结果包含在完整快照/差异中。

## 修前真实反例与断言

1. 新阶段runtime/fix-02虚构库通过现有注册、申请、合法CLI引导和审核产生合法head及两名有效成员；未读旧口令或配置。用当前fix-01未修产品启动development5041。
2. y_fix02_http.py pre通过真正127.0.0.1 HTTP，head新增201、成员及管理者读取200，第三连接读同一ID。创建/读取updated_at是JSON整数，库存也是整数；预期带Z ISO，契约断言退出1。完整脱敏JSON/期望及库存单行先写runtime/fix-02/http-pre-d237c649.json，再抛断言；后续没有覆盖。
3. 新增六组固定边界断言，覆盖0、1毫秒、UTC15:59:59.999/16:00:00.001对应北京时间跨日、UTC23:59:59.999/次日00:00:00.001。当前代码6 failed，类型断言均发现整数；pre-contract.xml保留。本阶段实际时间未跨日，固定边界是隔离虚构测试，不替代真实时钟记录。

## 产品修改与依据

- 原契约与真实修前反例证明表示层缺陷。services.servers在对外服务边界调用既有iso，创建与读取共用同一序列化函数；保留参数化SQL数据层、UTC整数库存、事务授权和CSRF。未增加第二种时间规则或新迁移。
- 查明iso实现在services.email_verification并经registration重导出，UTC时区、milliseconds精度和Z输出均已核对；未修改通用函数。
- 前端已有Date可消费ISO字符串；只将显示选项明确为Asia/Shanghai及三位毫秒，避免显示丢精度，没有手动时区偏移。
- 原F01测试接口整数断言修正为Z字符串，并继续分别断言库存是整数、与created_at相同、通用iso转换后等于API。原F02/模板测试夹具改用契约字符串。不是单改期望到绿色：修前真实HTTP及六组失败已经保存，新增一一对应、跨日、重复/重启保持检查。

## 本次通过结果

- 针对性后端13 passed（post-targeted.xml），含六组F03及原F01专项；六组分别验证创建201、head/admin/member读取200、三位Z、datetime精确反算毫秒、第三连接typeof(updated_at)=integer、重复409不变、重复读取、新工厂重启后同值和原行保持。
- 针对性前端30 passed，包含六组ISO→北京时间预期精确文本、ISO毫秒反算及F01/F02相关核实/失权/草稿/旧响应/未知结果回归。
- 约定范围后端501 passed, 1 deselected，151.65s；Junit和原日志保留。原CSRF、当前权限、锁后授权、回滚、并发判重、稳定ID/原账号/profile/head及迁移测试均保留。未对排除模块作通过声明。
- 最终前端258 passed, 0 failed, 0 skipped；不是引用上阶段252结果。
- Vite8.3.8构建51模块成功，当前入口runtime/fix-02/build引用index-xQRQABxQ.js；旧frontend/dist及fix-01构建保持。
- 真实HTTP demo/development/restart三轮分别退出0；分别保存独立随机后缀报告，前次原行及库存毫秒保持，修前已有记录由同一库存整数转换为预期ISO；重名409/两次读取不改变updated_at。
- Edge158.0.4370.45独立新profile/cache，demo24、development24、重启4项通过。API为标准毫秒Z字符串、Date roundtrip保持、管理/成员页北京时间三位毫秒与从UTC独立计算预期一致。F02操作前context、核实DOM隐藏/无业务、网络失败重试、未知结果只一次POST/草稿保留、主动GET核对/无重放、旧GET晚响应、真实撤销及重申审核恢复均做必要回归。
- Edge使用CDP真实键盘/Tab/Enter、DOM/网络/截图，1280×720/100%及1440/900/640px；故障注入和合成pagehide单列，不称人工验收或OS原生切窗。截图视觉查看确认成员页北京时间含.833等三位毫秒，状态/版本/文字换行保持；后续记录在下方可滚动。
- 真正停止demo、开发后端/Vite，确认端口释放，再启动新demo进程；restart HTTP验证此前所有HTTP记录库存保持，Edge同一已保存记录的ISO值和北京时间保持。
- 621项历史交付/反馈/快照、0001—0007/规则/锁及旧构建摘要不变；没有直接运行旧打包器。四端口0监听。当前未改写旧业务库或schema_migrations。

测试输出时长仅复述实际工具结果，不推算个人投入/等待。

## 工具错误与修正（不丢失/改写历史）

- 初次rg向Windows传入带通配符的路径参数，rg报“文件名、目录名或卷标语法不正确”；原日志保留，随后改用目录+`-g '*servers*'`成功。搜索registration中def未命中，查其import后定位email_verification中的通用iso，没有另造函数。
- 生成新运行器第一次PowerShell命令因字符串/括号构造问题解析退出1，工具未返回正文且未进入日志包装器；没有创建/启动辅助器。随后用明确字符串拼接生成，prepare一次成功。该缺失的原stderr不补造；原工具调用记录保留在聊天。
- 收口尝试轮询一个已结束旧执行会话，write_stdin返回“Unknown process id 75891”；没有发送终止或业务输入，也没有访问其他目录。随后不依赖旧编号，按本次监听PID核验命令行为tools/y_fix02_runtime.py及本次端口后定向Stop-Process。8041/5041的定向停止命令及结果在本阶段日志；首个demo和Vite为本次终端Ctrl+C。未广泛结束进程；原执行编号不是聊天ID。
- 本阶段HTTP修前退出1、六项修前断言失败是预期产品反例，和上述工具错误分开。修后针对性/回归/两模式HTTP/Edge无新增失败。停服Ctrl+C返回1属于主动停止，不作测试失败。
- 原round-02报告的首次计数断言失败、补记和一次覆盖日志限制均保持原文件，不在本阶段修饰、删除或声称取回已丢字节。

## 未执行/保留义务

继续忽略会git add的test_git_checkout.py和deselect指定缺原Git历史迁移用例，不称全量通过。未执行A本人图形操作/人工接受、OS原生切窗/完整无障碍、真实邮件/AutoDL或未来功能。实际密码重置/任免未作为本次Edge新增交互；相关既有后端/真实createAuth分支按完整回归及必要专项保留，不宣称所有未来状态联动通过。

没有安装/升级依赖、改锁、读取个人配置/数据库、旧运行凭据或旧浏览器资料；无Git操作、技能、子agent或外部项目读取。没有重新迁移/prepare旧库；新阶段从空虚构库初始化用于测试。私有库/配置/口令/收件箱/浏览器资料不进入公开交付清单。

F03独立round-03未执行，不能自行关闭或宣称同日独立通过；F01/F02原独立关闭结论保留。累计58点，无done/人工接受/主线整合/接受后7天观察。首次交付、fix-01和两轮评审历史不改写。此阶段结束后停止，回协调聊天封存后由原评审聊天处理后续。
