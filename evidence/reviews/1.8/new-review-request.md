# 新聊天独立评审请求：故事1.8

将下面内容完整发送到**新评审聊天**。本文件不创建新聊天，也不代替评审；本次开发自检不冒称独立通过。

```text
请使用已安装的bmad-code-review，独立评审故事1.8“验证新邮箱后更换本人联系与登录地址”。请用中文，顺序工作，不启动子agent，不暂存、提交或推送Git，不修改业务代码，不代填人工验收或标done，不开始下一故事。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md及_bmad-output/project-context.md，再按来源索引读取epics.md的正式故事1.8、相关PRD/重发修订、架构/technical-contract/verification-plan、正式DESIGN/EXPERIENCE；核对批准的冲刺顺序和当前跟踪。不要只根据开发摘要判断。

实施规格：_bmad-output/implementation-artifacts/spec-1-8-email-change.md
真实基线：823de9ab3ca313d9bbb418d137f168154676326a
开发完成仍是main上的未提交工作区；请核对实际HEAD/分支/状态，不能只审git diff而漏掉untracked新增源码，也不能拿1.6历史基线当本故事基线。

完整源码差异：evidence/reviews/1.8/delivery-01/source.patch
全部修改/新增文件：evidence/reviews/1.8/delivery-01/files.txt
原字节大小/指纹及受保护文件：evidence/reviews/1.8/delivery-01/manifest.json
补丁已从真实基线在临时目录重放；评审前请再次核对实际源码与manifest。无需复制旧故事材料、解开旧封存或生成递归ZIP。

开发逐AC报告：evidence/acceptance/1.8/report.md
原核对及依赖：evidence/acceptance/1.8/preflight.md及preflight.json
失败/修复/重测：evidence/acceptance/1.8/failure-history.json、runs/，以及runtime-01—04
最终实际Edge/重启：evidence/acceptance/1.8/runtime-04/
前序审核/context/IDNA回归：evidence/acceptance/1.8/regression-*/
开发自检：evidence/reviews/1.8/self-check.md
人工指南及未执行记录：evidence/acceptance/1.8/manual-check-guide.md、manual-acceptance.md

重点逐项核对正式12项AC及PC-01/02/06/08/10/11/13/14/15/16：
1. 成功前旧址继续生效；最终本人/用途/目标/代次/原邮箱版本绑定，唯一与原子替换、一次消费、旧能力失效，原ID/密码/auth_version/资格/角色/head/profile保持。
2. 重发/时间/第五错提交、异常与SMTP锁外/晚回调、真实独立连接竞争/第三连接、三处中段回滚；用途共用机制不能破坏注册。
3. P05同页/当前与待验证区分，发送未知与换绑未知分别反馈、先GET核对不重放；当前身份核实/旧页/退出/晚响应/后退/no-store/秘密只内存；P08读当前邮箱、新旧邮箱及原登录名同一身份。
4. 正式P10撤销后原会话换邮箱仍revoked，目标邮箱仍供有效查询者查看；未获资格者有真实正向数据对照却零共享。

开发实际结果：387后端/180前端、构建、两模式Edge/runtime-04及重启、原审核两模式/精确context/IDNA和人工隔离副本启动smoke通过。不要把这些数字直接当你的独立复验结论，运行什么就记录什么，失败保留另轮重测。

真实QQ收信尚未安排，真实发信0；不读取个人config/数据库/既有凭据。需要真实邮件时先说明测试库、收件地址、用途并等A明确确认，禁止索取SMTP授权码到聊天。A本人检查0/12、最终接受空；review/in-review、已验收42点保持。

1.7/2.1冻结。1.7实际关联修正、1.9旧邮箱grant/找回、史诗2真实登记归属/终态/当前联系、史诗3真实任免交接和完整NFR仍待对应故事；不得为评审预先开发，不把缺少未来实体算已通过，亦不把正式保留的未来回归误认当前硬前置。

请先保存独立报告及有证据的问题/严重性/文件行号/复现方法，按完整实际差异顺序审查。没有问题如实说明；不要求凑数，开发自检已修复事件不当作独立未关闭问题。新发现先报告，不自行改产品或替A接受。
```
