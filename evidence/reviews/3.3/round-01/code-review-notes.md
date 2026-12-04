# 故事3.3独立源码核对记录

本文件记录静态路径核对；最终结论和实际执行结果见report.md。2026-12-04，北京时间。独立评审聊天未参与开发；全程顺序，无子agent。沿已安装bmad-code-review的差异、边界、验证缺口和AC视角执行；用户明确禁止并行、凑发现数量、修复和状态/Git写入，故不采用技能的这些默认动作。

## 真实范围

已完整读取根AGENTS.md、项目规则主文和独立请求，读取正式3.3全部17项AC、实施规格、D-112/113、PRD相关FR/BR/NFR、架构AD-1—7与技术/验证/运行契约、DESIGN及EXPERIENCE的页面/状态/确认/焦点/F7要求。按来源接续3.1的D-112批准后细化、3.2 AC14—17、第二轮计划、R1—R3原行动、3.2正式接受及R31-01/R32-01关闭依据。

HEAD/main=f67f00e97d501a09cc03d481ede99f36df998a75；暂存为空。独立重建26份源码/测试/工具差异和6份文档差异，含全部新增全文；source.patch 1694行，documents.patch 226行，均与交付原件同字节。318份源码、3份构建、32份变更、181份保护文件、17份既有排除项、514份开发证据指纹匹配。见fingerprint-audit.json。评审新增文件只置于本目录；既有四组日志/缓存继续排除。

## 逐项实现核对

| AC | 静态核对、测试实际断言与证据边界 |
| --- | --- |
| 01 | ManagementAdministratorsView.vue同页选原ID；ask('transfer')要求有效admin且非owner，actor来自已核对成员列表且role=head。普通dialog列双方账号/profile/资格/角色/保留影响/无单方撤回；cancel不调用POST。测试断言六字段原快照及重复点击；真实Edge检查四宽度、Tab/Escape和零POST。 |
| 02 | administration.transfer在transaction内require_scope('head')，data.transfer_head只有固定slot1的account_id与version+1的UPDATE；result在with退出提交后返回。不写accounts或其他业务表；assert_transfer_only对所有业务表逐行比对。 |
| 03 | 严格字段集合、正整数且不接受bool；head版本与目标资格/角色/两序号同事务读取；本人、无效目标、缺失账号分别409/404；失败无写。不授资格、不任命、不套新快照重放。 |
| 04 | require_scope调用current_account核auth_version，identity按数据库当前active/admin/head推导；读取也在同一只读事务授权。新head blueprint与CSRF统一注册，响应白名单/no-store；12身份测试有共享正向对照，原H合法共享/admin能力单列。 |
| 05 | 成功不改双方auth_version或demotion_seq；原Cookie核实即admin/head，无identity_notice。App/router清旧P12并去许可P09，P09保留P10/P11；新B可实际任免。并非admin→member，不能套降级或改密提醒。 |
| 06 | 0004迁移原字节未动，固定slot CHECK/PK、非空外键、有效指向/防删/防降级撤销trigger保留；正常启动和请求require_head检查唯一合法归属。bootstrap已有head拒覆盖，重启核最新B；故障副本删trigger仅用于损坏启动负例，不作为交接路径。 |
| 07 | 同/异目标与两种胜者共4项，复用overlap的独立客户端/连接/线程/屏障和trace；第二BEGIN确在首个COMMIT前进入；最终200/403、版本只+1、第三连接全量比较。不是顺序调用或BUSY算通过。 |
| 08 | appoint/demote/demote_target两序实际调用API；真实H→B→H后旧任命/降级/交接均HEAD_VERSION_CONFLICT，失head期间403。先合法提交的任免保持，没有单方撤回。 |
| 09 | 目标实际降级先提交使交接409、H在任；交接先提交使原H旧降级403，B受保护。第三连接核角色/序号/归属与原登记，角色变化各按其原提醒分支。 |
| 10 | waiting_target资格周期实际降级→撤销→原申请→重审→再任命；另有不撤销的纯降级/再任命。两序号阻断显示状态恢复后的旧请求；新快照可成功。真实profile/Mock换邮箱/改密三个分支保持目标稳定ID/资格/角色与登记。 |
| 11 | 实际改密和交接取锁两序断言401或交接保持；七类普通管理与三类本人写入×双方×两序共40项，都是原服务入口且不依赖head.version。 |
| 12 | three_states以真实本人结束、停用/启用、再登记形成双方三类记录。交接全字段保持；本人更新/结束/新建、同人重复/多人同台与他人操作拒绝均有断言；旧终态逐行保持。 |
| 13 | 完整F7两分支先收尾/未收尾，真实交接→新B降级原H→另行撤销→重申/拒绝/补正/获批只member。直接降级head、撤销admin均拒绝，三类记录/profile稳定；未以fixture替代联动。 |
| 14 | 更新前/更新后提交前RuntimeError，以及IntegrityError分别检查500/409且全表回滚；独立持锁503 DATABASE_BUSY。transaction只显式COMMIT一次，异常ROLLBACK；teardown回滚未结事务并close，数据层不提前提交。 |
| 15 | administration以operation/epoch/owner/targetID隔离旧响应；成功明确校验head.version+1及双方ID/角色和目标序号。未知先auth.check，失head后不读候选、不倒推超时经过；pending与旧finally按操作归属，不阻塞当前操作。共享旧响应经原身份代次及模型guard丢弃。 |
| 16 | 复用Vue转义、原CSS tokens、native dialog、Tab圈定与可用控件返回。head-transfer-result只含原操作者的内存文字；独立focus ticket消费一次，键盘/指针/生命周期/换账号/当前焦点保护保留。R31旧收尾与R32旧ack的实现未被放松；开发同版矩阵可复用。 |
| 17 | 后端连续链覆盖F7/E1-R1—R4适用段，浏览器两模式原会话及最新归属重启、第三连接对应。后续全系统清单明确FR/NFR/恢复复现/现实参与等剩余义务，没有把本故事自检或技术回归计成人工接受/全系统完成。 |

## 调用及验证缺口分流

- head归属变更没有另建账号级最高角色/权限版本；D-112的revocation_seq与demotion_seq职责保持。普通任命不增序号/归属版本，交接只增head.version。
- 旧成功结果与当前权限分开：POST明确结果可作为提交事实，随后本人context决定当前入口；无权后不再读候选。未知分支不能从当前head推断哪次请求完成。这一边界有模型和真实Edge断言。
- App.vue:9—21在旧导航finally释放noticeRouting后接续最新去向，开发修前bundle确有失败记录。原两模式最终矩阵覆盖降级后撤销；本评审另外准备“仅降级”和“降级后撤销”两模式独立探针，结果另记录，不能以代码推断替代执行。
- 当前确认到许可P09的焦点ticket与一般action-focus分开；票据cleanup不改变active值，消费前校验用户活动/生命周期/账号/当前焦点，新旧ticket按对象身份取消，旧finally不能取消新ticket。前端10项新增焦点用例真实执行模型分支，真实页面另有明确焦点及晚响应断言。
- test_administration_demotion_continuity将未交付404更新为当前权限403，是新入口授权接续；仍检查无权无data，没有删除原降级保护。

## 开发验证谱系

开发backend-regression-01是390实际通过：100新增+290既有，含NFR-2三类30轮；backend-collect-only-01是1099仅收集。709当时未重跑，Git六项另行排除。最终后端107份源码/测试摘要与390运行时保持；运行后发生的App/交接焦点改动是前端变化，不能据此虚称当时全仓同版，亦不否定后端结果。

frontend-final-03实际619通过，原583加新增36；旧609/专项72不再累加。构建同版；最终交接两模式各19、后退共享各4、原角色焦点两模式各17（共34）、旧ack各9、降级各16及各自重启。原改密是两模式真实浏览器及服务重启持久化，不凭不存在的edge-restart.log声称另跑浏览器重启脚本。当前各指纹与结果结构见developer-evidence-audit.json。

## 保留项

D22-01继续medium/defer/open；原六项模块含隔离git add/checkout-index，本轮禁止执行。固定0006_probe.sql仍与0006_servers重号，影响未来升级探针及真实检出验证门禁；不影响本次交接应用事务，也不能以本地摘要相同或pytest排除后通过放行相关门禁。

O26-01继续open/root-cause-unknown。历史间歇身份核实异常尚无根因；成功回归只能证明受控路径/恢复，不证明历史问题消失。保留可用性风险，若复现须采集脱敏context网络/HTTP/解析、request_id和生命周期，不自动重放写操作。

R1—R3仍in-progress；指南已具体化、机器预检和新聊天交接已提供，本人效果不代评。人工0/18/接受空、19条149点、原生review/规格in-review保持。实验A观察至北京时间2026-12-07 19:56:03；全系统门禁、最终最新head备份恢复/干净复现/现实参与/外部价值与课程要求另验。
