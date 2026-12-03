# 2.5本人检查指南（待独立评审后逐批执行）

这是操作指南，尚无A人工结果。先完成新聊天独立评审，再回本开发聊天；不要一次执行所有批次。每批最多三项，按真实观察反馈。所有命令只用项目根目录`D:\UserData\Documents\ChatGPT\软件工程项目`的PowerShell窗口，使用本工具新建的虚构副本，不启动个人库。

## 批一：目录、版本与新环境（M01—M03）

1. **M01** 在本开发聊天开始本人检查；PowerShell执行`Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'`，再执行`git rev-parse HEAD`，应为`a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a`。开发聊天会先核对交付manifest、当前源码/构建、隔离配置及评审结果；不一致时先停，不用旧副本凑检查。此处不执行git add/commit/push。
2. **M02** 执行`.venv\Scripts\python.exe scripts\update_registration_manual.py prepare`，再执行`.venv\Scripts\python.exe scripts\update_registration_manual.py start`。应新建2.5虚构副本并启动`http://127.0.0.1:8025/login`。旧库不删、真实邮件0。失败时提供失败命令及错误码，不贴任何密码/配置内容。
3. **M03** 执行`.venv\Scripts\python.exe scripts\update_registration_manual.py open-login`在本机记事本查看该副本的虚构随机口令；随后执行`.venv\Scripts\python.exe scripts\update_registration_manual.py open-browser --profile owner`、`.venv\Scripts\python.exe scripts\update_registration_manual.py open-browser --profile viewer`分别打开独立Edge窗口。owner登录`Review_甲`，viewer登录`Review_长资料`，口令取本地新文件。确认进入账号页后反馈；不要将口令发到聊天。若窗口/账号不符，停在登录前并反馈所用profile/登录名。

## 批二：创建与延期说明（M04—M06）

4. **M04** owner进入服务器列表，选“虚构更新完整服务器…”；选择具体预计，填北京时间`2090-01-02 20:00`，保存本人使用登记。应显示原ID、版本1、未结束和创建更新时间；修改表单尚未提交时已保存摘要不变。viewer进入同一完整名称，应看到甲的计划/当前联系资料，自己的本人区仍可创建。反馈原ID/版本及两窗口看到的值。
5. **M05** owner将新预计改为`2090-01-02 21:00`，本次说明清空后保存。应就近提示非空白说明必填、焦点到说明，原计划/版本/最后更新时间不变。补“虚构实验需要继续运行”后再保存，应变版本2、显示新预计/本次说明和新更新时间，无确认弹窗。viewer点“核对已保存结果”后应一致。
6. **M06** owner把预计提前至`2090-01-02 18:00`并清空说明，直接保存应成功（版本3），说明为本次空值。填写过去时间或等于提交时刻不应保存；用明显过去日期检查，随后改回合法未来。只填写日期不完整也不能保存。反馈拒绝时原值/时间是否保持，不要求手工精确命中毫秒边界。

## 批三：切换、键盘与显示（M07—M09）

7. **M07** owner从具体改“无法预计”，留空说明保存应拒绝；补“虚构下一阶段无法预计”后保存应成功（版本4，具体时刻清空）。再改具体未来`2090-01-02 19:00`并清空说明，应成功（版本5）。确认动态必填/选填文字与动作一致。
8. **M08** 使用Tab在预计选项、日期、说明、保存之间移动，观察可见焦点；说明写多行长文字及字面`<script>文本</script>`，应完整显示为文字而非执行。提交前摘要保持，保存成功才变化；查看/刷新不改最后更新时间。若显示/焦点不符，提供窗口大小、字段和具体动作，暂停该项。
9. **M09** owner和viewer在1280×720/100%下查看；调整到1440px及约900px窄窗，标签/主按钮/长说明可读，宽表在自身区域滚动而非整页溢出。预计是人工计划，不表示AutoDL真实释放；正常结束仍先自行在AutoDL释放本次相关本人占用，本次虚构环境不操作真实平台。过期/unknown边界技术证据由报告接续，不要求等待到2090年。

## 批四：两旧页、原ID结束与新条（M10—M12）

10. **M10** 执行`.venv\Scripts\python.exe scripts\update_registration_manual.py open-browser --profile owner-second`开另一独立窗口并登录同一`Review_甲`。两个窗口都进入同目标，点“核对已保存结果”取得同版本；第一窗口把预计提前到`2090-01-02 17:00`保存，第二旧窗口把预计改`2090-01-02 18:00`且说明留空保存，应先报“本次未保存，请刷新…”版本冲突，不能覆盖第一窗口的内容/时间。若身份切回触发后台读取，仍不能给旧草稿自动套新版本。
11. **M11** 第二窗口点“刷新最新计划后手动修改”，应载入17点，旧草稿不自动提交。手动再改18点，因相对17点延期而须说明；补说明保存后，viewer重读应看到同一新值/说明/更新时间。反馈两窗口版本和viewer结果。
12. **M12** owner结束本人登记：弹窗核对完整目标/原ID/当前计划及先释放占用提示；先取消应无写入，再明确确认。原条应self结束，viewer重读移除该行；需要时新建unknown登记N，应不同ID。旧窗口向原R的更新不得重开R或影响N。受控两序竞争、旧请求及晚响应由开发报告中的实际API/Edge矩阵核对，不要求A模拟线程调度或自行拼请求。

## 批五：异常证据、重启与接受边界（M13—M15）

13. **M13** 回本开发聊天逐项核对报告中结果不明/原ID读取、晚成功/晚失败、失权/CSRF/故障/503的实际证据及排除项。有疑问由开发聊天提供最多三项的受控复测，不让A自行删除库、改权限或运行未给出的脚本。网络不明应先核对，不重放；有新N时仍按原R核对，不能反推历史请求。
14. **M14** 在PowerShell执行`.venv\Scripts\python.exe scripts\update_registration_manual.py stop`停止本副本，再执行`.venv\Scripts\python.exe scripts\update_registration_manual.py start`启动，重开既有owner窗口（必要时原口令登录）。新未结束N、最新计划/说明/版本/更新时间应在页面保持。执行`.venv\Scripts\python.exe scripts\update_registration_manual.py status`，由开发聊天核对原结束R及虚构DB状态；不把AI落库核对冒称本人亲自并发/后台操作。
15. **M15** 执行`.venv\Scripts\python.exe scripts\update_registration_manual.py stop`，再执行`.venv\Scripts\python.exe scripts\update_registration_manual.py status`应显示本副本无仍运行的已核对进程。汇总每项实际结果/不符处；明确剩余Git六项/D22-01和未来停用/启用/角色义务、实验A观察未结算。只有A后续明确接受才可标done，本指南或AI预检不代填接受。

## 复测与交接约定

已有技术证据仅复用于同版本/同字节范围；若评审修复改变产品，先说明影响、重建/重测并更新指纹，再给受影响的本人补查。无需重做未受影响的同版本操作。本人结果按实际回复追加记录，原失败/不符/补查原因均保留。

必要的新聊天只用于独立评审，目录仍是本项目根，不复制X/Y实验目录；请求见`independent-review-request.md`。评审聊天完成后回本开发聊天安排本指南，每批最多三项。
