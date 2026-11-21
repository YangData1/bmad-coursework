# 本地启动、配置和依赖约定

本文件定义**后续开发应交付的启动合同**，当前没有业务应用或锁文件，以下命令是目标约定，不能现在就宣称可运行。本次不安装依赖、生成完整系统或正式开发故事；项目根仍为`D:/UserData/Documents/ChatGPT/软件工程项目`。

## 1. 环境与依赖

Windows、Python3.14.5/SQLite3.50.4、Node24.16.0/npm11.13.0、uv0.13.9作为当前环境种子；应用运行不需要BMAD。框架及工具版本见[架构主文](ARCHITECTURE-SPINE.md)和[环境观察](runtime-observation.md)，实际运行仍待验证。

- 后端在根`pyproject.toml`声明Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0和Waitress3.0.2，开发依赖pytest9.2.0；作为应用工程而非可发布包（uv package=false），生成`uv.lock`并使用项目`.venv`，避免根目录没有包源码时安装自身失败。不依赖全局已装包，不为本项目修改全局Python。
- 前端`frontend/package.json`固定Vue3.5.46、Vue Router4.6.4、Vite8.3.8及plugin-vue6.0.7；提交`package-lock.json`，后续用`npm ci`。官方create-vue3.24.0仅为创建工具，选JavaScript及Router，不启用无需求的SSR、状态生态或TypeScript必需依赖。
- 目标布局让`backend/app`是Flask应用包；启动从backend目录运行或统一脚本设置工作目录，不在每页/接口临时改sys.path。目录种子可随实现合理调整，但启动合同和清晰职责保留。
- sqlite3、secrets、hmac、smtplib、ssl来自Python标准库；Werkzeug提供成熟scrypt密码哈希，不能自行实现加密保存密码。CSRF使用Flask-WTF的JSON请求保护，不要求采用它的HTML表单模板。
- Router4的注册peer范围兼容已选Vue；本机Node落在已核对create-vue/Vite范围。Waitress声明Python>=3.9但分类到3.13，Python3.14实际组合必须在首个应用运行时验证，元数据下限不等于实测认证。若失败，先核对官方修复/受支持Python，记录原因后调整种子，不静默升级整栈。

正式开发建立锁后，老师复现依赖使用：

```powershell
uv sync --frozen --group dev
npm.cmd --prefix frontend ci
```

命令必须在锁存在后成立，第一次创建锁与安装属于后续开发；不把这些命令描述为本轮已执行。锁、`.python-version`和脱敏`.env.example`纳入Git，`.venv/node_modules`、个人.env、instance数据库/备份、SMTP凭据及真实测试资料忽略。构建产物是否随演示包交付需README说明，但它不是主要源码，也不提交真实数据。

## 2. 配置

单一配置入口按环境读取，必要缺项启动时明确失败，日志只显示缺哪个键，不显示秘密。下列内部默认是执行种子，非用户逐项选择；不会改变验证码业务数值。

| 配置 | 用途与默认 |
| --- | --- |
| APP_MODE | development/demo/bootstrap/test；test强制临时库和模拟SMTP，禁止误用真实库/发信 |
| DATABASE_PATH | 本机持久化`instance/app.sqlite3`绝对解析路径；不能跟前端静态产物混放或使用多机网络共享盘 |
| SECRET_KEY | Flask签名与CSRF依赖的私密随机值；无内置可预测生产默认。改变会使旧Cookie失效，不能每次启动随机换掉导致登录不稳定 |
| OTP_HMAC_KEY | 验证摘要密钥，与Cookie签名用途分离；本机配置。变更后未完成挑战失效，不能记录明文码 |
| SMTP_HOST/PORT/TLS_MODE | QQ实际设置核对后填写；`smtp.qq.com`为候选地址，连接端口/SSL或STARTTLS以当时官方与账号配置实测为准，不猜成功 |
| SMTP_USERNAME/FROM/APP_PASSWORD | 专用或经授权QQ发件账号、对应发件地址及授权码；只供后端，前端无此键。不是系统登录密码 |
| SMTP_TIMEOUT_SECONDS | 内部IO超时种子15秒，应用错误明确；一个socket超时不代表严格总耗时SLA，不自动重发未知投递 |
| DB_BUSY_TIMEOUT_MS | 内部等待种子5000；超时回滚/503，不伪报已有登记；必要调整须重跑并发验收 |
| APP_HOST/PORT | 演示127.0.0.1:8000，开发后端127.0.0.1:5000，Vite127.0.0.1:5173；端口冲突可配置但代理/来源一致 |
| COOKIE_SECURE/SAMESITE/HTTPONLY | 本机HTTP false/Lax/true；将来HTTPS才Secure=true；不放开任意跨域带凭据 |
| OTP_TTL/RESEND/FAIL_LIMIT | 已批准600秒/60秒/5次；在测试可注入时钟，不能在真实演示随意改成更方便的数字 |

没有发件配置时启动应明确“邮件依赖未配置”，邮件操作失败而不是假发码；需要演示真实注册/找回就必须准备真实QQ配置及网络。测试模式模拟成功不等于正常模式已可发信。不要求现阶段提供账户秘密，也不自动连接发信。

## 3. 初始化、升级和唯一主管理员

1. 初始化schema并验证脚本校验值；已有库先在线备份API或停服关闭全部连接后备份，不能复制一半写入文件。升级仅单进程停服执行，编号/校验/结构版本一起受控。
2. 无head归属时仅显式bootstrap模式提供现有注册/登录/本人申请步骤，不开放共享/管理接口，不增加一个无密码超级管理员或默认万能账号。正常demo启动发现head缺失或无效即停止，不能无声进入零名状态。
3. 负责人指定初始真实人选。该人按原注册邮件流程取得已验证账号、提交申请，负责人以本机初始化命令人工核对平台账号/课题组后，在一个事务中批准资料、active/admin并建立slot=1归属。此一次本机引导不由普通网站申请自动提权，不代替真实人选确认。
4. 初始化命令只在无head的bootstrap条件可用，已存在则拒绝覆盖；指定登录名解析成稳定ID，不能据邮箱误创建第二账号。演示可明确使用虚构/脱敏人员，不能写成真实管理员已参加。
5. 后续职责移交只能走FR-15的P12/API事务，不通过启动配置随意改head；关闭bootstrap，正常启动检查唯一head、schema版本、数据路径、密钥和前端构建。

后续应交付类似命令，并确保README解释参数和失败结果：

```powershell
Set-Location backend
uv run --project .. flask --app app:create_app init-db
uv run --project .. flask --app app:create_app bootstrap-head --login 指定登录名
```

真实脚本须核验上述前置，缺少邮件/申请/核对信息不得通过；不能现在运行不存在的命令或写死默认最高账号。升级和备份恢复测试的证据见verification-plan。

## 4. 开发与演示

开发两终端（以未来实现命令为准）：

```powershell
# 项目根的终端一：后端调试仅本机
Set-Location backend
uv run --project .. flask --app app:create_app run --host 127.0.0.1 --port 5000 --debug
```

```powershell
# 项目根的终端二：Vue工具及/api代理
npm.cmd --prefix frontend run dev -- --host 127.0.0.1
```

浏览器只打开Vite地址，fetch用相对`/api`，Vite转发后端；Cookie和CSRF均按浏览器看到的来源配置。调试器不对外开放，代理target固定本机，不用任意URL绕过接口策略。

演示先构建、再使用普通应用服务器：

```powershell
npm.cmd --prefix frontend run build
Set-Location backend
uv run --project .. waitress-serve --listen=127.0.0.1:8000 --call app:create_app
```

Flask配置从已知绝对路径提供`frontend/dist`，页面路由回退到index，`/api`和静态404不能回退。UI改后重新构建；记录构建版本/源码提交，避免展示旧产物。未构建时demo模式明确错误，不默默展示旧静态示意。Vite开发服务不要求演示时持续运行；前端仍是Vue。

当前不准备公网域名、Docker或Redis；有局域网/公网需求再按D-070重访网络和HTTPS，不能仅把127.0.0.1改0.0.0.0就宣称部署完成。

## 5. 日常数据与故障

用参数化SQL，PRAGMA外键每连接启用，连接finally显式close；请求失败先回滚。迁移脚本不要用会在不知情情况下提前提交的执行方式破坏原子性，Python sqlite3的executescript和连接上下文语义需按版本核对，不能凭习惯推断。

备份命令使用SQLite backup能力输出到单独文件，或完全停服关闭句柄后复制；恢复前备份现状，在另一路径验证schema、head、关系及索引，再切换DATABASE_PATH。未来如使用WAL，须按SQLite要求一起考虑相关日志，不只复制主文件；本版不要求WAL。

只清理过期临时flow/grant或脱敏日志，不因过期/撤销自动删除登记。日志记录request_id、操作、错误码及脱敏对象ID，避免请求体、密码、验证码、重置token和邮箱授权码。数据库文件不在静态目录提供，报错不显示绝对秘密配置或堆栈给浏览器。

## 6. 完成运行交付的证据

后续从干净目录按README装锁定依赖、初始化演示数据和唯一head、启动开发/演示、重启后确认持久化，再执行[测试方案](verification-plan.md)。分别记录包安装、Vue构建、应用启动、真实邮件、浏览器及FR/NFR结果；一项通过不能替代另一项。

本次已核对元数据与SQLite机制，不创建业务环境。Waitress、pytest和Flask-WTF尚未安装到项目，真实发件账号未配置，所有运行合同命令及业务验收均待验证。
