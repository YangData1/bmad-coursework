# 故事2.2开发自检交付

实现及开发自检已完成，状态 **review**；独立新聊天评审、A本人操作和正式接受均未执行，不计新增完成故事或点数。当前累计已接受仍十条68点。首次开工工具观测为2026-11-30T23:45:35+08:00，续聊规格批准后工具观测为2026-12-01T13:30:38+08:00；不是消息精确时间、工时或等待统计。

基线：`cd620e756c4252d56ad210e646dbf7bedfcd3fec`，`main`，初始工作区干净。HEAD未改变，当前为未提交工作区；完整源码差异、新增文件和最终原始字节指纹见[delivery/manifest.json](delivery/manifest.json)、[source.patch](delivery/source.patch)、[changed-files.json](delivery/changed-files.json)。未暂存、提交、推送或启动子agent。规则主文、根AGENTS、既有0001—0007迁移及依赖锁保持原字节。

## 交付行为

真实服务器列表现在按完整名称进入共用详情。P07先核对当前身份/目标，再显示本人当前未结束登记或创建表单；支持具体未来时间和无法预计，明确保存后回显本人原记录。北京时间输入显式+08:00，接口Z、库存UTC毫秒。具体预计到时用服务端时刻加单调时间派生文字提示，不更新登记或自动结束。

新增0008登记全字段/稳定外键及未结束部分唯一索引；创建最外层BEGIN IMMEDIATE后重查身份、资格、enabled、原登记和当前时间，重复不覆盖，其他有效成员同台各自允许。未知结果先GET原目标核对，不自动重放POST；核对失败保留未知并禁止提交。目标/身份切换、等待和晚响应按当前账号/目标/代次隔离；没有本人汇总、历史表、共享他人计划、更新、结束、停用或任免的新增生产操作。

## 实际验证

| 执行 | 实际结果与入口 |
| --- | --- |
| 后端适用全量回归 | [backend-regression-02.log](backend-regression-02.log)：595 passed；仅ignore Git检出模块，历史迁移用例已恢复执行。全量运行后补充边界与等待场景，按影响重测如下，不把重叠数量相加。 |
| 最终后端影响集 | [backend-focused-04.log](backend-focused-04.log)：57 passed，包括52项登记请求/边界、完整30轮并发、3项真实身份联动、迁移；最后修改为拒绝非法时区分钟和新增合法终态前置/真实等待测试。 |
| 前端 | [frontend-05.log](frontend-05.log)：314 passed，含22项新登记模型检查；[build-04.log](build-04.log)构建成功。 |
| 正常模式、Edge与重启 | [runtime-07/results.json](runtime-07/results.json)：demo构建同源、development Vite代理各一套新虚构库，Edge158.0.4370.45原生CDP实际操作；两套进程重启后再登录原记录，第三连接状态保持。 |
| NFR-2 | [nfr2-final.json](nfr2-final.json)：A/B/C各10轮，30/30通过；原始逐轮时序/响应/落库见最终后端日志。每轮同一临时文件库、独立Cookie/CSRF/线程/连接、双请求屏障、第三连接。全部非BUSY/未知；A保留胜者、B原整行保持、C各自成功。不是性能承诺。 |
| NFR-1当前入口 | [nfr1-api-final.json](nfr1-api-final.json)：8类身份、48项API检查零共享字段；真实登记、profile和邮箱及active读回/查找为正向对照。demo/development各自[浏览器记录](runtime-07/demo/edge/result.json)的nfr1数组覆盖7类身份×P06/P07/P08及4类读取API（49项/模式），全部零共享字段；创建与额外旧登录由请求测试覆盖。不是未来全系统NFR-1结论。 |
| 人工环境预检 | [manual-prepare-02.log](manual-prepare-02.log)、[manual-start-02.log](manual-start-02.log)、[manual-status-02.json](manual-status-02.json)、[manual-stop-03.log](manual-stop-03.log)、[manual-restart-02.log](manual-restart-02.log)、[manual-final-stop.log](manual-final-stop.log)：最终源码/构建一致的新虚构副本，无使用登记，已验证启动、限定PID停止及同库重启，最终已停止。不是本人已操作。 |

全部后端测试使用已有公共conftest隔离，最终隔离记录无个人配置/库/网络访问阻断尝试；隔离机制自身的虚构哨兵/网络拦截探针在原测试中明确标注。运行工具只复制app/迁移/dist至新的`.analysis/review-isolated-*`，生成虚构配置及随机本机工具口令，MockSMTP不发真实邮件，未读个人凭据或数据库。运行副本已停服，自动验证临时库已清理，脱敏记录保留。

## 正式AC逐项证据

下表为开发自检结论；每项的完整Given/When/Then仍以epics.md为准。

| AC | 已执行证据及结论 |
| --- | --- |
| 01 目标/本人区 | test_two_estimates_read_only_current_owner_and_new_server；Edge列表名称键盘进入/导航/完整目标，加载失败/不存在/停用分别处理。GET不创建；通过。 |
| 02 两种预计 | 同上及Edge独立成员同台、具体日期字段/unknown保存；初始version=1、created_at=updated_at、结束字段空和稳定归属；通过。 |
| 03 时间 | test_invalid_input_no_write、test_exact_transaction_time_and_derived_overdue、test_waiting_writer_latest_state_and_time；过去/相等/未来、无时区/非法日期/时区/矛盾输入、等待后不未来全部实际检查。前端beijingInput及Edge原生日期段ArrowUp/Tab/Enter，库存与接口/北京时间一致；通过。 |
| 04 唯一/共享 | 重复原行全字段保持，多人同台、本人多台；test_ended_fixture_not_blocking_new_create_and_old_row_unchanged真实创建新条不改预置合法终态；通过。后者不是结束功能验收。 |
| 05 当前资格/防伪 | NFR-1 API/浏览器矩阵；三角色伪造账号/目标/role、错误/无CSRF，旧版本、无资格拒绝无写入/共享数据；通过。 |
| 06 NFR-2 | 最终30轮各类反馈/连接/事务/第三连接/原行结果齐全；通过。首次未完成运行失败保持，未算通过。 |
| 07 约束/回滚/BUSY | test_rollback_busy_partial_unique_and_non_unique_not_misreported实际插入后故障回滚、真实锁超时503、绕过服务查重触发部分唯一映射、外键错误不误报已有；公共连接finally测试通过；通过。 |
| 08 等待变化 | 四类等待锁测试；两项真实请求发起后等待取得事务，原1.6撤销或1.9改密API先提交，创建后复核拒绝；真实创建先提交后撤销由AC11测试核对原行。enabled变化为隔离前置；通过当前创建端断言，真实停用共同关闭竞争待2.7。 |
| 09 读回/到时 | 控制服务端时钟边界及unknown，前端单调计时测试；Edge真实短期预计到时提示，接口整条内容前后不变，刷新/重启同ID；通过。 |
| 10 提交/未知/切目标 | 前端验证/业务错误保留普通输入，真实createAuth重核不清同人草稿；未知且核对失败禁止重试，已有后回读原结果；身份/目标核实与保存晚响应测试。Edge模拟真实POST提交后丢响应，只POST一次、GET核对；保存挂起换目标不回填；通过。 |
| 11 撤销/重申 | test_real_revocation_reapplication_rejection_reset_reapproval：真实登记→撤销→再登录/重申待审/拒绝→找回仍无资格→补正/重审，获批仅普通成员、原登记全字段不变、重复仍受限；Edge原会话撤销提醒及重申页面/API边界；通过。 |
| 12 资料/邮箱/密码 | member/head参数化真实关联核对→Mock验证换邮箱→找回→全部旧Cookie详情/创建401→双入口同ID→同库重启；P05/P08当前资料，登记全字段保持；通过。 |
| 13 加载/失权/旧页 | 前端加载/失败/未知/切换与当前身份机制，Edge读取故障/身份故障不伪报空或撤销、pagehide/pageshow失权提醒、密码重置须新密码、no-store/无持久存储/URL；实际浏览器历史后退原详情在重申拒绝状态仍核实并拒绝、无旧登记回填；通过。 |
| 14 页面/键盘 | Edge实际158.0.4370.45，1280×720 CSS/100%、1440、900和640；完整长名/脚本转义、可见标签、字段错误关联/焦点、radio Space及Tab/Enter、日期段ArrowUp并Tab至提交；[截图](runtime-07/demo/edge/saved-1280.png)及[到时](runtime-07/demo/edge/overdue.png)已读图。视觉对比数值另见visual-check.json；通过已执行部分，A自身操作仍待指南。 |
| 15 迁移/持久化 | v7→v8备份/保留账号和服务器、幂等，既有v6→当前保留profile/head，真实v1历史摘要回归、外键/部分唯一/状态CHECK；两模式真实前置CLI/API、Edge创建/刷新/重启第三连接；通过。 |

## 测试排除、影响与未验证范围

- `backend/tests/test_git_checkout.py`整模块未执行（6项），其中含临时仓库git add/checkout-index；遵守本次不暂存Git边界。原模块`0006_probe.sql`固定编号在现链上也会冲突，本次不改这段Git专用测试。影响：未重新证明本故事新增迁移经真实Git过滤/检出后的LF；已确认0008原字节LF、gitattributes仍指定SQL LF、0001—0007原字节保持，迁移/摘要与v1/v6/v7升级已实际验证，不将静态核对称Git检出通过。
- 原历史迁移用例`test_registration_migration.py`已更新当前表清单并实际执行，取消其旧排除；未删断言。前序“未引入registrations”改成“本例登记为空/不变”，固定末版本改为当前迁移链长度。属于2.2引入实体后的回归适配，不重写历史结果、不作为实验故事done后产品返工。
- 未发真实SMTP：本故事无新发信需求，关联邮箱/密码业务联动使用明确Mock，不重复计前序真实收信结果。个人库升级/维护、真实AutoDL、现实管理员/其他用户参与、外部价值均未执行。
- 完整他人共享计划与撤销遗留提示/当前联系表留2.3；self及server_disabled真实终态、结束/更新/停用/启用竞争和保留留2.4—2.8；真实任免/降级/交接和E1-R4留史诗3。测试合法终态/停用/普通admin fixture只检查当前创建端规则，不算未来业务通过。
- 独立评审和A人工接受未执行。课程教师验收/演示要求与其他成员价值仍待；不以自动测试/本机操作替代。没有个人有效工时/等待测量，不补造。

## 失败、修复和重测历史

| 记录 | 事实及接续 |
| --- | --- |
| backend-focused-01 | 并发第2轮时测试手算UTC毫秒少一天，1 failed/4 passed；应用保存值与ISO输入一致，修测试为明确ISO断言。nfr2-02完整30轮通过；最终focused-04再按服务输入变化回归完整30轮。 |
| frontend-01—03 | 新登记watch在auth分步清理/恢复状态时误清同人草稿；首修保住同人后换账号边界再修，全部原失败保留。frontend-04为312通过，补身份核实等待切目标/保存换人测试后frontend-05为314通过。 |
| backend-regression-01 | 581通过/14失败，均为旧表存在性、固定迁移末版或历史表清单。运行收集时仍为旧断言，日志显示行文与稍后磁盘改动不同，按实际保留；适配后regression-02 595通过。 |
| runtime-01 | 原生日期控件一次Tab不抵达提交，脚本未提交而等待超时；修为日期段实际ArrowUp、循环Tab验证到提交后Enter。runtime-02两模式全部通过。 |
| runtime-03/04 | 新增无资格浏览器矩阵，脚本未匹配已有P08“当前无共享查找权限”文案而超时；原页面仍正确拒绝。修脚本文案匹配，runtime-05完整通过；服务端非法时区输入修正后runtime-06再验证通过，补实际浏览器历史后退断言后runtime-07最终两模式再验证通过。 |
| manual-stop-01 | 源码变更使旧副本指纹不一致，原工具连stop也拒绝；修为stop/status只核对安全路径/专属PID/命令行，启动和操作仍查指纹。stop-02限定停止成功；新prepare-02后start/stop/restart/final-stop全部通过。 |

上述产品问题均为本故事开发中发现并修复；历史实验故事没有发生新的已证实产品返工事件。实验A仍观察至2026-12-07T19:56:03+08:00，未结算。

## R1—R3与交接

[人工指南](manual-check-guide.md)每批最多三项，写清窗口/目录/角色/动作/预期/停止反馈；[新空白聊天评审请求](independent-review-request.md)一次给出目录、参与边界、规则/源码/证据与返回位置。最终环境已预检，补查按变化影响说明复用证据。三条行动已进入in-progress，实际指导效果和本人感受仍空，留2.4闭环及第二轮回顾检查。

本聊天只做顺序开发自检，未冒充独立评审。按用户要求在review交付，未执行技能默认的子agent评审、标done或Git提交。后续只进行本故事独立评审和本人检查，不启动2.3。
