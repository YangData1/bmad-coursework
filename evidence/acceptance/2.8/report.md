# 故事2.8开发自检交付

规格批准：2026-12-03（D-211）；交付整理：2026-12-04，北京时间。结论：**当前故事开发自检通过，规格in-review／原生review，待新聊天独立评审和A本人验收。** 不标done、不关闭史诗2、不开始3.1；累计接受仍16条120点，剩4条42点。AI自检、自动Edge及虚构环境预检均不代替A操作或接受。

## 基线与实现

项目根`D:\UserData\Documents\ChatGPT\软件工程项目`；分支main，完整基线及当前HEAD均为`f0019481dfc9ce5ebce3a5e920138982357058c4`，标题`feat: disable server and atomically close open registrations`。本地origin/main同指向，未联网刷新或核验在线远端。交付为未提交工作区，新增文件全文包含在完整源码差异中，不能只审HEAD或普通git diff。见[基线](baseline.json)、[完整差异/原字节指纹](delivery/manifest.json)。

后端新增`POST /api/management/servers/<原ID>/enable`，最外层唯一BEGIN IMMEDIATE后复核当前登录/active/management及原对象。严格白名单仅expected_version；合法已启用只返回ALREADY_ENABLED、不写；停用→启用的实际变更才核管理版本并只改原行enabled/version/updated_at。无登记写入、对象重建、资格或角色恢复、迁移或依赖变化。沿既有name精确唯一承担逻辑name_key，原ID/完整名/说明保持。

P11同页增加重新启用核对和普通确认/取消。提示管理员先在AutoDL人工核实、允许有效成员需要时新登记、旧终态不恢复、实验本人另行处理；软件不连接AutoDL，也不宣称资源恢复或空闲。身份/目标/操作代次、最高已知管理版本、旧终态及焦点活动保护共同阻止旧响应回填。未知只按原ID读取当前事实，不重放、不自动替旧确认换版本。跨操作通知在同页操作核对/保存后触发，普通清单刷新保留修正草稿/原版本，仍由服务端409处理旧提交。

角色任免/交接仍归史诗3；本故事明确角色fixture仅验证当前授权，不冒充真实角色业务。三类登记的身份维护使用实际已交付API，而非fixture替代。

## 真实执行与范围

所有命令从项目根使用既有锁定环境。包装入口`scripts/run_server_enabling_check.py`清除应用/SMTP环境，前端设空user/global npm配置及`.analysis`独立缓存；每项命令、退出码、时间、HEAD及源码摘要见同名`*-command.json`。没有安装/升级依赖，没有读取个人库、个人配置/凭据或发送真实邮件。pytest公共隔离从收集期生效，各轮受阻个人文件/数据库/网络尝试列表均为空。

| 执行 | 实际结果与证据 |
| --- | --- |
| 后端本故事首次针对性／修正重测 | 首次48通过/1测试设施失败；修正后[49/49通过](backend-target-02.log)，首轮原件保留 |
| 后端适用全套 | [888/888通过](backend-full-01.log)，原Git六项排除、不计分母；含全部原业务及NFR-2三类各十轮共30轮 |
| 收集后新增两项重申权限 | [2/2通过](backend-extra-01.log)，重申pending/rejected的新管理读取/启用及成员入口边界；未声称重新全套890 |
| 前端全套／构建 | 首次514通过/1模板权限失败；修复515通过；跨操作回归修复后最终[517/517](frontend-03.log)、[构建通过](build-02.log)，无跳过 |
| 故事2.8实际Edge | 最终[runtime-02/results.json](runtime-02/results.json)：demo构建同源及development Vite代理均通过；每模式8项悬挂/旧成功失败、跨动作旧停用、未知和身份失败恢复均实际操作；各自重启及完整库备份另路径恢复通过 |
| 受影响修正回归 | 原两轮失败保留，修复产品通知及既有脚本重复登录前置后，[第三轮两模式/重启通过](correction-regression-03/results.json)；保留旧草稿、旧版409、原ID本人更新/结束/新建、未知/悬挂及当前权限断言 |
| 原R26-01焦点回归 | [两模式各14项，共28项通过](correction-focus-regression-01/results.json)，当前/旧操作、后续输入、busy及实际DOM焦点保护 |
| 停用回归 | [两模式、各8晚响应及重启通过](disabling-regression-01/results.json)，共同关闭、自身/他台保持及当前授权 |
| A待验环境预检 | [新虚构副本启动/当前构建/原目标/取消不写/限定停止通过](manual-preflight/result.json)，地址8028；最终停止、前置完整保留，A人工结果为空 |

888加补查2形成当前890项去重覆盖；不是最后一次完整运行890。原包装脚本在命令结束时计算源码摘要，期间仅本故事测试新增两个重申参数/前置；已核对后端产品全字节从49项通过到全套及最终均未改，并重建原测试字节对照此前SHA-256。见[执行谱系、NFR-2和竞争审计](test-evidence-audit.json)。原command文件未回改，不把结束时摘要伪装成收集时快照。

实际环境：[environment.json](environment.json)；Python3.14.5、SQLite3.50.4、Edge158.0.4370.45、Node24.16.0及原锁定框架。Edge为Windows安装稳定版的headless CDP实际操作；基线1280×720 CSS像素/100%，另1440、900、640宽度。截图是全页采集，整张高度不是视口高度；键盘/Tab/Escape、焦点、请求计数及状态由DOM/CDP断言。截图不代替业务落库或A人工，也不宣称完整无障碍认证。

## 逐项AC证据

以下为开发技术自检，A本人结果全部空。正式原文仍以epics.md故事2.8为准，未削减断言。

| AC | 已验证结果及可核对证据 |
| --- | --- |
| 01 | P11原ID/当前版本、完整长名称、现实核实及影响；Escape/按钮取消零POST、确认固定原ID；无勾选/证明/名称输入。最终两模式edge/result.json及confirmation截图、server-enabling模型/实际模板测试。 |
| 02 | 启用只改原S.enabled/version/updated_at；全部其他业务对象和服务器数量/名称/ID保持，GET及重复不写。`test_original_only_old_fields_repeat_new_plan_and_old_requests`全量业务快照，runtime最终before/after-enable及after-repeat。 |
| 03 | 真实self及server_disabled含多人、最新计划、撤销遗留/head本人；启用前后registrations整行相等，原ID核对原因保留；无新条时P07暂无未结束登记，不称空闲。对应API、两模式after-disable/after-enable快照。 |
| 04 | 启用后创建不同ID的N，初始版本/时间/原归属正确；旧R更新拒绝、结束仅现状不伤N；同人重复不覆盖、另一成员同台成功。后端原ID生命周期及两模式after-new-N/after-old-requests/after-cycle。 |
| 05 | 新管理GET/enable，匿名/未申/待审/未过/撤销/两类重申/普通成员/重置旧登录分别401/403，无data或共享泄露；真实共享及head/admin正向；缺错CSRF/伪造恢复字段拒绝。全套及backend-extra-01、真实Edge当前权限/清页/no-store。 |
| 06 | 双独立管理请求同起/两序最多一次SERVER_ENABLED，后到ALREADY_ENABLED；合法重复目标态不改版本/时间/登记。真实文件库、不同线程/连接、BEGIN重叠、第三连接和关闭核对；忙碌另503。`ENABLE_CONCURRENCY`两项及原对象重复测试。 |
| 07 | 真实停用→启用后旧停用409；再次停用后旧启用409；当前版新确认才操作，每次只关闭当时新未结束，旧原因/时刻保持。后端cross_cycles及两模式真实多周期。 |
| 08 | 修正先/启用先的独立连接竞争两序，后到实际变更409；刷新当前版本手动再操作保持原ID/新资料/状态/全部登记，名称仍唯一。后端correct两序及两模式实际修正、修正回归第三轮。 |
| 09 | 独立创建先取得锁检查停用即拒绝无条；启用先提交才可创建N；再次真实停用只关闭新N，其他台和全部旧终态保持。后端create两序真实BEGIN/COMMIT或ROLLBACK轨迹和第三连接。 |
| 10 | 真正SQLite写锁等待期间隔离合法角色降级或版本变化，取锁后拒绝且完整快照仅含先行变更；真实1.9改密与启用两种锁序，失效先则SESSION_RESET，启用先则不追溯停用。请求连接关闭；两模式旧页失权/重置清内容。真实任免/交接仍史诗3。 |
| 11 | 原行enabled/version/time更新后及提交前两处故障500并完整回滚，全部旧登记/head保持；锁超时503 DATABASE_BUSY，无自动重试、无半启用，finally关闭。后端fault/busy测试及完整业务快照。 |
| 12 | 真实启用后old self/server_disabled及新未结束N，经撤销→重申→未通过→补正→再获批仅member、关联核对、Mock验证换邮箱/找回；三类登记整行不变，当前组别/邮箱正确、旧Cookie401，同库重启保持。`test_real_reapplication_profile_email_password_and_restart`。 |
| 13 | 已保存但响应丢失先未知、原ID仅GET核当前事实；身份核实网络失败保留数字原ID恢复，不反推历史；加载失败不报空。每模式8项GET/POST悬挂、S/T切换或返回同ID、旧成功/失败不能改变新busy/内容/焦点；旧停用晚于启用不倒退。最终runtime-02各late-*.json及unknown-current-facts。 |
| 14 | 当前权限直接限制dialog内容；实际Edge四宽度、完整名称/影响、Tab循环/Escape/取消和成功焦点、用户后续输入不夺焦点；Vue转义、不加页面/证明/勾选，敏感no-store、不进local/sessionStorage。517前端、最终两模式及原焦点28项。 |
| 15 | 两模式真实停用→取消→原ID启用→新登记/共享→旧请求/重复→修正/再停用/启用→新条；正常重启后原ID/版本/三类登记保持。SQLite backup先备份当前库、恢复另路径，比较全部表/完整schema哈希/外键/integrity/部分唯一/head，恢复副本正常启动/原账号及旧终态/重复拒绝/新登记成功，原库完整不改。各模式backup-restoration.json、edge/restart.json、edge/restored.json、restored-business.log。 |

备份/恢复只在本次`.analysis/review-isolated-*`虚构库执行；全部连接在备份前关闭，使用SQLite backup而非写入中复制。完整表比较覆盖账号/申请/profile/head、服务器、三类登记、迁移及邮件流程表；公开报告只给敏感字段整表摘要，不输出密码哈希/验证码摘要/能力或配置秘密。源/备份/恢复绝对路径在新证据中，运行结束这些临时验证路径已随临时目录清理；不将临时数据库作为个人库操作或交付含秘密的二进制。A专用副本另外新建并保留，不混用测试副本。

## 失败、影响与排除

[失败历史](failure-history.json)逐项保留：DEV28-T01并发设施拒绝分支屏障、DEV28-F01模板当前权限保护、DEV28-F02清单刷新过早锁住旧草稿、DEV28-T02旧浏览器脚本对已登录账号重复登录。对应失败日志、诊断及修复后新轮均保留，没有回改首轮结果；后两项原因已核实，不能并入或据此关闭O26-01。新增断言未削弱原契约；旧回归脚本仅删一次多余登录，不改产品登录/路由/授权。

Git原六项继续**未执行、不计通过**，D22-01 medium/defer/open：临时仓库git add/checkout-index超出本次边界且固定0006_probe与现有0006_servers重号。摘要/原过滤探针不能替代真实索引检出。历史迁移测试本次适用者已实际运行通过，没有沿用前序失败时的旧排除。规则、全部迁移原字节、锁及Git索引均按基线复核保持。

P07及后端登记层未改的同字节完整旧浏览器覆盖按[复用清单](reused-evidence.json)引用2.7开发/独立评审证据；本轮未重复完整2.2—2.5旧浏览器脚本。本轮已跑适用后端全套、前端全套及P07实际新登记/共享/旧R/周期路径；P11因变动另跑修正/停用/焦点两模式。没有把引用当新实跑，没有复制旧证据到本目录。

## 交接与未决义务

[新空白独立评审请求](independent-review-request.md)明确同一项目绝对目录、参与关系、完整差异/新文件和返回本开发聊天位置。按用户要求只做顺序开发自检，不执行技能默认并行评审层、发现数量下限或自动done；本聊天不能冒充独立评审者。源码差异与证据指纹齐备，不生成ZIP或递归封存，不暂存提交推送。

[人工指南](manual-check-guide.md)每批最多三项，给出目录/终端/虚构角色/完整命令或点击/预期/不符停点；[预检](manual-preflight/result.json)说明当前版本、前置、8028地址及限定启停。[人工记录](manual-acceptance.md)全部未执行，待独立评审通过后回本聊天逐批带领。不要在已有预检副本上重复prepare，也不要把AI预检记为A检查。

O26-01 open/root-cause-unknown，原现象和指导澄清历史保留；若再现需保留context错误/request_id及身份/焦点时序。R1—R3继续in-progress，不代填效果。实验A仍按原安排观察至**2026-12-07 19:56:03北京时间**，不提前结算。真实角色/E1-R4、全系统FR/NFR汇总、现实外部价值及课程门禁继续后续；本故事技术通过不宣布全系统完成。个人分钟/等待/消息准确时刻缺测，不补造。
