# Y 首评问题修复交付 fix-01

仅处理 **Y21-F01 / Y21-E01、Y21-F02 / Y21-E02**。两项均已采纳、实施并完成开发自检；是否关闭由原Y评审聊天在独立修复副本另存round-02决定。本交付不是独立复验或A人工接受，不标done，累计仍58点，接受后7天观察未开始。

本阶段开始：2026-11-29 20:05:26 +08:00；收口时间以final-verification.json实测字段为准。准确聊天ID、有效投入、等待缺测均留空。界面设置来源、新增输入及本阶段授权原文见session.json、INPUTS-AND-SCOPE.md、USER-AUTHORIZATION.txt。本次已获得首评反馈和原契约摘录，不再声称只有初始口述输入。

## 实际修复

**Y21-F01**：新增0007迁移，补enabled/version/updated_at；新建对象由服务端赋enabled=true、version=1、updated_at=本次created_at。新增响应、成员列表均按白名单返回同一组字段；成员页和管理页展示本系统清单状态、版本、北京时间更新时间，并说明启用状态不代表真实开机、空闲或可用GPU。沿用name同时承担规范名称及显示名，不重命名无关字段。没有新增改名、启停、删除或使用登记。

**旧项回填依据**：0006仅允许创建，没有历史修改业务；因此已有两项的enabled=1、version=1，updated_at复制已有created_at，表示唯一已知的创建持久化事件。不是按修复/迁移时刻编造历史更新时间。原ID、名称、说明、created_by/created_at及账号/profile/head保持。保留0001—0006全部原字节及摘要，未修改schema_migrations绕过校验。

**Y21-F02**：每次清单读取及新增均先调用现有auth.check；核实期间清清单、隐藏敏感DOM。同一管理者正常重核保留普通草稿；明确失权、换账号、匿名或核实错误按原行为清理；核实失败只给重试。请求仍由后端逐请求/写锁后授权，并保留CSRF。身份变化/挂起/离开后旧响应不能回填；结果不明保留普通输入、提示先读取核对、不自动重放POST。自身核实与页面身份监听相互隔离，避免无限重核或重复加载；核实后尚未读取的清单显示“待核对”，不冒充加载中或空清单。

## 实际验证

| 项目 | 结果 |
| --- | --- |
| 修前F01反例 | 1 failed：新增响应缺enabled/version/updated_at，pre-fix-backend.xml |
| 修前F02反例 | 2 failed：实际顺序直接GET、POST→GET，见commands.log |
| 修后迁移/字段专项 | 7 passed，包括旧v6升级/备份/原数据保持/幂等、空库、拒绝伪造初始字段 |
| 最终后端约定范围回归 | 495 passed, 1 deselected；backend-regression.xml及原日志 |
| 最终前端回归 | 252 passed, 0 failed；实际模板及真实createAuth操作前重核、失败/失权/晚响应/草稿/结果不明 |
| 最终构建 | 成功，51模块，输出runtime/fix-01/build，不覆盖原frontend/dist |
| 本组原有虚构库 | 停服后人工阶段备份+迁移器自动备份，v6→v7，两项清单及原业务数据保持；再次运行应用0项 |
| 最终demo实际Edge | 21项断言通过；edge/demo-2026-11-29T12-26-40-216Z.json |
| development实际Edge | 21项断言通过；edge/development-2026-11-29T12-24-37-799Z.json |
| 真正停服/重启后实际Edge | 2项断言通过，含所有新增字段与管理页状态；edge/restart-2026-11-29T12-27-37-083Z.json |
| 原封存与停服 | 146项保护文件、0001—0006、规则/锁、原frontend/dist保持；8041/5041/5141/9241均0监听 |

Edge 158.0.4370.45，headless=new，CDP真实键盘/Tab/Enter、DOM、网络及截图；1280×720 CSS像素/100%、1440/900/640px。原生加载/键盘操作与CDP注入的context延迟/网络失败/Response断开及合成pagehide分别记录。自动Edge不是A亲手验收；未把注入事件称为操作系统原生切窗。源于前一构建的较早demo成功报告及首个工具失败报告均保留，但以上指定最终报告为收口依据。

所有失败、修复与重测见SELF-CHECK.md，逐问题证据见findings-fix.json；没有未采纳项。首评原结论仍为“需修改”，原交付及首评均未改写。

## 新阶段运行命令

在本Y项目根执行。环境沿用本组已安装独立环境，未安装/升级依赖；缓存、测试临时目录和浏览器资料均在runtime/fix-01。

```powershell
$env:UV_CACHE_DIR=Join-Path (Get-Location) 'runtime/fix-01/uv-cache'
$env:npm_config_cache=Join-Path (Get-Location) 'runtime/fix-01/npm-cache'
$env:PYTHONUTF8='1'
npm.cmd --prefix frontend run build -- --outDir ../runtime/fix-01/build
uv run --frozen --no-sync python tools/y_fix01_runtime.py serve --mode demo --port 8041
```

浏览器访问 `http://127.0.0.1:8041/login`。仅使用本阶段新建的明确虚构账号；资料位于runtime/fix-01/private-login-attempt02.json，只在本机使用，勿复制到聊天/证据。没有使用前阶段私有配置、口令或收件箱。新夹具库已存在，**不要再次prepare覆盖**；首次prepare失败的独立库也保留，不删除。

开发代理模式：

```powershell
uv run --frozen --no-sync python tools/y_fix01_runtime.py serve --mode development --port 5041
```

另一本Y目录终端：

```powershell
$env:BACKEND_PORT='5041'
npm.cmd --prefix frontend run dev -- --port 5141
```

本组原虚构baseline.sqlite3已完成0007；`uv run --frozen --no-sync python tools/y_fix01_runtime.py migrate`再次运行已实测应用0项，不覆盖首次升级报告或备份。服务终端Ctrl+C停止；专用Edge通过本阶段stop-edge.mjs发送Browser.close关闭，不广泛结束Python/Node/Edge进程。

测试命令：

```powershell
$env:TEMP=Join-Path (Get-Location) 'runtime/fix-01/temp'
$env:TMP=$env:TEMP
uv run --frozen --no-sync python -m pytest --ignore=backend/tests/test_git_checkout.py --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints -q
npm.cmd --prefix frontend test
```

按约定未运行Git暂存模块及指定原Git历史用例，**不称全量通过**。

## 完整差异及SHA-256

- source-before.json及source-before/：阶段开始时首交付可运行源码/测试/工具/锁/规则的完整126项快照和摘要。
- incremental-changes.json、first-delivery-to-fixed.diff：首交付→修复的全部修改/新增源码、测试、工具。
- baseline-to-fixed-replacements.json、baseline-to-fixed.diff：共同基线7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5→修后的全部源码替换/新增，含首交付及本次新增文件；未伪造修后提交号。
- baseline-auxiliary-to-fixed.diff：原lab_runtime辅助器以首阶段已验证开工快照为起点，其原始文件不在共同代码清单，单独说明，不冒称来自不可取得的Git历史。
- source-after.json、source-after/：修后完整源码/测试/工具/锁/规则的原字节快照。按替换清单复制对应快照即可逐字节复现；before/after摘要用于核对，统一diff辅助阅读，原字节快照覆盖换行符差异。
- artifact-paths.json：本阶段全部新增交付文件路径；SHA256-after.csv为最终完整内容清单，包含全部新证据/截图、前后源码快照、只读原封存原件和两个构建位置的产物。SHA256-before.csv记录修前源码及原封存件摘要。
- SHA256-after.csv.sha256：最终清单自身摘要；清单及其旁侧摘要按自引用限制不纳入自身，除此之外交付目录文件全部纳入。
- migrations-rules-locks-verification.json、protected-before.json、protection-and-stop.json：原迁移/规则/锁、原封存件及停服核对；packet摘要及101项包文件核验记录在initial-verification.log。
- runtime-exclusions.json：私有配置/登录资料/浏览器Cookie/缓存、测试临时私有夹具、数据库原文件等不进入交付证据；仅复制脱敏升级/夹具准备结果。数据库备份留本机runtime，摘要和来源见checks/existing-v6-upgrade.json。

没有运行旧y_delivery.py，没有写原delivery/、runtime/y-source-baseline或反馈包。Vite提示outDir位于frontend之外，实际仍在Y项目runtime内；未强制清空，前一构建未引用的产物保留并列入摘要，不把它们当当前入口。

## 修后人工步骤及接续

1. 操作者回协调聊天封存delivery-fix-01和本次修后源码；首交付/首评原件保持不动。
2. 原Y评审聊天在独立修复副本另建round-02，沿Y21-F01、Y21-F02核验并决定关闭与否；本聊天不作独立关闭。
3. 人工可用本阶段虚构head在“管理→服务器管理”新增一个唯一完整名，观察状态“已启用”、版本1及更新时间；普通有效成员以独立会话读取同项。核对重名/空白纠错、刷新、停服重启保持；普通成员不能新增，无效资格不能读取。核实期间应隐藏旧内容，失败提供重试，结果不明应先刷新核对。
4. 本次没有A亲手操作/接受、真实环境部署、主项目整合、接受后7天观察，也不开始改名/启停/登记等后续故事。上述仍留后续安排。

本阶段已停止全部自检服务与专用Edge，没有写回其他项目。
