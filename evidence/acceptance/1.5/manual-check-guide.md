# 故事1.5人工检查指南

目前仅完成开发自检，以下均待A操作；不要把机器结果当本人验收。每批最多三项，反馈可以直接写“M-01—M-03符合”或说明具体异常。独立评审和最终接受分别记录，不因检查符合自动done。

全部在当前项目根目录的PowerShell执行。工具只用虚构隔离副本和MockSMTP，不打开个人数据库、不真实发信。当前已有已自检的隔离副本；若提示源码/构建不一致，重新执行`uv run --frozen python scripts/lookup_manual.py prepare`，旧副本保留。需要重新构建时先`npm.cmd --prefix frontend run build`。

## 第一批：启动并找到联系人（M-01—M-03）

1. **M-01 启动。** 在项目根执行`uv run --frozen python scripts/lookup_manual.py start`，保留终端。打开[隔离登录页](http://127.0.0.1:8015/login)。另一个PowerShell在同项目执行`uv run --frozen python scripts/lookup_manual.py open-login`，记事本只显示本工具新建的虚构测试账号和随机口令；不要贴到聊天。预期页面正常，使用8015而非个人服务。
2. **M-02 以甲登录。** 系统登录名`Review_甲`，密码用上一步虚构口令。用Tab和Enter登录，点击完整文字“账号查找”。预期左侧高亮，页面说明不必选服务器，有“完整平台账号”标签；不需要真实邮箱注册或发送验证码。
3. **M-03 查乙。** 输入`ReviewPlatform_B`并查询。预期同页显示平台账号`ReviewPlatform_B`、课题组`虚构课题组乙`、邮箱`review-fictional-2@example.org`。不要求先找服务器；不自动发信，不出现“服务器空闲”。

## 第二批：输入、长资料与未获批身份（M-04—M-06）

1. **M-04 纠错/空结果。** 先输入全空白，预期字段旁错误且焦点回输入；再查`reviewplatform_B`，预期“无对应信息”，不沿用乙邮箱；再用首尾带空格的`ReviewPlatform_B`查询，预期匹配乙。
2. **M-05 长资料。** 在另一PowerShell执行`Set-Clipboard -Value ('<img src=x onerror=alert(1)>_' + ('长账号' * 28))`，回P08粘贴并查询。预期原样显示该平台文本、以`<script>fictional</script>`开头的虚构课题组，以及`long.`后50个x、域`fictional-long-contact.example.org`的完整邮箱；没有图片/弹窗。1280×720/100%、1440px及更窄电脑窗均能滚动完整阅读，不靠悬停。
3. **M-06 未获批。** 另开Edge InPrivate作为独立身份，用`Review_普通管理员`及相同虚构口令登录（名字只是测试名，实际是pending普通申请人）。预期只有本人事务导航；直接打开[查找页](http://127.0.0.1:8015/platform-accounts)无共享结果。原甲常规窗口仍能查到乙。

## 第三批：目标停用与本人失权（M-07—M-09）

这三项是明确受控测试状态，正式撤销网页尚属故事1.6；不是现实撤销或完整1.6验收。以下命令只允许本故事隔离副本、有效普通成员，不能作用于head。

1. **M-07 目标停用。** 甲保持P08，另一个PowerShell执行`uv run --frozen python scripts/lookup_manual.py target-revoke`。甲重新查询乙，预期仍有正确课题组/邮箱，同时明确“成员已停用，实际使用情况未确认”。
2. **M-08 查询者失权。** 执行`uv run --frozen python scripts/lookup_manual.py query-revoke`，再切回甲窗口。预期先清联系资料、回登录页小窗口；点击“查看成员资格”能到本人结果，无需把资格撤销当密码失效。关闭提醒也不回旧共享页。
3. **M-09 旧页/退出/范围。** 甲后退或重新打开P08，预期不恢复联系资料；本人事务仍可达。退出后重开受保护页要求登录。确认没有成员目录/站内发信/服务器功能/自动控制入口。机器的逆序响应与断网故障测试另见报告，不要求以普通人工点击冒充竞争证明。

若希望从头再测，停止8015终端（Ctrl+C），重新`prepare`再`start`。这会创建新副本，不修改旧轮。全部反馈收齐后仍须单独展示最终汇总并由A明确是否接受；本次交付停止在review。
