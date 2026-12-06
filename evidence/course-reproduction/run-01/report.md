# 可携带课程演示：开发自检交付，等待独立评审

2026-12-05，北京时间。状态 **review / in-review**，不是独立通过、人工接受或项目完成。本聊天直接按已批准规格顺序实施，无子agent；用户明确要求开发自检后交新空白聊天，本轮没有启动独立评审或录屏。

## 范围与版本

主仓库main，HEAD `5f9d499403d66078275ed6ca05dff640e671a13b`，标题`test: validate system delivery and document O26 risk`。本次新增运行工具和专项测试未提交；没有暂存、提交或推送，也没有远端操作。已批准[规格](../../../_bmad-output/implementation-artifacts/spec-portable-course-demo.md)冻结意图保持；不增业务故事/点数，不改变20故事、三史诗或两冲刺状态。

新增`scripts/course_demo.py`、`backend/tests/test_course_demo.py`、[运行指南](../../../docs/course-demo.md)，README顶部明确当前入口。新工具仅复制必要应用/迁移/构建，原configure-local/init-db生成全新配置/库，MockSMTP+原注册/申请API、原head CLI和审批/任命/登记API形成虚构数据；没有直接业务SQL fixture。三角色4账号/2服务器，甲有2条共享计划、乙无登记；待审账号未取得成员资格。

冷运行在全新本机目录`../_codex-course-reproduction-20261205-01/checkout`完成，运行数据为其并列的`演示 data`，实际绝对位置见[cold-stage.json](cold-stage.json)。路径只属于本轮取证，**不作为产品运行依赖**；指南只用相对参数和脚本位置。整个新目录含随机虚构口令、配置、库、依赖及浏览器临时配置，本机保留，不交付。

[检出及覆盖指纹](checkout-overlay.json)记录：真实完整检出基线、状态为空、没有.venv/node_modules，再明确覆盖本次工具/测试/指南/README四文件。不是已上传的新干净提交。之后README/指南只补入实际结果与review状态，源工具及测试字节未再改变；当前文件指纹见[交付清单](delivery-manifest.json)。

## 实际执行结果

| 验证 | 实际结果及定位 |
| --- | --- |
| 完整新检出 | clone-01/checkout-01返回0；单次core.longpaths=true与core.autocrlf=false；没有修改全局Git配置 |
| 冷Python安装 | install-python-01返回0；uv --no-config sync --frozen --group dev；新候选.venv，未复用主项目环境 |
| 冷Node安装/构建 | install-node-01/build-01返回0；独立空npm用户/全局配置、独立缓存；3份构建内容与原接受版本一致 |
| 专项测试 | 主项目targeted-03实际12/12；冷候选cold-targeted-01实际12/12，分别记，不相加为24种场景；[冷XML](cold-targeted-01.xml)及日志。没有重跑1099/619全套或20条人工验收 |
| 初始化与准备 | prepare-01返回0；相对路径含中文/空格，0001—0008空库迁移、4次模拟验证、原CLI唯一head、原API角色与2条计划；4账号/2服务器；真实发信0 |
| 查看虚构账号 | credentials真实执行，返回0，确认虚构标识及账号；[记录](credentials-command.json)不保存口令输出，未把虚构口令混入公开日志 |
| 正常demo/Edge | 真实前台Waitress；稳定Edge158.0.4370.45，四账号/角色/甲上2条计划及待审403通过；[首次结果](edge-first-02/results.json)、截图。浏览器是机器操作证据，human_acceptance仍null |
| 真实Ctrl+C | 三次PTY操作均停止本次服务；宿主退出码1如实保留，不假写Python正常退出0。8000/8001均另以独占重绑确认释放，见[最终停止](final-stop.json) |
| 同库重启 | 新PID、同8000端口；四账号再次真实Edge读回；完整虚构数据库字节保持，见[重启记录](runtime-restart-01.json)与[Edge结果](edge-restart-01/results.json) |
| 占用与换端口 | 8000已有服务时新启动返回1，明确拒绝、原服务继续；[occupied-port日志](occupied-port-01.log)。随后实际8001启动，登录页/状态HTTP200，再Ctrl+C停止，见[换端口](changed-port-01.json) |
| 目录/版本/环境保护 | 已有目录原文件字节保持、仓库内/祖先/UNC/联接拒绝、错误配置/文件变化拒绝；传入假的数据库/秘密/SMTP环境未生效；强制SMTP及其他SQLite目标被拒。均为上述12项专项实际执行 |

安装/构建/准备的完整命令、cwd、UTC起止和返回码分别在同名`*-command.json`；PTY前台运行的实际命令/监听PID、Ctrl+C及重绑检查另存runtime-start/restart/stop与final-stop。时间仅工具执行/观测时间，不推算个人工时或真实点击时刻。

## 失败、修正及边界

详见[failure-history.json](failure-history.json)。首轮专项7通过/5前置错误，因新保护器把应用正常SQLite文件URI误判为其他库；修正为只允许本虚构库的精确路径及rw/rwc URI，没有允许任意目标。第二轮11通过/1失败，测试查询了错误表名，按原0008的registrations更正，待审状态查询也改为原membership_applications；业务未改。第三轮12通过，冷候选再次12通过。首轮日志PowerShell编码显示不完整，原XML保留，后续取证显式UTF-8，未覆盖旧失败。

首次Edge脚本错误等待共享页出现登录名，而原契约展示已核对平台关联资料，造成等待超时；原脚本副本及失败日志保留。更正检查服务器名称、2个真实DOM登记行与API plans数量后，首次和重启均通过；没有修改产品使错误测试通过。

准备阶段的模拟验证不是正常网页真实发信；正常运行保留MailDependency/邮件未配置，SMTP构造器额外硬拒绝。历史真实QQ邮件证据沿原接受记录，不在本轮重发。本机冷安装成功不证明教师机器、离线安装或任意操作系统已通过；本指南仅Windows，依赖仍需安装源可达。

## 评审交接及保护

请在**同一主项目目录的新空白聊天**使用[独立评审请求](independent-review-request.md)。评审前核对[交付指纹](delivery-manifest.json)与[变更差异](delivery-source.patch)，包含未跟踪源码/测试全文；不能只审HEAD。本聊天参与开发，不能自行替代独立评审。矩阵逐行证据见[matrix-coverage.md](matrix-coverage.md)，保护检查见[final-audit.json](final-audit.json)。必要本人操作在评审后逐批指导，不重新接受20条故事。

五项人工修改仅交已审计的脱敏关键消息摘录和教师导航；不复制完整本机JSONL、不新增决定凑数、不补未述理由，仍不声称五条评分要素全部满足。

O26保持open/root-cause-unknown；D-222仅当前课程版本剩余风险接受，未修复、未标生产适用或全系统无保留通过。D22独立closed/verified保持。实验A仍到2026-12-07 19:56:03北京时间，不重做X/Y、不提前结算。不操作个人库/凭据、真实邮件或AutoDL；原日志及三处npm缓存保持本机排除。本次不开始10分钟录屏。
