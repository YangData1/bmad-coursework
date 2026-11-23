# T-02 本机操作指南（已接受，保留个人库确认边界）

本轮只在隔离临时库完成自动演示。没有操作个人库、选择真实主管理员或发送真实邮件。以下个人库步骤供核对；须先由A明确确认目标和人选，再执行相应写入，不把本指南当已完成记录。每批最多三项。

## A．先看隔离演示

1. 在PowerShell进入项目根：`Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'`。
2. 运行`npm.cmd --prefix frontend run build`。
3. 运行`uv run --frozen python scripts/verify_bootstrap_runtime.py --output .analysis/t02-my-check-01`。已存在时换新目录名，不覆盖旧结果。

工具复制当期应用到.analysis临时目录，使用虚构`T02_虚构演示`、`t02-fictional@example.org`、`T02_FictionalPlatform`和`T02明确虚构课题组`，MockSMTP代替网络邮件；账号通过原注册/验证、原登录和本人申请API建立。没有默认生产账号、审批fixture或真实管理员参与。随机测试密码只保留在临时私有文件和进程内存，结束清理。它自动执行命令、正常启动与无界面Edge，不能当本人操作。

1. 看新目录的`bootstrap-head.log`，核对其数据库在临时目录、原ID=1及四对象提交结果。
2. 看`results.json`和`edge-demo/account-1280.png`、`approved.png`；应显示有效成员/主管理员、本人申请通过、未交付能力说明。
3. 看`repeat-refusal.log`应为HEAD_EXISTS；`no-head-refusal.log`应拒绝正常启动。自动检查成功也仍须新聊天评审和本人验收。

## B．个人库操作前先指定原账号（尚未执行）

1. 由A选择**已有系统登录名**。不要按邮箱另建身份，不自动把第一个账号当head；密码只在本机登录页输入，不发到聊天。
2. 核对本人邮箱是否已按原注册完成验证、是否确由本人登录并提交申请、申请中的平台账号/课题组是否齐全且准确；负责人用现实已有资料核对归属，记录脱敏依据。本人演示账号可以讨论，不能写成现实管理员同意。成功初始化要求当前待审核申请和本机核对值/版本一致。
3. 向助手明确确认目标数据库、指定系统登录名、该申请及核对依据。助手应先显示实际绝对数据库路径、迁移版本、是否已有head和备份/写入范围，再等待A确认。未确认前不执行个人库迁移或初始化。

如果个人库缺0003/0004迁移，当前代码会先拒绝启动；**1.3隔离验收不代表个人库已升级**。需停服备份升级后才能用当前页面准备申请。若缺账号，需本人按原注册；任何新真实发码须先说明具体收件地址及用途，获得确认后才进行。登录、查看、提交申请及引导本身不发邮件。不要发送密码或SMTP授权码。

待审核内容错误时不能直接覆盖重提；初始化会拒绝不一致资料。保留原申请，说明具体障碍再决定准备方式，不直接改SQL、伪造拒绝或提前实现1.4。

## C．确认后停服、备份并串行升级（尚未执行个人库）

1. 在所有旧服务终端按Ctrl+C，确认没有应用进程使用该库。不要删库、改摘要或改历史SQL。
2. 在项目根单终端运行`uv run --frozen python backend/manage.py init-db --mode bootstrap`。已有旧版本库时，迁移框架先使用SQLite backup，在同一数据目录保存带UTC时刻的`.bak`，再原子升级；已是最新版则零迁移。先核对命令目标确实是获准的库。配置在`instance/config.toml`或同名环境变量；不运行configure-local覆盖已有配置。
3. 保存本机备份并核对退出码0、结构版本4。失败就保留原库、备份及错误停止；不手工改版本/摘要。个人库/备份/秘密/现实资料不得加入Git。

## D．本人准备申请（如尚缺，获得相应许可后进行）

1. 构建后运行`uv run --frozen python backend/manage.py serve --mode bootstrap`，仅监听本机。
2. 打开[本机登录页](http://127.0.0.1:8000/login)，用已指定的原账号和原密码登录；查看“我的账号”原身份。已有账号不重复注册。
3. 打开“成员资格”，由本人提交正确的平台账号与课题组，确认待审核。邮箱验证、现实平台核对、本人申请是不同证据，不互相代替。已有关联冲突则停止并现实核对，不覆盖另一账号。

## E．一次本机引导（仅在明确确认后）

先停止bootstrap网页服务。项目根运行：

```powershell
uv run --frozen python backend/manage.py bootstrap-head --mode bootstrap --login 'A明确指定的系统登录名'
```

1. 看终端显示的**实际目标数据库、原账号ID、系统登录名、申请版本、平台账号和课题组**。任何一项不符就取消（确认处默认N）。命令不接收密码，不新建账号。
2. 依据已核对资料逐项输入申请版本、平台账号、课题组及脱敏核对来源。核对来源只写类别/脱敏标记，不写秘密或现实个人细节。普通空白输入不通过；申请内容/版本不一致、关联冲突或缺前置都会拒绝。
3. 确认处输入`y`才执行。短事务共同写profile、active/admin、申请approved及slot=1；保留原ID、邮箱、密码hash、auth_version等。终端成功后将脱敏核对来源和实际结果保留在本机核对记录。已有任何head都拒绝重复/覆盖，无法用此命令替换在任者。

也支持Flask本机入口：进入backend后运行`uv run --project .. --frozen flask --app app:create_app bootstrap-head --login '指定登录名'`，须已有显式bootstrap配置。该入口与manage复用同一CLI/服务。自动化调用有核对参数和`--confirm`，仍完整校验，不是绕过前置的开关。

## F．关闭bootstrap并正常登录

1. 确认bootstrap服务已停止；构建后运行`uv run --frozen python backend/manage.py serve --mode demo`。本次进程明确选择demo，覆盖本机配置中的bootstrap；今后也应显式选择正常模式。开发可用`dev --mode development`配合Vite。不要只重开一个bootstrap终端。
2. 打开[本机登录页](http://127.0.0.1:8000/login)，用**原系统登录名或原邮箱与原密码**登录；应显示有效成员、主管理员，以及其成员/管理员能力说明。成员资格页显示通过。正常启动核验恰一行有效head，无效/缺失即拒绝；正常受保护请求也复核，异常不返回本人/共享内容。
3. 退出后再登录、停止正常服务再重启，结果应保持。当前只有已交付本人功能；日常审核、成员管理、服务器/登记、任免/交接尚未交付，不能试用不存在的入口或宣称已可用。

后续更换在任者只能等FR-15正式交接交付，不能再次引导、删归属、改配置或直接SQL。需要恢复时先备份现状，在另一路径恢复并核验迁移、有效head、账号/申请/profile关系，再决定切换；未来登记完整恢复仍按后续范围验收。

## G．评审与人工状态

首轮独立评审通过、0待修改产品问题，见[评审报告](../../reviews/T-02/round-01/report.md)。A已完成10项本人检查及最终汇总后明确接受T-02，见[本人记录](manual-acceptance.md)、[接受决定](acceptance-decision.json)及[最终收口](closeout.md)。个人库/现实人选未执行，本指南B—F仍需真实目标、人选和明确确认，不因本次接受自动运行。旧新评审请求和开发报告保持原时点事实。

## H．本次本人隔离环境的准确入口

以下辅助器只操作.analysis内独立应用副本，保持已评审产品源码，不读取个人库配置。目录为`.analysis/t02-isolated-manual-20261123T091559Z-c7c4d9`，数据库在该目录`instance/app.sqlite3`；虚构登录名`T02_虚构演示`、原账号ID=1，邮箱`t02-fictional@example.org`，平台账号`T02_FictionalPlatform`、课题组`T02明确虚构课题组`。A已亲手完成引导，现在active/admin、申请approved/版本2、唯一head指向原ID=1。

项目根执行`uv run --frozen python evidence/acceptance/T-02/manual-tools/manual_runtime.py status`只读核对；`start-normal`以demo启动8020，浏览器打开http://127.0.0.1:8020/login。随机工具密码只在该副本private-test-login.json，由本机编辑器查看，不贴聊天或Git。`head`只在当初无head时交互引导，现再次执行应HEAD_EXISTS，不能重置环境或覆盖在任者；`check-no-head`仅用于当初未引导状态。Ctrl+C停止。目录被本机清理后需重新准备隔离副本，不能把个人数据库替换进来。

A实际本人操作、先前状态差异核对及原话均在manual-result-001—006和manual-acceptance中。辅助器/自动结果不是额外人工通过；不需为本次收口重复操作或真实邮件。
