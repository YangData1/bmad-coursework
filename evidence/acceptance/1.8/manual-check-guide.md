# 故事1.8：本人检查指南（尚未执行）

以下每批最多三项，必须由A实际操作并反馈。开发测试、截图和本指南不代替人工验收；人工记录见[manual-acceptance.md](manual-acceptance.md)。独立评审先在新聊天进行，本次只交付指南，不自动开始本人验收。

## 隔离环境与启动

只使用本故事工具新建的`.analysis/review-isolated-email-change-manual-*`副本和MockSMTP。数据库绝对路径及源码匹配由被忽略的`.analysis/email-change-manual-location.json`定位；本轮实际准备和启动证据见[manual-session-01/preparation.json](manual-session-01/preparation.json)及[manual-smoke-01/results.json](manual-smoke-01/results.json)。注册/申请/指定head引导/审核前置全部走正式原API/CLI；未代执行任何撤销或换邮箱。

项目根已构建；在PowerShell执行：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
uv run --frozen python scripts/email_change_manual.py start --port 8018
```

该终端持续运行服务。另开终端，同样进入项目根，再执行：

```powershell
uv run --frozen python scripts/email_change_manual.py open-login
uv run --frozen python scripts/email_change_manual.py open-browser --profile head
uv run --frozen python scripts/email_change_manual.py open-browser --profile member
uv run --frozen python scripts/email_change_manual.py open-browser --profile target
```

这会按本人执行命令打开三个独立Edge配置，登录地址均为[隔离登录页](http://127.0.0.1:8018/login)。用本机文本窗口中的**本次新生成虚构工具口令**登录：head窗口`Review_主管`，member窗口`Review_甲`，target窗口`Review_乙`。不要将口令文件贴到聊天、截图或Git；不会要求SMTP授权码。

需要查看本次虚构换邮箱验证码时，在第二终端执行：

```powershell
uv run --frozen python scripts/email_change_manual.py open-inbox
```

该命令只打开本工具的Mock收件箱。按`recipient`找到**最后一项**对应目标的`code`；若尚未发过Mock邮件会明确提示。它不是QQ收信，也没有真实投递。本指南中所有example.org地址均为虚构测试标识。

## 第一批：M-01—M-03，验证前旧地址

1. **M-01 登录及入口。** 甲的“我的账号”显示`Review_甲`、`review-fictional-1@example.org`、有效成员/普通账号；“更换本人邮箱”位于同页，完整文字导航与标签可见。预期没有要求旧邮箱验证码或额外密码确认。
2. **M-02 发码但不完成。** 甲填写`manual-member18@example.org`，用Tab/Enter点“获取换邮箱验证码”。预期当前生效邮箱仍为旧址，待验证目标为新址，有60秒重发提示；按钮处理中防重复，发码后焦点到验证码。打开Mock收件箱查看本次码，先不提交正确码。
3. **M-03 其他成员查旧值。** 乙进入“账号查找”，输入`ReviewPlatform_A`查询。预期课题组仍为虚构课题组甲，邮箱仍为`review-fictional-1@example.org`；甲只发码并未替换联系或登录邮箱。

## 第二批：M-04—M-06，验证与登录联动

1. **M-04 输入一次错误码。** 在甲窗口输入一个与Mock收件箱不同的六位ASCII码。预期字段旁提示错误、验证码输入清空、目标和普通输入保持、当前邮箱仍旧址。不要连续试满五次，本项只做一次；五错边界有自动证据。
2. **M-05 完成换绑并重新查找。** 甲使用本次正确码点“验证并更换邮箱”。预期明确核对成功，原会话继续显示`Review_甲`和新邮箱，资格/角色保持。乙重新查询`ReviewPlatform_A`得到新址，平台账号/课题组保持。
3. **M-06 新旧邮箱登录。** 甲退出，用旧邮箱配同一本次工具口令登录应拒绝；改用`manual-member18@example.org`和原工具口令成功，仍为`Review_甲`。原ID保持另有自动落库证据，不要求本人从页面猜ID。

## 第三批：M-07—M-09，真实撤销联动

1. **M-07 原登录名继续有效。** 甲退出后使用`Review_甲`与原口令登录。预期仍显示新邮箱、有效普通成员，与新邮箱入口同一身份。
2. **M-08 正式撤销乙并观察旧页。** 乙先留在已查到甲资料的P08。主管窗口进入管理→成员管理，选择`Review_乙`，核对目标后确认撤销。乙切回/刷新旧页后应清共享结果、回登录页提醒；点“查看成员资格”能办理本人事务，账号保留。
3. **M-09 撤销后本人换邮箱。** 乙进入“我的账号”，按相同步骤验证并换为`manual-revoked18@example.org`。预期仍为撤销资格、无账号查找入口；甲查询`ReviewPlatform_B`能得到乙新邮箱及“成员已停用，实际使用情况未确认”。不能因换邮箱恢复共享权。

## 第四批：M-10—M-12，角色与页面/持久化

1. **M-10 主管理员换邮箱。** 主管在自己的P05验证并换为`manual-head18@example.org`。预期原登录名、主管理员角色及管理入口保持，没有新增或丢失主管理员。
2. **M-11 键盘、长文本及窗口。** 在P05填写一个足够长但有效的虚构新地址（例如`long.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx@example.org`），检查1280×720 CSS像素/100%、1440参考及窄电脑窗的完整地址、标签、焦点/Tab、44px控件和局部滚动；可仅检查输入后取消/离开，不必再次换绑。自动Edge已检查长待验证目标/失败/未知提示；若本人想发码检查也只在本Mock副本，明确属于本人新增操作。
3. **M-12 同库重启。** 服务终端Ctrl+C停止，再运行同一`start --port 8018`命令。三个窗口刷新或重登，甲/乙/主管已更换地址分别保持，乙仍撤销、甲仍有效普通成员、主管职责保持。若Ctrl+C未返回提示符，先报告实际状态，不能把重新敲命令当已重启。

完成每批后，只反馈本人执行的步骤及实际结果。12项符合仍需先展示最终汇总，最后由A另行明确是否接受；真实QQ收信和独立评审未完成时不能标done。

## 真实QQ收信另行安排

当前仅MockSMTP，真实发信0。以后先明确**测试库绝对路径、收件地址、换邮箱用途和邮件数量**，等待A明确确认后再进行。SMTP秘密仅在本机设置，不贴聊天，不从个人配置自动抄取；服务接受、实际收信和用码成功分别留证。此前1.1真实收信不能代替本故事。
