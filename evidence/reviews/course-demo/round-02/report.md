# 课程复现原问题复验：RCD-01、RCD-02独立通过

2026-12-05，北京时间。原“课程复现-代码评审”聊天顺序复验，继续使用已安装的bmad-code-review，无子agent、无实现修复。本轮结论：**RCD-01与RCD-02分别closed/verified；新增待修问题0，无必须继续补做的技术验证。** 结论仅限本工具修复范围，不代表本人接受、教师机器通过、全系统无保留通过或课程完成。

首轮[需修改报告](../round-01/report.md)、其中P2/open历史、[原评审失败历史](../round-01/reviewer-failure-history.md)及全部原证据保持原字节。问题当前状态由本轮记录接续，未回写或抹去首轮open，也未修改开发交付、规格、规则、故事或冲刺状态。

## 各实际编号的独立结论

| 编号 | 独立结论 | 依据 |
| --- | --- | --- |
| RCD-01 / 原P2 | **closed/verified** | 构建时输入/输出关联已落实；修改可见前端源码而不build，旧目录serve及另一个新目录prepare均在监听/写入前拒绝，并提示原npm build命令；重建后另建新目录，真实Edge显示新标题并能登录和读共享数据。旧目录所有68个文件字节保持。 |
| RCD-02 / 原P2 | **closed/verified** | 七类错误独立子进程验证全部满足非零、无Traceback、非秘密错误与保留现场/全新目录提示、全部原文件字节保持、未监听。坏库和错误版本场景审计证实实际打开了对应虚构数据库，排除了因无关前置失败造成的假通过。 |

### RCD-01：来源遗漏已实际修复

全文读取`scripts/build_frontend.mjs`、`scripts/course_demo.py`、新增测试及package变更。Node入口使用锁定Vite，分别在构建前后计算src/public/index/vite配置/package/lock/构建脚本摘要；成功且前后输入一致时才将输入与实际输出写入`dist/course-build.json`。Python的`build_inputs()`独立于复制白名单，`source_files()`先验证构建记录；prepare先检查再mkdir，serve先校验再尝试监听。没有以新prepare为旧dist直接补当前来源印章。

独立实际链路：

1. 新源码目录按锁安装、经package build入口构建，四份dist与当前交付清单逐字节相同，再prepare全新虚构库。见[build-match.json](build-match.json)、[prepare实际命令](prepare-command.json)。
2. 只在本评审的新源码目录将LoginView h1由“登录”改为“独立复验新版登录页”，保留旧dist。旧目录serve与新目录prepare分别返回1，均提示“旧构建”及`npm.cmd --prefix frontend run build`，无堆栈；新目录不存在，原运行目录68文件摘要完全一致，端口可独占重绑。见[RCD01-stale-results.json](RCD01-stale-results.json)、[serve命令](RCD01-stale-serve-command.json)/[输出](RCD01-stale-serve.log)、[prepare命令](RCD01-stale-prepare-command.json)/[输出](RCD01-stale-prepare.log)。
3. 实际重新执行npm build，另选新的`重建 demo`目录prepare，均返回0。启动127.0.0.1:18671后，用全新浏览器配置运行真实稳定Edge158.0.4370.61：DOM标题为新标题，Demo_Member用新随机口令登录，账号role=member，共享接口有2条计划。见[Edge结果](rebuilt-edge/results.json)、[可见页面截图](rebuilt-edge/rebuilt-title.png)、[实际命令](RCD01-edge-command.json)。截图摄于登录前，未含口令。

另独立补验七类构建边界：记录为数组、输入字段为数组、输出摘要类型错误、版本为字符串、输出摘要错误、缺少记录、实际HTML产物被修改，均在新prepare写入前拒绝，给出build指引，旧运行数据保持。见[RCD01-build-boundaries.json](RCD01-build-boundaries.json)与对应`RCD01-build-*-command.json/log`。这些是实际子进程边界验证，不只匹配源码文本。构建记录用于一致性检测，不宣称为抗恶意本机篡改签名或完整安全沙箱。

### RCD-02：预期故障已在合适边界转换

元数据在使用前检查对象/摘要映射/相关字段类型，避免首轮的数组索引TypeError；应用工厂边界仅针对ConfigurationError、MigrationError及sqlite3.DatabaseError转换为DemoError，不使用吞掉所有异常后假装成功的处理。坏TOML/JSON格式走已有格式错误边界，输出统一“课程演示拒绝”与保留现场/全新目录提示。

本评审从**本轮新建**虚构库复制七份目录，分别注入故障；摘要基线取自注入完成后、产品命令运行前，因此“保持”指工具不再改写损坏现场。没有动个人库、旧验收库或主项目配置。

| 故障输入 | 返回码/提示/文件/端口 | 独立数据库审计 |
| --- | --- | --- |
| SECRET_KEY为虚构short | 1、无堆栈、保留现场/全新目录、68文件不变、端口可重绑 | 配置检查即拒绝，未连接数据库 |
| 数据库为虚构损坏哨兵 | 同上 | sqlite连接及成功取得handle各1次，确实触及被测虚构库 |
| course-demo.json为[] | 同上 | 元数据检查即拒绝 |
| frontend_inputs含整数摘要 | 同上 | 字段检查即拒绝 |
| 配置为坏TOML | 同上 | 格式检查即拒绝 |
| 虚构库user_version=999 | 同上 | sqlite连接及成功取得handle各1次，结构校验实际执行 |
| 虚构账号元数据为[] | 1、无堆栈、保留现场/全新目录、68文件不变；credentials不监听 | 元数据检查即拒绝 |

详见[RCD02-results.json](RCD02-results.json)及每项`RCD02-*-command.json/log/audit.json`。子进程在导入副本应用前注册sqlite审计，连接目标只允许该项新虚构库；网络连接尝试全部为0。坏库/错版本不能以“原库根本未打开”解释通过。所有失败现场本机保留，未删库、覆盖、修改原迁移或自动恢复旧数据。

## 真实基线、指纹和差异

- 分支main，HEAD仍为`5f9d499403d66078275ed6ca05dff640e671a13b`。修复未提交；索引SHA256仍`dc20fd3c3ac8e066750d58b22454de55959fcf1f7472a19cc25e4dbadde5dc2a`。
- 初核修复交付104文件、44构建输入、4构建产物全部匹配。修复基线662受保护文件、首轮清单60证据文件及首轮manifest均保持。见[preflight.json](preflight.json)及[final-audit.json](final-audit.json)。
- 已读取根AGENTS.md、项目规则主文、当前规格及实验安排澄清、首轮报告/失败历史、修复报告/失败历史/审计，完整新增脚本和测试、指南/package，以及修复增量和完整候选所涉文档。原业务/运行契约沿首轮已完整读取的相同来源接续，规则和锁无变化。
- 修复增量为10文件、223行新增/20行删除；相对HEAD的完整候选为10文件、932行新增/1行删除，包含新增源码/测试全文。没有只审HEAD，也不把这10个候选文件说成工作区全部既有收尾文件。保留[修复增量副本](reviewed-fix-only.patch)、[完整候选副本](reviewed-candidate-full.patch)、[交付指纹副本](reviewed-delivery-manifest.json)。package仅build脚本入口改变，依赖/锁、业务源码、SQL迁移均未改。

## 本轮新执行与复用边界

本轮独立创建新的Unicode/空格源码目录，从真实HEAD以单次`core.autocrlf=false archive`提取运行所需源码，再叠加六份已核指纹候选。这里是新源码提取，**没有重新完整clone**；完整clone/longpaths的实际证据复用fix-01。新.venv/node_modules按指南uv frozen、npm ci安装，并通过空npm用户/全局配置及独立缓存隔离；来源记录及三份业务构建与当前交付精确相同。

独立执行20项专项全部通过，见[targeted-20.log](targeted-20.log)/[XML](targeted-20.xml)及实际命令；开发主项目20/冷候选20与本次20分别记，不合称60种场景。另补上述RCD-01链路、七类构建边界、RCD-02七类带数据库审计的故障，均通过。未机械重跑1099/619、全系统NFR或20条故事人工验收。

最终四账号Edge/正常demo、同库新PID重启、冲突保留原服务的修复开发证据，经当前构建字节匹配后复用：fix-01的`final-normal-edge/results.json`、`final-restart-edge/results.json`、`final-restart-result.json`和`final-stop.json`。当前修复未改业务权限路径，原业务/NFR及首轮唯一head/角色拒绝证据继续复用。本轮新增的Edge证据只声称上述新标题及Member登录/共享链路，不冒称本轮重新跑了四账号或全系统。

本轮启动的18671服务已向其PTY发送真实Ctrl+C，宿主退出1按原口径记录，另以独占重绑核对释放；只停止本次启动的服务。新的源码变动/构建/虚构库/随机口令/配置/浏览器临时资料保留在本机隔离根，不是交付附件；主项目源码从未被故障注入。

## 历史、剩余义务与交接

原run-01开发失败、首轮“需修改”、原P2/open与评审工具失败、fix-01修前复现和修后自检均保持，不倒写。当前独立复验没有出现非预期失败；预期返回1的负向用例不是开发失败或新增人工否决。详见[本轮执行历史](reviewer-failure-history.md)。默认技能的并行子agent、数量下限和自动故事状态回写按用户本次只评审/顺序/保留原件要求覆盖，未请求多余批准。

**原问题范围内无必须补做的技术验证。** 交回原开发聊天时，引用本报告同步两项当前closed/verified状态；后续必要本人操作、材料、录屏准备及最终交付仍由原开发任务接续，本评审不执行、不代填接受。规格保持in-review，README/指南中的“待原评审复验”是送审时点原文，本轮未直接改文档或标整个项目完成。

实验A按用户最新澄清**继续观察**：待复现评审/必要修复、最终材料和录屏准备就绪，先展示清单，再由A明确确认X/Y共同实际截止及结算；不立即结算、不固定等待12月7日。若提前截断，保留原7天方案并披露可能漏掉晚发返工；缺测不填0，不重做X/Y，不改原首交付/首评/修复。首轮末尾旧等待安排只是历史，不再作为本轮执行依据。

O26继续**open/root-cause-unknown**，D-222风险接受范围、D22既有closed/verified保持；五项人工修改审计结论不变，未述理由仍未述，不造新否决、不称评分要素全齐。无个人库/凭据、真实邮件、AutoDL、完整本机JSONL、Git暂存/提交/推送、子agent或正式录屏操作。
