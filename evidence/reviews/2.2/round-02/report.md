# 故事2.2第二轮独立复验：通过，两项关闭

日期：2026-12-01，北京时间；最后一轮指纹/结果核对时钟观测为17:57:14，不作为工时或消息精确时间。

**本轮修复复验通过：R22-01、R22-02按原编号关闭，未发现新的待修问题。D22-01继续defer；原Git检出六项仍未执行。** 故事仍review，A人工操作及明确接受仍待，不标done、不增加已接受点数，不开始2.3。

本聊天为产生[首轮“需修改”报告](../round-01/report.md)的原评审聊天，未参与开发修复。首轮只在独立评审目录制作过复现/诊断副本，未修改产品或主工具；本轮同样没有修改产品、测试主目录、原工具、实施规格或冲刺状态。使用已安装bmad-code-review的上下文/边界/验证/验收核对与分流流程，按A要求由当前聊天顺序执行，不启动子agent，不凑缺陷数，不执行默认done/提交或再次请求修复权限。

## 按原编号关闭

| 编号 | 原问题及修复核对 | 本次独立实测 | 结论 |
| --- | --- | --- | --- |
| **R22-01** | `frontend/src/usage-registrations.js:56—70`新增read包装finally；只有未dispose、仍是当前operation/target且内容仍idle/loading时转error并清内容，复用P07现有重试按钮。`readVerified`继续核验当前账号/资格/epoch/目标，不恢复过时数据，也不增加POST重放。 | 前端321项含真实createAuth/组件同步watch的7项新回归，覆盖双context两种完成次序、网络/撤销/SESSION_RESET/换人、保存前打断。原Edge入口两次独立运行，各在demo/development完成focus及pageshow交错：显示明确重试、无旧登记/创建按钮、登记POST为0，键盘重试后读回原ID。另独立增加7项GET/POST在途检查，全部通过。 | **closed**。原永久加载已变为明确可重试状态，恢复及旧响应/权限保护符合AC-01/10/13与PC-08/13。 |
| **R22-02** | `scripts/verify_usage_registration_edge.mjs:184—200`点击提醒确认后等待弹窗关闭、identifier存在及fieldset可用，再调用原login。真实logout响应闸门未释放时必须仍不可操作；释放后才继续。导航helper等待旧文档marker失效、新文档complete及SPA标题，导航错误继续抛出。 | 两次均执行**当前原入口**，没有使用首轮诊断副本。demo/development及各自重启全部exit0；原Tab到密码/提交断言、原ID保持、无资格页面/API、后退/失权/未知一次POST等断言继续执行。两次均经过提醒确认闸门，未复现首轮Tab失败。 | **closed**。等待依据可观察状态及响应闸门；没有跳断言、改Cookie或新增任意sleep来掩盖时序，符合AC-13/14/15与PC-15/16。 |

关闭证据包括[前端日志](frontend.log)、[两次独立原入口](runtime-01.log)/[第二次](runtime-02.log)、[汇总核查](evidence-audit.json)。首次实际Edge的[重试页](runtime-01/demo/edge/overlap-retry-focus.png)和[确认仍在途页](runtime-01/demo/edge/notice-confirmation-pending.png)已读图：前者有清楚重试按钮，后者表单处于不可操作状态。截图辅助说明页面，关闭结论同时依赖实际操作、响应计数及读回断言。

### 独立补查GET/POST在途边界

[评审专用7项检查](inflight.test.mjs)使用真实createAuth及与ServerDetailView相同的同步watch；可控Promise只控制响应先后，不替换授权状态机。全部通过，见[inflight.log](inflight.log)：

- 较旧详情GET晚于新一次同目标读取返回，不能覆盖较新的本人结果。
- 详情GET在途时撤销或SESSION_RESET，旧数据均不回填，创建继续禁止，身份提醒按原原因处理。
- POST在途时同人focus核实，旧POST响应丢弃后通过GET核对已保存记录，POST总数保持1。
- POST在途时撤销或SESSION_RESET，旧保存结果不回填，无自动重放。
- dispose之后的晚GET不产生重试状态或恢复内容。

新增finally的当前operation/target/dispose条件没有覆盖后来操作的正常结果；error状态本身不授予共享访问。unknown、换目标/换人及草稿规则由既有前端测试和真实Edge路径共同复验，未改用“所有403都表示撤销”。

## 基线、完整差异与保存核对

完整重读根AGENTS、project-context、修复交接请求/report/preflight/manifest、首轮报告；回查正式2.2、technical-contract、verification-plan及UX提示/状态/旧页/焦点契约。原技能配置/定制重新解析，没有prepend/append/persistent facts额外步骤。旧冻结文字仍按历史处理；当前1.7/2.1已接受，2.2为review。

- 真实HEAD/基线均为`cd620e756c4252d56ad210e646dbf7bedfcd3fec`，main。真实修前工作区由preflight及`before/`保存，不将HEAD当修前产品版本。
- 当前196个源码/依赖/测试/工具路径、3个构建、37个累计变更路径全部逐文件大小/SHA-256匹配新交付。累计32个源码/测试/工具变更含17个未跟踪新增文件，新增测试未遗漏。
- 195个修前源码指纹及修前3构建与首轮delivery一致；相对修前仅四个源码/测试/工具增量：`frontend/src/usage-registrations.js`、新增`frontend/tests/usage-identity-overlap.test.js`、`scripts/usage_registration_edge_helpers.mjs`、`scripts/verify_usage_registration_edge.mjs`。各旧文件保存全文与首轮指纹相符；全部修复内容及调用上下文已逐项阅读。
- 独立从HEAD及当前磁盘重建完整累计`source.patch`（2174行）、`documents.patch`（230行），从修前已保存全文重建`repair.patch`（254行），三者均与交付逐字节相等。完整累计差异中未变化部分沿用首轮逐内容评审，本轮核对重建一致性并回读所有新修复差异。SHA-256分别为`dced080a90b4b9b9730360ae5210d68e1f6bacf279635d0df69d41ad3674a46e`、`489930600d9078f90a559310308ff013c5e04b1263bb836d49f95c5c41f072c3`、`31c22a6950d803c8b585ecee18ad921a51c2847e899d914d416347757ffdaa19`。
- 后端app/测试/0001—0008迁移、依赖和相关授权客户端与首轮同字节；规则、锁及旧迁移保持基线原字节。构建后最终核对仍匹配修复交付。
- preflight登记的415个旧证据（包括首轮报告、原交付及失败历史）及修复交付195个证据文件逐文件核对一致。首轮报告SHA-256仍为`cb5df3c7c5ce99eb228e38f81eae4e82ff7bc885f85b32552c3539a78da0eb1a`，未覆盖首轮“需修改”。
- 主仓库索引前后仍为`e0a8ae193dc896b34a83216c477a6e160d0cd951ad1569627269d4ae1e09e15d`；暂存差异为空。没有暂存/提交/推送或分支操作。

独立核对脚本及逐项记录：[scope_audit.py](scope_audit.py)、[首次](scope-initial.json)、[最终](scope-final.json)。这些检查同时核对原失败文件，未只相信manifest的通过字段。

## 本轮实际执行

所有命令均显式在`D:\UserData\Documents\ChatGPT\软件工程项目`运行；没有把本次界面提供的visualizations目录当项目。只使用新虚构临时库、独立浏览器配置、MockSMTP、真实迁移/外键/CSRF。未读取个人配置、库、凭据，未发真实邮件。运行工具结束时停止专属应用/开发服务并清理临时应用库，没有操作个人服务。

| 本轮命令 | 实际结果 |
| --- | --- |
| `uv run --frozen python evidence/reviews/2.2/round-02/scope_audit.py` | 首次及最终exit0；[首次日志](scope-initial.log)、[最终日志](scope-final.log)。 |
| `npm.cmd --prefix frontend test` | exit0，**321 passed、0 skipped**；[frontend.log](frontend.log)。包含开发新增7项，不能另加成328项前端主测试。 |
| `npm.cmd --prefix frontend run build` | exit0；[build.log](build.log)。当前构建文件为`index-DXf3J9Gw.js`等，最终摘要匹配新delivery。 |
| `uv run --frozen python scripts/verify_usage_registration_runtime.py --output evidence/reviews/2.2/round-02/runtime-01` | exit0；[总结果](runtime-01/results.json)，demo/development各自完整Edge流程及同库重启通过。 |
| 同原入口，输出改为`round-02/runtime-02` | exit0；[第二次总结果](runtime-02/results.json)，再次完整两模式及重启通过。原脚本未改，没有失败后换诊断脚本。重复执行针对原间歇时序问题，不将重复数量相加为额外业务覆盖。 |
| `node --test evidence/reviews/2.2/round-02/inflight.test.mjs` | exit0，独立评审补查**7 passed**；[inflight.log](inflight.log)。这是评审目录中的额外检查，与主前端321分开报告。 |
| `uv run --frozen python -m pytest backend/tests/test_usage_registrations_continuity.py -q -s` | exit0，**3 passed**；[backend-continuity.log](backend-continuity.log)。真实登记下撤销/重申/拒绝/找回不恢复/补正重审，以及member/head核对关联/Mock换邮箱/改密/旧Cookie/双入口/重启实际重跑；隔离汇总无个人文件/库/网络阻断尝试。 |
| `uv run --frozen python evidence/reviews/2.2/round-02/evidence_audit.py` | exit0；[日志](evidence-audit.log)、[结构及过滤证据核对](evidence-audit.json)。 |

实际Edge为158.0.4370.45。每次每模式均有49项NFR-1页面/API检查，包含有真实登记/profile/邮箱的有效正向对照及7类无资格身份，零泄露；完整名转义、两种预计、具体时区/到时不改时间、未知一次POST、失权/后退/新密码回原记录、原键盘Tab/Enter及1280×720/100%、1440/900/640窗口断言继续执行。两模式重启核对原ID和第三连接全状态保持。工具生成JSON中的`independent_review=false`沿用开发工具元数据，本报告说明本次实际独立参与关系；没有依据该字段宣布或否定测试结果。

### 本轮未重新执行及复用范围

没有重跑后端599全量、开发172影响集全套或NFR-2三类30轮。本轮后端实际执行仅上述3项，不借开发172写成本轮独立172。创建服务、数据层、事务/约束、迁移、后台测试和锁均经指纹确认同字节，复用首轮独立[599项日志](../round-01/session-02/backend-regression.log)、[真实30轮](../round-01/session-02/nfr2-independent.json)及其逐轮核查；也复核开发修复后的172项记录，但不重新计数。

本轮变化仅详情读取终态和验证驱动，未改变请求的创建数据/授权或并发路径；本轮真实Edge还验证重复原行、多成员同台和无重放。无新增后台失败或疑虑要求无故扩大重跑范围。先前30轮结论仅为既有创建规模证据，不相加为60/120轮，不宣称全系统NFR完成。未来若后台、迁移或业务路径改变，按影响重新执行。

## Git六项与D22-01：继续保留缺口

本轮**原`backend/tests/test_git_checkout.py`六项未执行**，既未默认通过，也未混入测试数量。原helper会在临时仓库`git add/checkout-index`；本次保持不暂存边界。固定`0006_probe.sql`与现有0006重号的问题仍未修，**D22-01保持medium/defer，未关闭**。

本轮读取并独立核对首评和repair-01两份无索引脚本与结果：脚本文本除ROOT层级及换行外一致；每场景当前0001—0008源摘要匹配磁盘，保护场景的blob/过滤后摘要保持LF，无保护负对照确有CRLF变化；方法实际执行hash-object clean/cat-file --filters smudge，代码断言临时仓库无index。六场景包括3种autocrlf保护、无保护拒绝、输入CRLF/实际内容变化拒绝validate/upgrade/启动、动态0009升级及v8备份。结果核对详见[evidence-audit.json](evidence-audit.json)。

这些Git/SQL相关源码本轮未改，已有两次补验同版本，可复用；本轮没有第三次重复执行六场景，不冒称本轮新跑或原checkout-index通过。剩余义务仍是以后在明确允许隔离仓库暂存的任务中适配探针编号并执行真实索引检出路径。替代机制证据与这个缺口分别保留，D22-01不阻止本次两项修复技术关闭。

## 失败历史及当前适用结论

本轮独立实际测试/运行没有失败，所有新结果另存round-02。下列真实失败保持原字节：首评两次Tab失败和永久加载复现；repair-01模型修前`idle != error`、原Edge再次Tab失败、runtime-after-01对清理期间弹窗常开的错误假设、runtime-after-02在development rejected/P08导航白屏超时。其最后一项的底层原因仍未独立确定，不倒写为已定位产品缺陷；新文档同步避免旧页满足断言，本次两次原入口未再现。原样失败没有被删除或改为通过。

本次关闭直接补齐AC-01/10/13读取恢复及AC-13/14/15验证流程缺口；其他适用AC结合首轮同字节证据及本次前端、浏览器、前序联动结果复用。完整他人共享计划/撤销遗留提示留2.3，真实终态/更新/结束/停用/启用留2.4—2.8，角色任免/交接和E1-R4留史诗3；不提前开发或假报未来联动通过。

R1—R3的指南/环境版本/原聊天交接落实保持，实际指导效果仍待A反馈，留2.4闭环及第二轮回顾检查，不因本次通过关闭三条行动。A人工十五项及明确接受均未执行；后续请将本报告带回原开发聊天，按已核对的最终源码/构建及新虚构环境接续本人检查。当前没有已发生的人工批次需要声称“重做”。

实验A仍观察至2026-12-07T19:56:03+08:00，未结算；本次是尚在review的2.2修复复验，不计实验故事done后返工，不改其首评/修复/接受历史。没有操作个人库、真实邮件、Git索引或开始2.3。

本轮原编号关闭状态另存[findings.json](findings.json)，首轮报告保留“需修改”；故事和冲刺文件仍保持交付原字节。该技术结论供A返回原开发聊天继续，不代替A人工接受或教师验收。
