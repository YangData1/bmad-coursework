# 故事1.5开发自检报告

故事目标已实现，开发自检通过，停在规格`in-review`、原生`review`。尚未独立评审，A本人检查和最终接受均未执行，不标done、不计3点；累计已接受业务仍31点。没有开始其他故事，1.7/2.1继续冻结。

真实基线/当前HEAD：`1b308e229b64fdb455021b406a01905947ecf6f4`，分支main，开始时工作区干净。全部本故事变更仍未提交，包含未跟踪新增文件；准确范围及SHA-256见[交付manifest](../../reviews/1.5/delivery-01/manifest.json)。根AGENTS、规则主文、旧证据、0001—0004迁移、锁及SQL属性未改；没有新增表/迁移/依赖。

## 结果及读源

当前有效成员从独立“账号查找”入口进入P08，输入完整平台账号，同页看到准确的已核对课题组和当前已验证邮箱。只读接口为`GET /api/platform-accounts/lookup?platform_account=…`；响应仅`query`和`contact`（平台账号、课题组、邮箱、成员停用布尔值），无对应为`contact:null`。邮箱是完整文字，查找不会发信。

服务复用`require_scope(db,'shared')`，在同一`BEGIN`只读事务内核验当前登录/资格/head并取数；只连接verified_profiles与accounts，不读申请草稿。查询键遵循既有Python strip及精确大小写规则，参数化SQL。目标已撤销时仍可查课题组/邮箱并标记停用；查询者本人失权则401/403。前端复用共用身份代次，另用请求序号绑定查询对象，核实期间同步清结果，退出/失权/卸载/编辑后旧响应不回填。

## 逐项验收证据

下表是开发自检证据，不代替独立评审或A本人验收。正式原文在epics的AC-1.5-01—10，不复制旧故事材料。

| AC | 本次实际证据与结果 |
| --- | --- |
| 01 正常查找/独立入口 | [后端全量329项](backend-all-02.log)的真实两成员闭环；[最终两模式Edge](runtime-06/results.json)实际审核4名普通成员、甲原会话P08查乙，不选服务器，三字段准确。 |
| 02 当前已核对读源 | `test_target_revoked_reapplication_draft_cannot_replace_profile`：先真实审核，再明确受控目标撤销，真实本人重申/真实拒绝；共享仍原profile和accounts邮箱，草稿键无对应，原因不公开。稳定ID/关联由第三连接核对。 |
| 03 输入/空/失败 | 精确大小写、内部字符、首尾Unicode空白、SQL/HTML字符、重复/额外字段及空422；前端纠错焦点；实际断网显示失败并手动恢复，不把失败/加载当空。最终真实HTML文本profile转义，不产生img/script元素。 |
| 04 查询者矩阵 | [后端实际身份矩阵](authorization-matrix.json)带确实已审核资料的active对照，逐项匿名401、none/pending/rejected/revoked/重申pending/重申rejected为403，存在/不存在目标及URL/JSON伪造身份均无资料。普通admin受控合法角色和真实head可查。最终两模式Edge逐项none/pending/rejected/revoked/重申pending/重申rejected页面和现存/不存在目标及URL伪造直请求均零资料；真实未申请、拒绝、重申由已有API产生。匿名401另测，JSON伪造由Flask实际请求测试覆盖。无登记实体，因此不伪造登记NFR测试。 |
| 05 被查者撤销 | 目标原profile真实审核产生，受控revoked后保留邮箱与课题组；[实际截图](runtime-06/demo/edge/target-revoked-contact-visible.png)含“成员已停用，实际使用情况未确认”。查询者撤销另拒绝。不是1.6真实撤销功能。 |
| 06 当前资格/旧页 | 后端同一读取快照测试允许独立连接提交变化，旧快照一致，新请求403且本人context/P04仍有效。两模式实际pagehide/pageshow、P01窗口→查看成员资格，已发现失权前的在途响应丢弃。context故障先清结果，不报撤销，恢复须主动再查。 |
| 07 目标不混淆/只读 | 前端A晚成功/晚失败两例，Edge延迟真实A响应→改查B→释放A，仍为B。只读前后第三连接全业务快照相等；授权后查询没有BEGIN IMMEDIATE或写语句，未引入登记时刻。 |
| 08 缓存/隐私 | 成功/拒绝no-store，白名单无密码/原因/auth_version；SPA无预嵌资料；原生Vue插值转义，localStorage/sessionStorage为空。context/退出及旧响应不回填；错误日志只request_id/稳定错误码，模拟敏感异常文本不写日志。课题组/邮箱不入URL，查询平台键为接口参数但不进入页面地址。 |
| 09 Edge/键盘/窗口 | 实际稳定Edge `158.0.4370.33`，两模式1280×720、1440×720、640×720 CSS像素，deviceScaleFactor=1。Tab/Enter、标签/字段关联/焦点、44px控件、长平台/课题组/长邮箱完整DOM值、无整页横向溢出。截图已人工读图，长内容通过页面滚动查看，三字段机器值另留measurements。普通查询无确认弹窗，加载/失败/空区分。 |
| 10 前序业务与证据 | 每模式原注册/验证/登录/申请API→T-02真实本机CLI→Edge P09/P10实际审核4成员→另一成员查询；不是approved fixture。每模式7封MockSMTP、真实发信0。独立浏览器配置隔离身份，第三连接/重启保持head/原ID及资格状态。原审核完整流程和精确context时序另外回归通过。 |

## 实际测试范围

| 检查 | 结果 |
| --- | --- |
| 后端全量 | [最终全量329项通过](backend-all-02.log)，Python3.14.5/SQLite3.50.4/pytest9.2.0。先前326项全量与25/28项专项均保留；最终加入Unicode和JSON伪造身份断言后再全量执行，0失败/跳过。后端产品实现未再改动。 |
| 前端全量 | [最终136项通过](frontend-04.log)，0跳过，包含原118项和本故事18项；[最终构建通过](build-02.log)。依赖未变。 |
| 新P08运行 | [runtime-06](runtime-06/results.json)：demo构建同源、development的Vite代理，两模式实际Edge主流程、失败/逆序/失权/长资料及正常模式重启通过。 |
| 原审核回归 | [regression-review-01](regression-review-01/results.json)：原1.4两模式真实通过/拒绝/原因/补正/重审、普通管理员受控降级、旧响应和重启。原报告中的“本轮1.4”只是复用工具标签，当前是1.5回归，不新增1.4接受。 |
| 原登录时序回归 | [regression-context-01](regression-context-01.log)：两运行路径真实POST后context在途→切回、未知登录/退出、再次核实失败/再次打断恢复，全部通过。 |
| 人工助手机器前置 | [最新prepare](manual-preparation-02.log)、[最新实际启动](manual-start-smoke-02.json)：新隔离副本原API/CLI/审核准备、正常demo启动、公开SPA无资料、匿名API401、前后业务快照不变。不是A检查。 |

## 失败、修复和重测

[failure-history.json](failure-history.json)保留每轮真实失败和对应新轮。没有覆盖首轮日志或倒填成功。

1. 前端初次132通过/1失败：createAuth会先清account再切checking，本模型误清普通查询输入，第二次查询没有核实身份。修正对临时空账号的判断；frontend-02的133项通过。
2. Edge runtime-01中止：测试工具按完整textContent找管理卡片，卡片含说明文字，定位不到。工具改用正式href；runtime-02两模式通过，产品未因这项修改。
3. 边界复核新增Unicode键反例：frontend-03中133通过/3失败，JS trim与既有Python strip集合不同。仅新查询模型采用同一空白集合；frontend-04的136项通过，build-02及runtime-06两模式通过。原注册/申请规则不改。

runtime-02为较早通过时点，runtime-03增加真实长邮箱及特殊字符profile，runtime-04为Unicode修复后通过。runtime-05补齐逐身份浏览器矩阵后通过，但工具将一个只有JSON请求头的重复GET标为body伪造，不能当作浏览器发送了GET body；该标签错误已删除，真正JSON伪造由后端请求客户端证明。runtime-06是最终工具/完整矩阵两模式重测，七账号/五profile；前序日志原件保留。早轮“审核三成员”为旧摘要标签，最终已修正为四成员，实际审核循环和数据库数量为准。

## 剩余及停止

新聊天独立评审尚未执行；[请求](../../reviews/1.5/new-review-request.md)包含准确基线、完整源码差异/新增文件与指纹入口。A本人检查全空，见[每批最多三项指南](manual-check-guide.md)与[待填记录](manual-acceptance.md)。全部当前适用技术自检通过并不满足人工DOD，不标done，不增加点数。

完整全系统NFR-1要在服务器/登记等入口出现后合并；本次只覆盖真实P08边界，NFR-2不适用。真实撤销、关联变更、换邮箱、密码重置触发后的查询/旧登录联动，留对应未来故事。未验证现实跨组使用、沟通成功、管理员现实参与或课程验收，不补造工时/反馈/接受。

未读取/修改个人数据库或个人配置、未读取/输出既有本机凭据，真实邮件0；测试随机口令仅由工具创建并留隔离副本，不入证据/Git。没有暂存、提交或推送；没有启动子agent。规则主文历史不改。后续由A决定评审和人工检查，不自动开始下一故事。
