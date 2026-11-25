# 故事1.9本人检查指南

当前为开发交付准备；不是已完成人工检查。先完成新聊天独立评审，随后由A明确开始本人检查。每次只执行一批，最多三项，收到实际反馈后再记录；密码、验证码、授权码均不要发到聊天或截图。

## 隔离入口

所有操作只在本故事新建的虚构副本；与个人库、1.8真实QQ环境及旧故事人工副本无关。源码/构建变化时工具会拒绝复用，须另prepare并保留原副本。五个虚构账号由原注册/申请API和T-02真实CLI建立，甲乙经正式审核获批；没有直接改库制造正常撤销或找回。所有收件均为MockSMTP，不会实际投递。

先在PowerShell进入项目根：

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
uv run --frozen python scripts/password_reset_manual.py start --port 8019
```

此终端直接运行Waitress，检查期间保持；Ctrl+C停止。同一工具再次start沿用同库。需要重启时仅停止此服务，不广泛结束Python进程。首轮开发准备见[manual-session-01](manual-session-01/preparation.json)，S19-R1-001修复后的新副本见[manual-session-02](manual-session-02/preparation.json)，启动smoke不算A操作。

另一个终端按需执行：

```powershell
uv run --frozen python scripts/password_reset_manual.py open-login
uv run --frozen python scripts/password_reset_manual.py open-browser --profile head
uv run --frozen python scripts/password_reset_manual.py open-browser --profile old1
uv run --frozen python scripts/password_reset_manual.py open-browser --profile old2
uv run --frozen python scripts/password_reset_manual.py open-browser --profile resetter
```

本机记事本显示本工具新生成的虚构登录密码，不打印到聊天。head用`Review_主管`，old1/old2都用`Review_甲`，resetter开始保持未登录；四个profile是独立Cookie。甲原ID2、邮箱`review-fictional-1@example.org`；乙原ID3、邮箱`review-fictional-2@example.org`。不要将共享Cookie的两个标签页当成两份登录。

页面发码后，用下面命令在本机查看最新目标及本用途Mock验证码；只在网页填写：

```powershell
uv run --frozen python scripts/password_reset_manual.py open-inbox
```

需要只读核对原ID、资格、版本及消费状态时运行`uv run --frozen python scripts/password_reset_manual.py status`；输出不含密码hash、码或能力摘要。需要再建新副本时使用`prepare --output evidence/acceptance/1.9/manual-session-03`，保留01/02原记录；不要重复使用已存在输出目录。

## 第一批：M-01—M-03

1. **M-01 独立登录与有效对照。** head、old1、old2分别登录，核对甲的两窗口同为原身份。甲在“账号查找”查`ReviewPlatform_B`，确实看到乙当前邮箱/虚构课题组；head的管理页仍可用。resetter保持未登录。
2. **M-02 公开找回与错误定位。** resetter由P01“通过当前邮箱找回密码”进入P03。先填错误邮箱观察就近文字错误/焦点，再向甲当前邮箱发码；页面清楚说明步骤、目标、60秒重发及原10分钟截止。使用一次错误六位码应拒绝，目标保持，码输入清空。
3. **M-03 验证及相同密码。** 用最新正确Mock码进入P03同页的新密码步骤。先填甲的当前虚构密码，应提示不能相同、原密码仍可用，允许在剩余截止前重新填写。不要刷新，不要将密码发给助手。新密码可自行选择合规虚构值，仅本机记住。

本批反馈只需逐项说明符合/不符及界面现象；这不代表后续检查或接受。

## 第二批：M-04—M-06

1. **M-04 完成重置。** 在resetter设置不同于当前的合规新密码；成功明确回P01，不能自动进入账号。原ID、邮箱、资格及角色保持。
2. **M-05 全部旧登录。** old1保留原共享页、old2保留账号页，分别切回/刷新，应先清旧内容、回P01并显示“密码已重置、使用新密码”小窗口。原旧Cookie的新受保护请求应401/SESSION_RESET；关闭提醒时会清理本浏览器的失效登录，成功后仍在P01、没有免输密码继续按钮。此时直接访问`http://127.0.0.1:8019/api/me/account`为401/LOGIN_REQUIRED，无本人或共享数据；浏览器后退不能复活内容。关闭后可进入P03，切去Mock收件箱再切回/重新打开不应被同一旧事件反复送回登录；验证码/新密码步骤切回后仍可继续，刷新丢失内存流程则按原规则重办。清理未确认时应显示错误/允许核对重试，不谎称已清理。
3. **M-06 双入口及其他人。** head原会话仍正常；分别以甲原邮箱和原登录名尝试旧密码，均拒绝；用新密码分别进入原ID2。技术竞争及全部入口直请求另由自动证据覆盖，不声称A手工执行屏障并发。

## 第三批：M-07—M-09

1. **M-07 旧邮箱凭据失效。** 乙在独立会话用原密码登录。resetter先退出甲，在P03向乙旧邮箱发码并验证，停在新密码步骤；乙通过P05真实换到`revoked-current19@example.org`。回resetter使用旧重置凭据提交，应拒绝、乙密码不变。旧邮箱也不能再为原ID3开始找回；不要复用旧码。
2. **M-08 真实撤销。** head在P10选择乙，核对目标后普通确认撤销。原账号和资料保留；甲作为有效查询者仍能查到乙新邮箱和“成员已停用”提示。原旧邮箱grant不能恢复可用。
3. **M-09 撤销后找回。** resetter重新从乙新邮箱办理并设置不同新密码，再以新邮箱或原登录名登录原ID3。必须仍为revoked、没有共享/管理入口，直接查找API应403且无共享资料；甲的有效查询仍有乙当前联系资料。

## 第四批：M-10—M-12

1. **M-10 Mock发送结果。** 仅工具终端运行`uv run --frozen python scripts/password_reset_manual.py mail-failed`，使用尚未找回过的虚构账号邮箱发码；页面明确失败、禁止验证，不恢复旧码。再运行`mail-unknown`，对另一尚未找回过的账号发码，应说明发送结果未确认，收到本工具当前正确码仍可验证。最后运行`mail-accepted`恢复模拟正常结果。合法重发仍须60秒，禁止用操作工具缩短正式数值。
2. **M-11 刷新与到期。** P03发码或验证后刷新，流程能力应丢失，不能凭邮箱恢复已消费码或第二份grant；重新办理遵守原60秒。若检查10分钟实际截止，则记录等待起止后，至原截止再提交应拒绝，验证后不另延长窗口；没有实际等待则到期人工项保持未执行，自动边界证据不冒称本人完成。
3. **M-12 键盘和窗口。** 在1280×720 CSS像素/100%、1440px及窄电脑窗操作Tab/Enter；标签、可见焦点、文字错误、步骤和剩余时间可读，长邮箱能完整查看、页面可纵向滚动、控件不挤成小尺寸。输入错误不只变颜色；可先用未获资格虚构账号通过P05换成长地址，再从该当前地址找回。

## 第五批：M-13—M-15

1. **M-13 结果不明及核实反馈。** 先对照自动Edge结果中的真实响应丢失证据：验证未知不能重签grant，最终未知引导到已有登录页手工核对，不自动重放。若A未亲自注入网络故障，只记录“已查看开发证据”，人工故障操作保持未执行；需要操作时再由助手逐步指导，不补写通过。身份核实失败只能提示重试，不能误报重置或撤销。
2. **M-14 head原归属。** head先准备一份旧登录；在另一独立窗口由其当前邮箱正常找回，新密码重新登录仍是原ID1/唯一head，原旧管理请求失效。没有角色任命、降级或交接操作。
3. **M-15 同库重启。** Ctrl+C停止本故事隔离服务，再用同一start命令启动；甲/乙/head使用各自新密码登录仍为原ID，旧密码继续拒绝，乙资格仍撤销，当前邮箱及联系结果保持。重启不能恢复旧码或旧grant。

## 真实QQ与验收边界

上述均为Mock本人检查。真实QQ尚未安排；实施前须另列新隔离环境、发件/收件地址、用途和预计数量，由A明确确认后才发送，不沿用1.8的一封邮件授权。真实收信→用码→新密码双入口→全部旧登录拒绝闭环仍待验证。

所有批次反馈记在[人工记录](manual-acceptance.md)，开发自检、证据查看、本人操作和最终明确接受分别记录。1.9在独立评审和本人接受前保持review；完整NFR、未来登记/任免/交接仍按正式故事接续。
