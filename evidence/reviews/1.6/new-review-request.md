# 新聊天独立评审请求：故事1.6

下面内容可直接交给新评审聊天。本开发聊天只完成顺序自检，尚无本故事独立评审结果。

```text
请使用已安装bmad-code-review，独立评审故事1.6“撤销普通成员资格，保留原账号及遗留记录”。用中文，顺序执行，不启动子agent；只记录评审结果，不直接修复，不代填人工验收或标done。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md与_bmad-output/project-context.md，再按来源索引读取epics.md正式1.6、PRD/M1、相关架构/技术/验证及DESIGN/EXPERIENCE契约；规则主文较早进度按当前接受/状态证据核对，不自行刷新规则。

执行规格：_bmad-output/implementation-artifacts/spec-1-6-membership-revocation.md
开发报告：evidence/acceptance/1.6/report.md
失败修复历史：evidence/acceptance/1.6/failure-history.json
首个完整增量核对：evidence/acceptance/1.6/preflight.md（引用1.5旧证据，不重封存或当冲刺结束）

真实基线：76cf4af5427a282fb740bb420bf9099ba765e293
分支main；当前HEAD应仍为该基线，全部1.6为未提交工作区，含未跟踪新增文件。请先实际核对HEAD、工作区和索引；不能只审git diff遗漏新文件，不能使用1.5的旧基线。
交付：evidence/reviews/1.6/delivery-01/manifest.json、files.txt、source.patch。
先验证逐文件原字节SHA-256、完整新增源码集合及补丁重放；manifest不散列自身，不含隔离库/随机口令/浏览器配置、依赖与构建缓存，也不复制旧证据。结合真实工作区审查，不能仅相信开发报告。

重点逐AC核对：
1. P10选人/小窗口/取消与当前目标；写锁后当前管理权和目标member/head重验，admin/head不能直接撤销，CSRF/越权/错误无泄露。
2. active→revoked与seq仅一次、重复仅现状、完整回滚；原ID/密码/auth_version/邮箱/profile/申请/head不变，不依赖登记数量、不提前建登记表。
3. 正式撤销后的旧Cookie新共享请求、旧页/pageshow/后退/晚响应、网络核实失败；P01提醒与P04本人事务，提醒后Cookie又失效时“登录原账号”；ack不恢复权限。
4. 有效查询者仍能联系停用目标；原账号真实重申pending/真实拒绝/补正/真实重审，获批前零共享、获批仅普通member。确认使用正式撤销API/UI，未以旧受控状态替代1.3—1.5的接续。
5. 独立连接并发/真实锁等待/第三连接、故障回滚与未知结果先GET核对；两模式Edge、三窗口、焦点/Tab/长文本/no-store及157前端/346后端/构建和适用前序回归证据。

请自行进行必要的独立测试和反例。只用虚构隔离库/MockSMTP，不读取个人配置、个人库或既有凭据，不发送真实邮件。复用scripts/verify_revocation_runtime.py的新输出目录，保留每轮失败/修复/重测；人工工具准备数据不算A本人验收。

未来服务器登记/找回/真实任免降级交接联动保持待验证，不能因此提前开发其他故事或宣称全系统NFR通过；1.7/2.1继续冻结。
发现有证据的问题请给严重程度、文件/位置、触发步骤、原契约依据、实际与预期及独立证据；没有问题如实说明，不凑缺陷。按本次顺序要求覆盖技能默认并行评审，记录实际流程调整。
保存evidence/reviews/1.6/round-01/下的新报告与指纹，保持开发及历史证据原件；不暂存、提交、推送Git，不更改个人库/产品/规则，不开始其他故事。最终保持review，由A另行决定人工检查与接受。
```
