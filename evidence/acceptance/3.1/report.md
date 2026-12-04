# 故事3.1开发自检报告

日期：2026-12-04，北京时间。范围：任命有效成员为普通管理员；开发自检交付review，尚未进行新聊天独立评审、A人工验收或明确接受。累计仍17条128点，余3条34点；3.2/3.3未开发。本文不表示全系统或外部用户价值验收通过。

## 真实代码基线与交付

项目根`D:\UserData\Documents\ChatGPT\软件工程项目`；分支`main`；完整基线及HEAD均为`158e915b3b7ca58f1384b9f9aef3e52a13867cf2`，标题`feat: re-enable original server without restoring old registrations`。本次实现是未提交工作区，不以HEAD冒充新源码。

[基线/初始工作区/排除与保护指纹](baseline.json)、[用户规格批准及冻结块指纹](spec-approval.json)、[完整源码差异](delivery/source.patch)、[文档差异](delivery/documents.patch)、[源码/新增文件/构建/基线/索引清单](delivery/manifest.json)、[本次证据指纹](delivery/evidence-manifest.json)。没有ZIP、递归封存或复制旧故事证据。用户列明的四类本地项保留并排除交付；没有未经说明的旧变动。

## 实现结果

- head专属`GET /api/management/administrators`、`GET /:id`、`POST /:id/appoint`；读取同快照授权，写事务BEGIN IMMEDIATE后复核当前会话/active/head及归属版本、目标active/member和revocation_seq/demotion_seq。字段白名单，409/401/403/422/503分别表达，错误不带对象资料，敏感响应no-store。
- 唯一业务修改为原目标`accounts.management_role=admin`；不递增登录/提醒计数/head版本，不动资格、申请、profile、密码、邮箱、清单或登记。数据库结构及原八份迁移不变，bootstrap原路径保持。
- P09只有head显示角色与交接入口，独立P12同页选目标、普通确认/取消。只开放本故事任命能力。身份核实清旧敏感内容；原ID未知结果核对、目标/身份代次、已有目标序号和已核实角色保护晚响应；悬挂写/读可显式GET恢复。焦点用当前交互代次保护，旧异步处理不抢新操作焦点。
- 真实任命后目标原member会话核实即为admin，可实际审核/资料维护/撤销普通成员/清单新增修正及停用启用；仅能维护本人登记，不能任免/交接或直接撤销管理人员。真实注册/CLI/审核/登记业务建立正常前置，角色fixture仅限未来变化的隔离反例。

## 自动检查、运行与范围

| 证据 | 实际结果 | 口径 |
| --- | --- | --- |
| backend-target-01.log | 41通过、1失败 | 新联动用例把既有有效成员重申拒绝误写409；原接口按契约403拒绝，修正测试预期，非放松产品边界。 |
| backend-continuity-02.log | 1通过 | 完整三类登记/原会话/身份维护/本人边界/重启；修正预期后重跑。 |
| backend-all-01.log | 932通过，0失败 | 当时适用全套；排除整个test_git_checkout模块六项。测试隔离未触及个人配置/数据库/网络。 |
| backend-real-reset-03.log | 14通过 | 追加真实找回与任命两种实际取锁次序；共用文件库、独立请求/连接及SQL重叠追踪、第三连接核对。原12项也在此重跑。 |
| backend-continuity-04.log | 2通过 | 原完整联动重跑，另加真实新任admin撤销普通成员→停用含遗留共同关闭→启用→本人新登记。 |
| backend-collect-final.log | 收集935项 | 最终去重覆盖为932+3条新增；不声称最终再跑全套935。新增/改动测试均已有通过执行，无未执行用例算通过。 |
| frontend-target-01.log | 21通过 | 初始状态机定向检查。 |
| frontend-all-01.log / frontend-all-02.log | 538通过 / 最终540通过 | 最终追加真实createAuth/页面同步监听及其他目标旧列表防倒退；包含原身份/资料/清单/登记全部前端回归。 |
| build-01.log / build-02.log | 均构建通过 | 产品修正后build-02为最终构建。 |
| runtime-01/ | 失败保留 | Edge发现身份核实过渡清空被当成失权，页面重复核实停滞；详见失败历史。 |
| runtime-02/ | 两模式及各自重启通过 | 修复后正常任命及原会话管理、未知/悬挂/旧页/改密通过。 |
| runtime-03/ | 两模式及各自重启通过 | 增补旧member读取防倒退、悬挂GET恢复、切目标晚响应及焦点保护、失效身份在途读取不回填。 |
| manual-preflight-01/ | 工具导入失败 | stdin入口缺scripts搜索路径，未执行预检或任命；独立保留失败记录。 |
| manual-preflight-02/ | 首版人工副本预检通过 | 新人工副本源码/迁移/构建一致，甲仍member、乙pending、三类登记保持，机器前置不是人工通过。 |
| manual-prepare/start/stop-01.log | 首版新副本限定启停通过 | 仅本工具所核对PID；最后停止，数据库保留，没有任命人工目标。 |
| backend-final-05.log | 最终90项通过 | 完整差异自检把profile参数化SQL读取归入数据层，语义不变；按影响重跑全部3.1和原bootstrap，未机械重跑原全套。 |
| runtime-04/ | 最终两模式及各自重启通过 | 最终数据层收整后的源码，前端仍build-02；覆盖runtime-03全部行为。 |
| manual-preflight-03/ | 最终新人工副本预检通过 | 最终源码/迁移/构建相符，甲仍member、乙pending，旧副本保留；start/stop-02已限定停止。 |

Edge实测`Edg/158.0.4370.45`，Windows稳定版二进制以headless模式执行真实CDP/Cookie/UI；1280×720 CSS像素、deviceScaleFactor=1，另1440/900/640宽度。开发用Vite代理，演示用最终构建同源；两模式独立新虚构库及浏览器配置，各自重启后角色/业务状态完整相等。截图只支撑可见界面，操作、请求与第三连接另有证据，A可见窗口亲手操作仍待独立评审后。

Python/SQLite/锁版本见runtime-04/results.json及各命令的源码指纹，沿项目Python3.14.5/SQLite3.50.4和已锁依赖；无依赖升级。测试使用临时文件库、真实迁移/外键/CSRF、MockSMTP；真实邮件0，个人数据库/个人凭据/AutoDL操作0。

## 逐AC证据

以下均为开发自检证据，不代填独立评审或人工结果。正式断言以epics完整AC-3.1-01—15及D-112为准。

| AC | 前置、实际动作及结果 | 主要证据 |
| --- | --- | --- |
| 01 | 真实审核active/member；P09→P12、选原ID、普通确认、按钮取消/Escape零POST，完整平台关联与前后角色/职责展示。 | runtime-04两模式edge/results.json、confirmation-*.png；前端取消/快照测试。 |
| 02 | 任命前后第三连接逐字段比较；仅目标角色改admin，账号ID、资格、资料/凭据/计数、head指向/版本、服务器及登记保持。GET只读，重复409。 | test_only_role_changes_original_session_management_and_readonly；backend-all-01.log；runtime-04 before/after-appointment.json。 |
| 03 | none/pending/rejected/revoked/重申/已admin/head/不存在，旧head版本/目标两序号拒绝；409或404无写。真实撤销重申重审后旧任命拒绝，新快照才可任命。 | test_invalid_target_old_snapshot_and_missing；test_real_revoke_reapply_reapprove_rejects_old_appointment；backend-all-01.log。 |
| 04 | 甲任命前已登录；真实P12任命后原Cookie切回核实成为admin，实际审核乙及新增清单；无P12入口/权。 | runtime-04两模式；test_only_role_changes_original_session_management_and_readonly。 |
| 05 | 真实共享登记/资料与有效读取对照；匿名、none/pending/rejected、撤销重申、member、真实admin、真实改密旧登录均不能读取/写角色管理；CSRF/额外字段拒绝无数据/写入。 | test_nfr1_roles_current_permissions_and_no_details等，backend-all-01.log；前端未核实/错误测试。 |
| 06 | 同库独立请求/连接与屏障，SQL BEGIN先于另一COMMIT；同目标一次成功另409，异目标各成功，head版本不增；第三连接核对且连接已关闭。 | test_real_overlapping_requests_both_orders[same/different]；backend-real-reset-03.log。 |
| 07 | 与真实1.6撤销重叠两序：撤销先则任命409、保持revoked/member；任命先则旧撤销403、保持active/admin。 | 同文件revoke两序；原ID/关系快照、第三连接及SQL追踪。 |
| 08 | 实际找回改密与任命重叠两种取锁顺序；改密先则旧任命401，任命先则保存保持。隔离合法head归属往返/目标角色周期防旧快照，明确非正式交接/降级。 | test_real_reset_and_appointment_overlap_at_write_lock两项；test_waiting_rechecks_snapshot_and_real_password_reset；backend-real-reset-03.log。 |
| 09 | 原API建立真实未结束/self/server_disabled；任命前后完整保持，再做关联核对、Mock新邮箱验证/找回；旧Cookie失效，新密码同ID/admin，当前共享资料正确、登记逐字段不变。 | test_true_appointment_three_states_identity_own_boundary_and_restart；backend-continuity-04.log；Edge三类原记录/重启对照。 |
| 10 | 新admin真实本人更新→结束→新建/重复；他人ID更新/结束403；多人同台、旧终态保持；本人结束提示实际释放责任沿既有界面。 | 同上；最终全套含NFR-2原三类各10轮测试，任命竞争不替代该30轮。 |
| 11 | 真实admin审核/核对关联/撤销普通成员合法；撤销head/另一admin/自己403，角色接口403、重申403、审核/资料夹带角色拒绝；既有管理保护继续。 | 两个continuity用例；backend-continuity-04.log；Edge真实原会话审核与角色/资格拒绝。 |
| 12 | 更新角色后提交前注入故障500，完整角色/业务快照回滚；独立连接持锁超时503 DATABASE_BUSY，重测合法任命成功。唯一最外层提交、finally回滚/关闭。 | test_csrf_query_busy_fault_rollback_and_retest，backend-all-01.log；竞争连接关闭核对。 |
| 13 | 真实写已提交但响应丢失，仅GET核对当前事实；悬挂写/GET可恢复，旧member结果不倒退admin，切目标晚成功/失败不覆盖，失效身份响应不回填。 | frontend-all-02.log中23项本故事测试；runtime-04两模式最终六组检查。 |
| 14 | 四种宽度、完整长平台标识/换行、Tab循环/取消/明确确认、防重复、进出焦点、切目标旧处理不抢焦点；身份核实失败清内容并可恢复，敏感no-store、转义/无持久存储新增。 | runtime-04两模式截图/操作及状态；已用view_image检查1280截图；前端状态机/真实createAuth测试。 |
| 15 | 两模式真实任命→原会话分担→本人登记边界，独立新虚构库，正常启动/各自重启/状态完整相等；原迁移及bootstrap保护全套回归。 | runtime-04/results.json及两模式restart.json；backend-all-01.log；人工副本预检与delivery指纹。 |

## 排除、影响与未来义务

- `backend/tests/test_git_checkout.py`整个模块原六项未执行，其内部会git add/checkout-index，本任务禁止暂存。D22-01固定0006_probe重号仍medium/defer/open；指纹/测试通过不能代替真实checkout、原库检出或未来迁移探针。原迁移字节不变。本轮没有借排除修复或关闭该债务。
- O26-01仍open/root-cause-unknown，不因本轮身份恢复通过声称旧间歇现象根因已解决。
- 正式降级/交接及其真实角色/归属周期仍分别3.2/3.3；本故事隔离状态反例不算这些业务完成。E1-R4仅接任命段。完整F7、最终全系统NFR/外部效果和现实管理者参与仍待相应阶段；真实邮件不在本次任务授权内。
- R1每批最多三项并给目录/角色/动作/预期/不符停点，R2预检且说明补查原因与复用证据，R3给同目录新空白独立评审聊天准确请求及返回当前开发聊天位置；行动继续in-progress，不补造效果评价或零重复。
- 实验A继续观察至2026-12-07T19:56:03+08:00，不提前结算返工数。未修改规则/锁/迁移、不暂存提交推送、不开始3.2、不关闭史诗或冲刺。个人分钟/等待缺测留空。

下一步：按[independent-review-request.md](independent-review-request.md)在同项目目录开新空白聊天独立评审；通过后回本开发聊天，再按[人工指南](manual-check-guide.md)三项一批开展。当前人工记录为空，不能标done。

最后差异自检已通读完整源码/文档差异，profile读取SQL已按PC-02归入数据层；最终90项、runtime-04及新人工副本预检通过。默认git diff --check将Windows CRLF新增行报告为尾随空白；按命令级core.whitespace=cr-at-eol核对通过，不修改Git配置/规则或既有历史换行。该工具检查过程另记final-checks.json。
