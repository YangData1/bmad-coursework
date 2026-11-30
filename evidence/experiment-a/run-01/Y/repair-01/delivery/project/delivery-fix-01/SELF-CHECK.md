# fix-01 开发自检过程与实际边界

只实施两个原ID问题；不改原首评结论。原始命令、输出和退出码保存在commands.log及command-output，初始核验见initial-verification.log。apply_patch编辑按最终增量清单列出，没有Git操作或子agent。

## 修前反例（产品源码未改时执行）

- Y21-F01/Y21-E01：新增backend/tests/test_servers_fix01.py中同名契约测试。新增接口201，但返回只有id/name/description；要求enabled/version/updated_at的断言失败。1 failed，pre-fix-backend.xml及原日志保留。
- Y21-F02/Y21-E02：新增frontend/tests/servers-fix01.test.js的两个真实createAuth探针。load请求顺序GET，save顺序POST→GET；都缺context，2 failed。记录保留，没有用静态源码检查替代该失败。

## 修改后的测试及工具失败

1. apply_patch首次将同一servers.js同时列为删除和新增，被工具拒绝“multiple operations target”；该调用未改变文件，随后改用Update补丁成功。
2. 0007和后端白名单及前端核实步骤写入后，服务器相关前端31项首测27通过/4失败：一个实际模板夹具漏注入新增serverUpdatedAt；两个同步时序预期没有等待新增的身份核实；一个晚响应竞争测试在核实尚未结束时就开始第二操作，实际被防重复策略拒绝。补上实际依赖，并让时序测试先等待业务请求真实开始；保持原加载/成功/失败/旧响应断言，重测31项通过。
3. 新增真实createAuth分支20项，首轮19通过/1失败。错误预期把“管理员降为有效普通成员”也当作成员清单不可读；根据原契约修正测试，使用管理页scope检查管理读取拒绝，另保留普通成员读成功断言。没有改变批准权限规则。重测20项通过。
4. 后端专项首轮37通过/1失败。旧表实际五列，测试误取升级后前六列比较；修正为旧行真实列数后，新增迁移/字段专项7项通过。未修改迁移或放宽数据保持断言。
5. 新阶段浏览器夹具prepare第一次在引导合法head后仍处bootstrap模式，审核有效成员403。该失败库runtime/fix-01/browser.sqlite3及其新建配置保留，没有删除或覆盖，失败时尚未保存可用登录资料。修正引导后切development，新建独立browser-attempt02.sqlite3和private-config-attempt02.json；prepare退出0，生成合法head、两名有效成员和待审核账号。没有重跑旧prepare或读取旧凭据。
6. 首次Edge demo在任何产品断言之前因辅助器选择器表达式转义错误退出1，原JSON保留。修正选择器后demo21项通过；development21项通过。未为该工具失败修改产品。
7. 身份核实会清旧清单；字段校验/结果不明后如果未再读，旧模板会把idle显示成仍在读取。将该状态明确为“清单待核对”，增加实际模板核实中隐藏敏感DOM及idle不冒充loading的测试。最终前端252通过，最终构建后demo21项再次通过。

## 收口实测

- 后端约定范围：495 passed、1 deselected，218.12s；Junit和日志保留。后端产品源码此后未变更。
- 前端最终：252 passed、0 failed、0 skipped。实际模板、真实createAuth、异步核实/失权/晚响应/草稿/未知不重放及原业务回归均执行。
- 构建最终：51模块成功，runtime/fix-01/build引用index-CTfxj2zY.js；原frontend/dist不覆盖。
- 本组原v6虚构库：先检查8041/5041/5141无监听，再做本阶段独立备份和迁移器自动备份；原两项ID/名称/说明/创建信息、所有原业务表和前六份迁移记录逐行保持；启用/版本按初始值回填，updated_at来自原created_at；v7结构/外键有效。迁移再次执行应用0项，不覆盖首次报告。
- 空库初始化、v6升级、备份可读取、幂等、原账号/profile/head、数据库CHECK和客户端初始字段伪造拒绝，由新增后端测试实测。原有并发重名、锁后降权/撤销/会话版本失效、CSRF、故障回滚、读取失败等在最终完整回归中保留。
- Edge158.0.4370.45，headless=new，独立user-data-dir/cache在runtime/fix-01；demo21、development21、真正停止并重启demo后2项全部通过。最终报告路径见README及edge-summary.json；较早成功和失败原件不覆盖。
- Edge实际验证context先于POST/GET、延迟context时敏感DOM隐藏且无业务请求、context网络失败不冒充资格撤销、重试恢复、初始字段一致和状态文字、重名不覆盖updated_at、服务端提交后Response断开只一次POST/保留普通输入、主动刷新核对不重放、旧GET晚响应丢弃、真实撤销后的前台旧页先重核并按既有提醒处理、真实重申/审核恢复、1440/900/640px无整页横溢，以及重启后所有字段保持。
- 对管理成功页1280px、成员状态页1280px截图进行视觉查看：原共用布局保持；成员页状态/版本/北京时间及识别说明完整换行，HTML作为文字呈现。管理列表在表单下方，重启阶段滚动定位列表另存截图，不把首屏表单截图当状态可见证据。
- 全部自检服务使用各自终端Ctrl+C；Edge经专用9241 CDP Browser.close停止。收口四端口无监听。Ctrl+C退出码1作为主动停服记录，不算测试失败。
- 原保护目录146项SHA-256不变；0001—0006/规则/锁/原frontend/dist保持。最终交付器另存修复目录，不调用旧打包器。

工具输出的测试时长仅复述实际结果，不推算个人有效投入或等待；缺测字段留空。

## 未执行与未来接续

- 按相同约定未运行backend/tests/test_git_checkout.py，因会执行git add；指定原Git历史迁移测试deselect。不是全量通过。
- 没有A本人图形界面操作/验收、OS原生切窗或完整无障碍认证。Edge以CDP真实键盘驱动；延迟/断开和合成pagehide明确为故障注入，不冒称原生事件。原生浏览器历史后退未在本次新增重测；原首评已有该证据，此处不把其当本次新增通过。
- 本次Edge实测真实撤销；管理员降级、密码版本失效和完整重置路径由真实createAuth专项、后端锁后/原业务完整回归验证，没有把这些称作本次Edge实际密码重置或真实任免操作。
- 未另运行旧lab_runtime smoke/guard-probe/y_smoke/y_migration_check/y_delivery，以免读取旧私有登录资料、触及旧绝对探针或覆盖旧交付；必要分支由本轮约定回归、新迁移/虚构库核验及两模式Edge覆盖。
- 没有安装依赖、改变锁/批准规则、创建未来改名/启停/删除/登记功能、执行Git、真实邮件或AutoDL操作。没有读取其他条件、主项目、原评审目录或上游。
- 旧失败夹具、测试临时文件、私有新配置/新登录资料和浏览器缓存留本Y runtime，不打包其秘密内容。完整源码/测试快照与运行私密数据分开；打包器不读取私有运行文件。
- 开发自检不能独立关闭两个发现。首评“需修改”保持，待原Y评审聊天round-02复验；A人工接受及7天观察仍未开始，不标done、不整合主项目。
