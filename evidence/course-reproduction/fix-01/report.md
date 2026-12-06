# 课程复现RCD-01/RCD-02修复自检，待原评审复验

2026-12-05，北京时间。原[首轮独立结论“需修改”](../../reviews/course-demo/round-01/report.md)及[评审工具失败历史](../../reviews/course-demo/round-01/reviewer-failure-history.md)已完整读取，原文件和该轮全部证据保持原字节。两项仍 **P2/medium/open**；本聊天参与修复，只报告开发复验结果，不能独立关闭问题或宣布教师复现/课程通过。规格仍in-review，不录屏、不标done。

## 版本与变更

main / HEAD `5f9d499403d66078275ed6ca05dff640e671a13b`保持；所有修复未提交。只改交付工具、专项测试、前端build命令及配套说明，不改业务前后端、迁移、依赖版本/锁、项目规则、故事/史诗/冲刺状态。新增`scripts/build_frontend.mjs`及前端构建关联记录（忽略的dist文件，不提交构建）。

完整候选变化、修复增量及当前文件指纹见[交付清单](delivery-manifest.json)、[完整候选差异](candidate-full.patch)、[修复增量](fix-only.patch)。完整差异以HEAD为基线，包含新增脚本/测试全文；README等既有未提交收尾内容不隐瞒，修复增量以本轮before副本为基线，不混称。主项目Git索引保持，无暂存、提交、推送或远端操作。

## 按实际编号复现和修复

| 问题 | 修前实际复现 | 修复及有效回归 | 当前处置 |
| --- | --- | --- | --- |
| RCD-01 | 新隔离before-source只改LoginView可见h1，不改dist；旧validated仍返回ready/0，库字节不变。见[RCD-01-before-result.json](RCD-01-before-result.json)及同名命令/日志 | 前端输入指纹与复制白名单分开。build脚本在Vite前后核对src、public（若存在）、index、vite配置、package/lock及自身输入；仅成功且未变时写`course-build.json`绑定输出。prepare与serve均核对输入/输出及演示来源，旧构建拒绝并提示原build命令。专项与新目录实际注入标题变动后，旧serve/prepare非零、无堆栈、无新目录/旧库改写；重新build＋全新prepare后真实Edge显示新标题并正常登录。见[链路结果](RCD-01-after-stale-result.json)、[重建可见标题](rebuilt-edge/results.json) | 开发已修复/自检符合，**待原评审复验，open** |
| RCD-02 | 新虚构副本分别short密钥、损坏库哨兵、`[]`元数据，三种均返回1并有ConfigurationError/DatabaseError/TypeError堆栈；所有原文件保持。见`RCD-02-before-*-result.json`/对应日志 | 先验证JSON对象与字段类型；应用边界针对ConfigurationError、MigrationError、sqlite3.DatabaseError转换为非秘密错误，提示保留现场、禁止删/覆盖、另用新目录prepare；格式错误也有同类提示。新增7参数回归：短密钥、坏库、数组/错误字段、坏TOML、错误迁移版本、坏账号元数据，均非零/无Traceback/未监听/原文件字节不变。见[最终专项XML](cold-targeted-01.xml) | 开发已修复/自检符合，**待原评审复验，open** |

不能仅在prepare时为新源码“盖章”旧dist：构建记录产生于build成功时，输入/输出同时核对；源码变化后即使换全新演示目录，未重新build也会拒绝。原演示目录不会自动升级或覆盖，重新build后还需另选新目录prepare。记录不等于不可篡改签名，不将本工具夸大成对恶意本机用户的安全沙箱。

## 实际执行与范围

| 事项 | 结果/证据 |
| --- | --- |
| 修前证据 | `before-prepare`真实成功，RCD-01旧构建被接受、RCD-02三种故障堆栈均复现。修前源码快照在before/，故障注入仅本轮虚构根，不触碰个人库 |
| 主项目构建/专项 | main-build-01成功；targeted-01实际20/20，通过原12项+新增8项。没有把新测试改成适应错误结果 |
| 真正新检出 | 本轮新隔离checkout由本HEAD完整clone/checkout，叠加明确的6份候选；初始无依赖。单次longpaths/autocrlf设置，未改全局Git配置 |
| 冷锁安装/构建 | install-python/node、cold-build均0；全新.venv/node_modules、空npm用户/全局配置、独立缓存，uv --no-config。锁及依赖版本无改动 |
| 冷专项及新目录 | cold-targeted-01实际20/20；cold-prepare-01初始化正常中文/空格目录。两个20是不同环境重跑，不合称40种场景；未重跑1099/619或20故事人工验收 |
| RCD-01完整链路 | stale-serve/stale-prepare预期1，原运行目录全部文件保持；rebuild与rebuilt-prepare返回0，新标题真实Edge可见，Member登录/2计划符合。注入的源码/构建另存本机样本 |
| 最终同版还原 | 只恢复本轮隔离检出被注入的LoginView，再build及新prepare；主项目未改业务源码。4份dist（3份原应用产物+1份新来源记录）逐字节与主候选相同，见[final-build-match.json](final-build-match.json) |
| 最终正常/重启 | 最终新目录serve、真实Edge四账号/角色/2计划/pending403；新PID同端口重启后再次读取及完整虚构库字节保持。见[首次Edge](final-normal-edge/results.json)、[重启Edge](final-restart-edge/results.json)、[重启记录](final-restart-result.json) |
| 端口/停止 | 已占18562的新启动预期1，原服务仍HTTP200；三次真实Ctrl+C停止本次服务，PTY宿主1如实单列，不写成正常0。最终18561/18562独占重绑确认释放，见[最终停止](final-stop.json) |

安装、构建、prepare、故障命令、专项与Edge均有同名`*-command.json`，记录cwd/命令/UTC起止/返回码。PTY实际启动/停止另有JSON记录；时间不代表本人点击或工时。新的20项中故障回归逐目录摘要证明原数据保持，不以“退出1”单独代替错误质量和数据保护检查。

构建业务产物仍是原三份页面/CSS/JS内容，新增加的仅来源记录。原3份同字节验证/NFR证据继续复用，本次仅交付工具修复，不增加业务验收点。普通demo邮件仍未配置，模拟注册验证仅prepare内存，真实邮件0；虚构口令/密钥/数据库均留隔离目录，不上传、不在公开日志输出。

## 历史和实验A安排

[本轮失败/修前复现](failure-history.json)保留；原开发run-01的F01/F02/F03、全部首评“需修改”、评审自身失败及修正均未覆盖。本次若无新增开发失败，不为数量制造失败或否决。五项人工修改审计/导航和关键摘录原字节保持；不补当时未述理由，不声称五条评分要素全满足，不交付完整本机JSONL。

实验A依A[最新澄清](../../experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md)继续观察：复现评审/必要修复、最终材料和录屏准备就绪后，先展示检查表，由A明确确认X/Y共同实际截止与结算。不立即结算、不因原日期等待、不猜预计日期。原7天方案和12月7日19:56:03保持历史；若提前截断披露漏掉晚发返工的可能，不声称完成7天，缺测不填0，不重做X/Y或改首交付/首评/修复历史。

O26仍open/root-cause-unknown，D-222仅当前课程版剩余风险接受；D22保持独立closed/verified。无个人库/凭据/真实邮件/AutoDL、子agent、暂存提交推送或正式录屏。不宣布项目完成。

下一步仅交回原 **“课程复现-代码评审”** 聊天，使用[复验请求](recheck-request.md)，由原评审按当前指纹复核并决定问题状态。开发检查的保护与文件核对结果见[final-audit.json](final-audit.json)，不能替代该独立决定。
