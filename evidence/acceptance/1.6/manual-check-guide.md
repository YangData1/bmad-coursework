# 故事1.6本人检查指南（待独立评审后操作）

当前只是指南与全新隔离前置，A本人结果/接受均未记录。每次只发一个批次、最多三项；收到实际反馈后再接下一批，不把总体“符合”反填尚未下发项目。机器证据见[报告](report.md)，人工记录见[待填表](manual-acceptance.md)。


本轮实际接续：甲已由A点击确认正式撤销。原计划中的甲取消需用仍有效的Review_长资料补查；M-08有效查询者改为仍有效的主管账号。下方原五批保留原计划时点，当前按聊天每次最多三项接续，详见文末“甲已撤销后的实际接续”。不重新prepare或改库恢复。

## 运行与隔离

全部命令从项目根PowerShell运行：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
```

本轮全新副本已准备，位置由`.analysis/revocation-manual-location.json`指向。当前源码/构建与副本不一致时工具拒绝；需重新准备时运行`uv run --frozen python scripts/revocation_manual.py prepare`，另建目录并保留旧副本，不能以重新准备覆盖已做的人工操作。

终端一启动后保持运行：

```powershell
uv run --frozen python scripts/revocation_manual.py start
```

默认本机`http://127.0.0.1:8016/login`；端口占用可改`start --port 8017`，下面打开浏览器也带相同`--port 8017`。停止用启动终端Ctrl+C。只有副本内的本机配置与虚构库，邮件始终MockSMTP。不要运行主项目个人库的init-db/serve。

终端二按需要运行：

```powershell
uv run --frozen python scripts/revocation_manual.py open-login
uv run --frozen python scripts/revocation_manual.py open-browser --profile head
uv run --frozen python scripts/revocation_manual.py open-browser --profile member
uv run --frozen python scripts/revocation_manual.py open-browser --profile target
```

open-login只在本机记事本打开本工具新生成的虚构口令，不向聊天/终端/证据打印。三个浏览器分别使用副本内独立Edge配置，不用多个共享Cookie标签或多个InPrivate窗口冒充独立用户。

| 专用浏览器 | 虚构登录名 | 当前前置 |
| --- | --- | --- |
| head | Review_主管 | 有效主管理员 |
| member | Review_甲 | 有效普通成员，平台ReviewPlatform_A |
| target | Review_乙 | 有效普通成员，平台ReviewPlatform_B |

三者密码使用本轮工具生成值，只在本机查看；不使用个人凭据。另有Review_长资料和Lookup_长邮箱供长文本观察。所有成员通过原注册/验证/申请、真实CLI及正式审核API形成，尚未执行撤销。

## 第一批：运行和旧会话前置

1. **M-01**：运行启动命令；打开本机入口，确认“运行准备/本人登录”可用，记录实际Edge版本。预期本机正常demo，非旧静态示意。
2. **M-02**：在head专用浏览器登录Review_主管，从“管理→成员管理”进入同页，滚动找到“成员资格维护”。预期可见当前成员及当前角色。
3. **M-03**：member和target专用浏览器分别登录甲、乙，均从“账号查找”查ReviewPlatform_B，保持页面打开。预期均看到乙的虚构课题组及`review-fictional-2@example.org`，暂时无停用提示。

## 第二批：确认、取消和正式撤销

1. **M-04**：head选择甲，打开撤销窗口，Tab检查焦点并取消。预期说明目标/影响，无强制原因/输入账号；取消后甲仍有效，焦点回到可用按钮。再选择head本人，应显示管理人员保护而无撤销按钮。
2. **M-05**：head选择Review_长资料，分别在1280×720 CSS像素/100%、1440px参考和较窄电脑窗查看完整资料及确认窗口，然后取消。预期文字可读，Tab不越出窗口、背景不可操作，页面主要操作可达。
3. **M-06**：head核对最新成员列表，选择乙并确认正式撤销。预期当前所选账号明确为乙，保存后显示资格已撤销；已核对平台、课题组和邮箱保留，不表示实际任务停止。

## 第三批：真实收权、联系方式和本人事务

1. **M-07**：切回乙原共享页面，重新查找或刷新。预期共享内容清除，P01撤销提醒可达，“查看成员资格”进入本人P04，原账号仍有效；后退不能恢复共享资料。
2. **M-08**：甲继续查ReviewPlatform_B。预期乙课题组与邮箱仍可见，并有“成员已停用，实际使用情况未确认”，与乙本人无共享权分别成立。
3. **M-09**：head选择甲并正式撤销；切回甲原P08，按提醒进入本人“成员资格”。预期甲同样失去共享入口，仍能办理原账号本人事务；本次不通过任何改库工具制造撤销。

## 第四批：原账号重申、拒绝和补正

1. **M-10**：甲在P04用原平台ReviewPlatform_A及虚构课题组重申，观察pending；手动访问`/platform-accounts`。预期待审不恢复共享权，P04仍能查看本人内容。
2. **M-11**：head在同一P10选择甲当前申请，未通过并填写明确虚构原因；甲查看原因，修改课题组后补正重提。预期拒绝及新pending均无共享权限，旧已核对资料不会被草稿直接替代。
3. **M-12**：head依据本次虚构材料重新核对并通过；甲切回P04/P05，再进入账号查找。预期原账号仅恢复普通成员资格，无管理入口，能够查询乙，乙仍停用且联系保留。

## 第五批：重登和重启（两项）

1. **M-13**：乙退出后用同一原账号/原密码登录，前往成员资格。预期保持revoked，历史提醒不无限重复；关闭提醒不带回共享旧页。不得把登录当恢复资格。
2. **M-14**：终端一Ctrl+C停止，再用同一start命令启动；head和甲核对本人当前角色、乙当前资格及联系方式。预期原ID/本轮状态保持，未重新prepare或引导head。

数据库并发、取锁后失权、事务故障、响应丢失/晚响应、Cookie另失效和精确零泄露由技术证据支持，不要求A冒充已经手工控制这些故障。需要复核时逐项另给不超过三项的指导。未来服务器登记/找回/任免/交接仍待相应故事；不为本次人工操作提前开发。

收到各批实际结果后，只记录对应项目。全部检查与独立评审闭环后，再单独提交最终汇总由A决定是否接受；当前没有最终接受问题或done授权。


## 甲已撤销后的实际接续

2026-11-24T16:53:39.249172+08:00 依据A实际说明调整操作前置；原正式AC、14项检查目标和资格规则不变，已确认项不重复计数：

| 接续批次 | 最多三项 | 前置/边界 |
| --- | --- | --- |
| 第三批 | M-04补取消/焦点；M-07乙失权及本人页；M-09补甲本人页 | 用有效Review_长资料补取消，保留甲乙当前revoked；暂不提交申请 |
| 第四批 | M-08有效查询者联系停用目标；M-10甲原账号重申；M-11真实拒绝及补正 | M-08使用仍active的主管账号，继承成员能力；甲重申不恢复权限 |
| 第五批 | M-12重审获批；M-13乙重登；M-14同库重启 | 原ID、普通成员、乙继续停用及原资料/状态保持 |

各批仍须先实际操作再反馈。本轮补充说明不是全部检查完成或最终接受；原第二批反馈、状态差异及补充说明均保留。


## Windows下M-14的Ctrl+C无响应接续

2026-11-24T17:20:29.382117+08:00 A实际报告Ctrl+C没有明显反应，原服务仍在监听8016；不计重启已通过。start工具使用CREATE_NO_WINDOW，Ctrl+C可能不传给独立子进程。保留源码及原指南历史，改用本轮[限定副本停服辅助](manual-session-03/stop-isolated-service.ps1)。在新PowerShell切到项目根后运行：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
& './evidence/acceptance/1.6/manual-session-03/stop-isolated-service.ps1'
```

辅助仅核对8016监听PID确属当前指针所指虚构副本后停止该服务，输出STOPPED或ALREADY STOPPED后才重启；若REFUSED先反馈，不使用广泛kill命令。机器已用-CheckOnly核对作用域，不冒称A完成停止。然后回原已恢复提示符的服务终端，只启动一次：

```powershell
uv run --frozen python scripts/revocation_manual.py start
```

出现虚构隔离库/MockSMTP和8016网址后保持运行；终端不出现新PS提示符、不持续打印日志是前台服务等待的正常表现。本人刷新原三个窗口核对主管/甲/乙状态和联系资料，再反馈M-14。本次只处理重启，M-12/M-13已有本人确认不重做；最终汇总和明确接受仍须另行完成。


## M-14：用户终端禁止.ps1时的最新接续

2026-11-24T17:26:28.216331+08:00 A实际.ps1加载被执行策略阻止，原方法未完成停止，原报错及指导历史保留。此时不修改系统/用户执行策略，不提权，也不通过执行策略参数强制运行.ps1。使用当前PowerShell内可直接执行的原生命令：复制[文本中的完整命令](manual-session-03/stop-isolated-service-interactive.txt)粘贴到当前终端；命令只定位8016的当前监听PID并匹配本轮虚构副本服务路径后Stop-Process，不匹配就REFUSED。只读判断已核对，实际停止尚待本人。

本批只执行停止并反馈输出，先不重复start；之后由助手只读确认端口释放，再接续同库启动和三窗口检查。最新操作请求见[M-14-restart-request-03](manual-session-03/M-14-restart-request-03.json)，M-12/M-13已确认无需重做。


## M-14停服已确认后的当前步骤

2026-11-24T17:28:33.138757+08:00 本人直接命令返回STOPPED，8016端口已只读确认空闲；虚构库状态保持。此前“先不start”属于等待核对端口的历史步骤，已完成。现在按[最新接续](manual-session-03/M-14-restart-request-04.json)在项目根运行同一个start一次，并在原三个Edge窗口刷新核对角色/联系资料/乙仍无共享权限，等待实际反馈。不要重新prepare或引导；未收到重启后页面结果前M-14仍不记通过。


## 本轮本人检查已完成，等待明确接受

2026-11-24T17:37:37+08:00 A已逐批确认14/14项符合，原停服失败及后续重测历史保留，停止/重启接续无需再次执行。当前只等待[最终验收汇总](final-acceptance-summary.md)后的单独明确接受；原指南中的待执行文字保留历史时点，以[人工总表](manual-acceptance.md)为当前结果。规格in-review、原生review和accepted_at空保持。


## 本轮已接受

2026-11-24T19:18:35.855629+08:00 A在14项本人检查和最终汇总后明确“接受故事1.6”，当前规格/原生done，计8点/累计42点。原操作/待接受说明保留历史，当前以[接受决定](acceptance-decision.json)、[本人记录](manual-acceptance.md)和[收口](closeout.md)为准；不要求重复人工检查，不开始下一故事。
