# 故事1.6开发自检报告

当前适用实现和开发自检已完成，交付停在规格in-review、原生review。新聊天独立评审、A本人检查和最终接受尚未执行，不标done、不计本故事8点；累计已验收业务保持34点，1.7/2.1冻结。

真实基线和当前HEAD均为`76cf4af5427a282fb740bb420bf9099ba765e293`，分支main，起始工作区干净。全部变更为未提交工作区，包含未跟踪新增源码；[完整源码差异、文件清单和指纹](../../reviews/1.6/delivery-01/manifest.json)以此为基线。没有Git暂存、提交、推送或子agent。

## 交付行为

P09进入原P10，在“成员资格维护”同页选择当前成员，查看原账号和已核对资料。当前active/member可打开普通确认小窗口，说明共享/登记权限收回、原账号/邮箱/资料及遗留记录保留；取消无变更，确认才提交。管理人员显示保护说明，服务端同样禁止admin/head目标。

新增成员列表/当前目标/撤销接口分别为`GET /api/management/members`、`GET /api/management/members/<id>`、`POST /api/management/members/<id>/revoke`。POST只接受空对象，无强制原因。服务取得BEGIN IMMEDIATE后复用require_scope核对当前操作者，读取当前目标资格/管理角色/head；active→revoked与revocation_seq递增在同一UPDATE和外层短事务内完成。当前已revoked仅返回ALREADY_REVOKED，不修改账号、提醒或其他对象。

原账号ID、邮箱、密码哈希、auth_version、申请和profile保持；不建立新表、迁移或依赖，不读取/操作登记数量。复用既有P08授权/停用目标展示、身份代次和P01提醒、P04原账号重申及1.4真实审核。确认提醒只更新会话已见计数。新增处理“已看到撤销提醒后Cookie又失效”的入口：ack401重新核实为匿名，保留“登录原账号”，不困在失效的本人事务按钮里。

## 逐项AC证据

下表为开发自检证据，不代替独立评审或人工验收。原始11项断言见[epics正式1.6](../../../_bmad-output/planning-artifacts/epics.md#故事16撤销普通成员资格并保留原账号与遗留记录)。

| AC | 实际证据与结论 |
| --- | --- |
| 01 选择、确认、取消 | 前端157项中的选人/确认绑定/取消/切换目标测试；[runtime-04两模式](runtime-04/results.json)实际键盘选择、弹窗Tab循环、Escape取消、资格仍active、焦点回撤销按钮；原P10处理，不新增离组页/强制原因/名称输入。 |
| 02 当前收权、原身份保持 | 后端`test_real_revocation_retains_original_identity_profile_application_and_contact`在正式撤销前取得实际共享资料，撤销后原Cookie直请求及URL/JSON伪造均403/零共享；第三连接核对只有membership_status和revocation_seq改变，其余账号字段、profile、申请/head及他人完全不变。两模式真实P04/P05和P08联动另有浏览器证据。 |
| 03 旧页、本人事务、晚响应 | 两模式原P08已有内容/真实在途响应→P10正式撤销→focus或pagehide/pageshow→先清内容、P01提醒；甲原有效会话可到P04。乙提醒打开后清除本隔离浏览器Cookie，真实ack401→“登录原账号”→原密码登录→P04。核实网络失败不伪报撤销；晚响应丢弃、后退不回填。无实时推送。 |
| 04 停用目标仍可联系 | 后端真实撤销后，另一active读取原profile/邮箱及member_disabled=true；两模式[可见截图](runtime-04/demo/edge/revoked-target-contact-visible.png)显示“成员已停用，实际使用情况未确认”和邮箱。被撤销者本人共享请求403。 |
| 05 权限/CSRF/管理目标 | 后端匿名、普通成员/pending、旧登录版本、伪造字段、错误/缺失CSRF拒绝，无数据/写入；真实head与合法受控普通admin均不能撤销admin/head，普通admin可处理合法member。两模式UI head保护及实际POST保护。普通admin/角色变化是明确合法测试前置，不算史诗3真实任免。 |
| 06 并发及取锁后重验 | 后端两独立客户端/连接同步进入真实撤销事务，恰一MEMBERSHIP_REVOKED、一ALREADY_REVOKED，第三连接revoked/seq1/auth_version1。已等待BEGIN IMMEDIATE的请求，在受控角色/资格/登录版本变化提交后按当前状态拒绝；最终目标无撤销写入。并发与锁后分支日志在[最终全量](backend-all-02.log)。 |
| 07 未收尾及遗留记录 | 服务无登记数量/可联系/先结束前置，唯一数据写入只改资格/seq；后端和runtime结果确认没有servers/registrations表，未预建未来实体。真实未结束/self/server_disabled登记保留仍待史诗2，不能计为本次通过。 |
| 08 原子性、失败与未知 | 后端资格/seq采用同一UPDATE，不存在两条字段写入间隙；实际写入后故障注入完整回滚，所有业务快照相等；真实SQLite持锁返回503 DATABASE_BUSY，解除后重测通过。两模式实际POST已保存后浏览器丢响应，页面结果不明、POST次数1，主动GET核对revoked，不自动重放。 |
| 09 正式原账号闭环 | 后端完整注册/申请/CLI/真实审核→本故事正式撤销→原账号登录/重申pending→真实拒绝→本人补正→真实重新获批；获批前均无共享，获批后原ID仅active/member。两模式Edge同样执行，原申请版本2→3→4→5→6，profile仅再次获批才替换。接续1.3 AC05、1.4 AC04及1.5 AC04—06，不以旧受控撤销代替本次。 |
| 10 提醒/界面/缓存 | Edge实际`158.0.4370.33`；两模式1280×720/100%、1440×720参考、640×720，dialog为520px且窄窗不溢出，控件实测46px，原生modal背景不可操作，焦点/Tab/取消返回均通过；完整长课题组可查看，截图已读图核对。ack不改业务资格、重登基线不重复历史提醒；本人/共享no-store，localStorage/sessionStorage为空。 |
| 11 当前NFR与证据 | 7个虚构账号由原注册/验证/登录/申请API、T-02真实CLI和真实审核建立；每模式4成员经Edge审核，已有正确邮箱/课题组正向对照。真实撤销后旧Cookie、改URL/伪造角色、现存/不存在目标、页面、晚响应及真实重申pending/rejected矩阵全部零共享，详见两模式edge/results.json的matrix/timeline。JSON体伪造和匿名等完整当前接口矩阵由后端真实请求测试及原全量接续。不宣称P06/P07或全系统NFR-1通过，NFR-2不适用。 |

## 已执行验证

| 命令/范围 | 真实结果 |
| --- | --- |
| `uv run --frozen python -m pytest -v -s` | [最终346项通过](backend-all-02.log)，0失败/跳过；Python3.14.5、SQLite3.50.4、pytest9.2.0。较早全量343通过/3失败保留，原因是旧测试仍把新成员入口当未交付。 |
| `npm.cmd --prefix frontend test` | [最终157项通过](frontend-04.log)，0失败/跳过；原136项及新增行为/身份测试。 |
| `npm.cmd --prefix frontend run build` | [build-03通过](build-03.log)；此前精确context回归亦构建通过，最终P05文案同步后再次构建，产物与人工副本核对一致。 |
| `scripts/verify_revocation_runtime.py --output …/runtime-04` | 两模式真实Edge全部通过，实际撤销和重申/拒绝/补正/再审核，不使用撤销数据库fixture；第三连接核对seq/head/auth_version/资格及重启保持。共14次MockSMTP，真实邮件0。 |
| `scripts/verify_review_runtime.py --output …/regression-review-02` | [原审核两模式回归通过](regression-review-02/results.json)：申请人真实通过/拒绝/原因/补正/重审、版本、未知结果、旧响应、普通admin受控降级及重启。原工具“1.4”标签表示复用场景，不新增1.4接受。 |
| `scripts/verify_auth_context_return.py --output …/regression-context-01` | [两运行路径通过](regression-context-01.log)：POST后context在途切回、未知登录/退出、再次失败与再次打断恢复，确认本次auth修复未破坏既有时序。 |
| `scripts/revocation_manual.py prepare/smoke` | [全新人工前置](manual-session-02/preparation.json)及[正常demo启动检查](manual-start-smoke-02/results.json)通过；7次MockSMTP，所有revocation_seq=0，尚未撤销。匿名管理API401，机器检查前后业务快照相同。不是A本人操作。 |

最终补齐P05撤销/再获批后的当前资格和原账号断言，并同步P05已交付的撤销能力说明；未引入新的身份规则。此前runtime-03、frontend-03、build-02和manual-session-01均为真实较早时点，保留原件，最终运行与人工副本以04/02为准。

依赖与0001—0004迁移未改变；原始锁指纹随运行结果保留。根规则、规则主文、历史证据及批准冲刺v1基线保持原件。虚构副本和随机工具口令只在.analysis；未读取个人库/个人配置/既有个人凭据，真实SMTP被测试通道阻止。

## 失败、修复及重测

[失败历史](failure-history.json)逐项关联原日志，未覆盖早轮或倒写结论：新增测试快照取值错误；撤销弹窗取消焦点和核实后的列表恢复；Cookie已失效的提醒分支；隔离检查连接未显式关闭；停用提示定位范围错误；旧入口/隐藏控件测试前提更新。后两类工具/测试兼容修正未修改已接受业务规则。具体修正与最终重测分开记录，同一助手顺序自检不称独立评审。

## 交接及剩余

新聊天独立评审请求见[请求](../../reviews/1.6/new-review-request.md)。A本人检查和最终接受均空，见[最多三项一批的指南](manual-check-guide.md)及[待填记录](manual-acceptance.md)。先评审再由A实际操作与决定，最终接受前状态保持review，累计34点不增加。

遗留登记真实保留和未确认提示由史诗2及E1-R1/R2接续；找回后不恢复资格由1.9接续；E1-R4真实任命、降级、移交在史诗3，当前角色fixture不计通过。1.7/2.1继续冻结。现实跨组使用、沟通帮助、现实管理员参与、老师验收均未验证；个人分钟、等待、准确会话ID/数量和done后返工观察缺测留空。

本故事首个完整增量核对直接引用[preflight](preflight.md)中的1.5既有证据；本次不是冲刺结束，没有重复旧封存、ZIP或源码大副本。未开始其他故事。
