# Y21-F03 修复交付 fix-02

仅处理 **Y21-F03 / Y21-E03** 的时间表示及必要回归。已实施并完成开发自检；F03是否关闭仍由原Y评审聊天在独立副本另存round-03决定。F01/F02已由round-02独立关闭，原结论保持。本聊天不人工接受、不标done、不整合主项目，累计仍58点，接受后7天观察未开始。

本阶段开始：2026-11-29 **22:21:01 +08:00**。结束时间见final-verification.json实际生成值。准确聊天ID、个人投入及等待缺测留空；不以执行编号或墙钟差推定。界面来源、新增输入及授权原文见session.json、INPUTS-AND-SCOPE.md、USER-AUTHORIZATION.txt。本次为原开发聊天后续修复，不增加可核聊天数，不计done后返工。独立round-03尚未完成，不宣称同日独立通过。

## 最小修复与库存边界

- `backend/app/services/servers.py`：增加唯一服务层对外序列化入口，复用本Y已有 `registration.iso`（原实现来自email_verification）；创建201和成员/管理列表200均将updated_at转换为 `YYYY-MM-DDTHH:mm:ss.sssZ`。
- 数据层仍返回/保存UTC毫秒整数，没有更改表、既有库存值或schema_migrations，没有新增迁移；0001—0007和既有回填依据均保持。状态、版本、稳定ID和名称唯一规则不变。
- `frontend/src/servers.js`：已有new Date消费ISO瞬间，明确只通过Asia/Shanghai显示为北京时间，增加三位毫秒显示。不在产品内手动加8小时，不重新解析无时区日期，不丢弃毫秒。
- 原先断言API整数的测试按原契约修正，库存整数断言保留；新增跨日/毫秒精确对应测试。原身份核实、草稿、失权、旧响应、结果不明、权限、CSRF产品逻辑未重写，必要回归继续执行。

示例：库存 `1795968000001` → 接口 `2026-11-29T16:00:00.001Z` → 页面 `2026/11/30 00:00:00.001（北京时间）`。该边界是隔离测试的固定虚构时间，不是本阶段实际跨日运行。

## 本次实际结果

| 检查 | 实际结果及证据 |
| --- | --- |
| 修前真实HTTP | 创建201、成员/管理读取200，但updated_at为JSON整数；第三连接库存整数正确；ISO契约断言退出1。checks/http-pre-*.json及命令原输出 |
| 修前边界断言 | 6 failed：接口类型仍整数；pre-contract.xml |
| 修后针对性后端 | 13 passed：F03六组边界及F01原字段/迁移/原数据保持专项；post-targeted.xml |
| 修后针对性前端 | 30 passed：ISO消费/北京时间毫秒及F01/F02相关分支；原命令日志 |
| 最终后端约定范围 | **501 passed, 1 deselected**；backend-regression.xml及原日志，不称全量通过 |
| 最终前端 | **258 passed, 0 failed, 0 skipped**；原日志 |
| 构建 | 成功，51模块；runtime/fix-02/build，未覆盖旧输出 |
| demo真实HTTP | ISO类型/三位毫秒/库存逐毫秒对应、重名拒绝/重复读取不改时间；checks/http-demo-*.json |
| development真实HTTP | 经Vite5141→5041代理，同上；checks/http-development-*.json |
| 重启真实HTTP | 真正停服/端口释放/新进程后，先前记录库存及ISO值保持；checks/http-restart-*.json |
| demo实际Edge | **24项断言通过**，runtime/fix-02/edge/demo-2026-11-29T14-30-04-067Z.json |
| development实际Edge | **24项断言通过**，runtime/fix-02/edge/development-2026-11-29T14-31-27-059Z.json |
| 重启实际Edge | **4项断言通过**，runtime/fix-02/edge/restart-2026-11-29T14-32-45-189Z.json |
| 保护/停服 | 621项历史交付/反馈/快照文件保持；0001—0007、规则/锁和旧构建保持；8041/5041/5141/9241均0监听 |

实际HTTP及第三连接报告与单元测试断言分开记录：HTTP使用本阶段新注册/申请/合法引导/审核形成的虚构账号，原始脱敏JSON和单一清单行另存；边界测试通过固定now_ms测试UTC/北京时间跨日和.000/.001/.999，不冒充实际当前时刻或真实参与者行为。所有结果由本次执行取得，不沿用旧数量。

Edge版本158.0.4370.45，headless=new，独立新profile/cache。通过CDP实际键盘、Tab/Enter、DOM、API和截图验证API ISO、页面北京时间三位毫秒、操作前context、核实中隐藏、失败重试、同一对象读取、重复拒绝、未知结果不重放、旧响应、真实撤销及恢复、窄窗与重启。故障注入及合成pagehide明确记录；不是A亲手验收或OS原生切窗。截图与构建按授权留runtime/fix-02，公开证据清单只纳入这些非私密文件。

## 当前可运行入口

只在 `D:\CourseLabs\ExperimentA\run-01\Y\project` 执行，使用现有本组独立环境，无安装/升级依赖或修改锁：

```powershell
$env:PYTHONUTF8='1'
$env:UV_CACHE_DIR=Join-Path (Get-Location) 'runtime/fix-02/uv-cache'
$env:npm_config_cache=Join-Path (Get-Location) 'runtime/fix-02/npm-cache'
npm.cmd --prefix frontend run build -- --outDir ../runtime/fix-02/build
uv run --frozen --no-sync python tools/y_fix02_runtime.py serve --mode demo --port 8041
```

浏览器 `http://127.0.0.1:8041/login`。本阶段虚构登录资料只在本机runtime/fix-02/private-login.json使用，不贴聊天/证据，不读取旧私有资料。已存在的本阶段库不要再prepare覆盖；本次未对旧库执行迁移、改写或重新prepare。

开发代理：

```powershell
uv run --frozen --no-sync python tools/y_fix02_runtime.py serve --mode development --port 5041
```

另一本Y目录终端：

```powershell
$env:BACKEND_PORT='5041'
npm.cmd --prefix frontend run dev -- --port 5141
```

API自检：服务运行时 `uv run --frozen --no-sync python tools/y_fix02_http.py demo --base http://127.0.0.1:8041`；开发代理用development及5141；停止并重启demo后用restart及8041。脚本每次新建明确虚构清单项，同时核对前次HTTP报告对应原项的库存毫秒未改；输出文件附唯一随机后缀，不覆盖旧反例。

回归命令：

```powershell
$env:TEMP=Join-Path (Get-Location) 'runtime/fix-02/temp'
$env:TMP=$env:TEMP
uv run --frozen --no-sync python -m pytest --ignore=backend/tests/test_git_checkout.py --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints -q
npm.cmd --prefix frontend test
```

继续按约定忽略会git add的模块、deselect缺原Git历史用例，不称全量通过。

## 文件/差异/摘要

- `source-before.json`、`source-before/`：本阶段修前fix-01当前可运行源码/测试/工具/根声明/规则锁132项的完整原字节快照及SHA-256。
- `source-after.json`、`source-after/`：修后完整同范围源码快照，包含全部新增文件。
- `fix01-to-fix02-changes.json`、`fix01-to-fix02.diff`：本次增量，不修改fix-01原件。
- `first-delivery-to-fixed-changes.json`、`first-delivery-to-fixed.diff`：首交付→修后累计完整源码差异，首交付原件依据delivery-fix-01/source-before快照，原摘要独立核验。
- `baseline-to-fixed-changes.json`、`baseline-to-fixed.diff`：共同基线→修后累计完整源码差异，包含两轮修复全部新增测试及工具。`baseline-auxiliary-to-fixed.diff`单列原lab_runtime.py的开工快照差异（不在共同111文件清单，不冒称有不可取得的Git历史）。
- 三套变化清单均有前后SHA-256和修后原字节replacement路径；按清单复制source-after文件并核对摘要即可精确复现，统一diff供阅读。共同基线号只是来源，不替代修后文件指纹。
- `artifact-paths.json`列本阶段全部新增交付证据；`SHA256-before.csv`记录修前源码及历史保护文件；`SHA256-after.csv`含修后源码、全部新证据、前后源码快照、原封存件和runtime/fix-02白名单构建/截图/脱敏报告的完整摘要。清单与其旁侧摘要按自引用限制不纳入自身，由SHA256-after.csv.sha256核验清单。
- `protected-before.json`、`protection-and-stop.json`核对621项保护文件、0001—0007/规则/锁和旧构建。原round-02冻结稿/追加工具补记/双摘要及日志覆盖限制保持原字节，没有重写或补造旧日志。
- `http-summary.json`、`edge-summary.json`和checks/指向本次实际请求证据；命令/环境/失败/重测见commands.log、command-output及SELF-CHECK.md。日志名含时间和唯一后缀，不覆盖同名原日志。
- `runtime-exclusions.json`明确排除私有数据库/口令/收件箱/浏览器Cookie及缓存。打包只扫描runtime/fix-02/build、edge、http-*.json及prepare-result.json，不扫描/复制私有资料。

没有运行旧打包器或写旧交付。本次构建新输出在Y项目内runtime；Vite因outDir在frontend之外提示“不自动清空”，没有执行删除或扩大范围。

## 未执行及后续人工步骤

1. 操作者回协调聊天封存本次delivery-fix-02、runtime/fix-02公开白名单证据和修后源码，再由原Y评审聊天独立副本另存round-03，沿F03原ID决定关闭与否。原首评/round-02结论均保留；本聊天不回写或主线整合。
2. 人工可在独立虚构副本启动demo，用管理者新增、有效成员读取同项；检查开发者工具JSON的updated_at为带Z字符串、页面为北京时间三位毫秒；重名后刷新及停服重启应保持同一库存时间。普通成员不能新增，核实期间不先显示旧内容。不要用日常个人库/配置。
3. A人工接受、原生OS切窗、完整无障碍认证、真实SMTP/AutoDL、未来改名/启停/登记/任免、7天观察均未执行。本次没有重新执行旧库升级，因没有迁移或库存改写；原迁移字节及既有升级/持久化相关测试在约定回归中保持。

所有服务和专用Edge已停止。开发自检完成不等于独立复验完成，未宣称本故事同日独立通过。
