# 新空白聊天独立评审请求

请在**同一主项目目录的新空白聊天**粘贴下方请求。本开发聊天不能担当独立评审；不启动子agent，不并行评审。评审完成后带报告路径回原开发聊天，未独立通过前不做录屏。

```text
请独立评审可携带课程演示候选，中文、顺序执行、无子agent。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md和_bmad-output/project-context.md，再读：
1. _bmad-output/implementation-artifacts/spec-portable-course-demo.md
2. evidence/course-reproduction/run-01/report.md、matrix-coverage.md、failure-history.json
3. evidence/course-reproduction/run-01/delivery-manifest.json及delivery-source.patch

基线main / 5f9d499403d66078275ed6ca05dff640e671a13b；工具/测试/指南及README为未提交工作区。必须核对当前文件指纹并读取新增源码/测试全文，不能只审HEAD。若指纹不匹配先报告差异，不能沿用旧自检结论。

重点检查scripts/course_demo.py、backend/tests/test_course_demo.py和docs/course-demo.md：
- 能否从新源码目录按锁安装/构建，用相对路径prepare、credentials、serve；无原作者盘符/旧.analysis依赖。
- 复制白名单、目录已有/仓库内/祖先/UNC/联接拒绝是否在写前落实；错误配置、源码/构建变化和错误导入是否可靠拒绝。
- 是否可能读个人instance/.env/库/SMTP凭据，是否清除污染环境，是否确实禁止真实邮件；不要用真实秘密测试。必要时只用全新虚构副本与哨兵。
- 注册/申请/原CLI唯一head、审批/任命及共享登记是否保持原业务契约；模拟验证、正常邮件未配置与历史真实收信是否分开，不得直接SQL提权冒充业务执行。
- 四虚构账号/两服务器及两共享计划、待审403、端口占用不杀原进程、换端口、同库重启和真实Ctrl+C停止证据是否充分；PTY宿主退出1与停止成功分开。
- 专项测试是否有效且实际运行，文件路径/秘密/测试与实现是否存在未覆盖边界；读取旧失败及修正，不覆盖历史。可在新目录重跑必要专项，不重复全系统验收。
- README顶部入口、未提交候选说明、依赖安装/构建/准备/URL/停止/端口冲突是否一致；区分机器自检、独立评审、本人接受及教师复现。

本次只评审交付工具，不新增业务/规则、改迁移/锁、故事点或已接受状态；不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送。演示目录含虚构库/随机口令，应本机保留，不收入报告/附件；证据中不复制完整本机聊天JSONL。

五项人工修改维持现审计结论：修改事实已补证，但未述理由仍未述，不宣称五条评分要素齐，不新增否决凑数。O26保持open/root-cause-unknown，D-222仅课程剩余风险接受；实验A等待2026-12-07 19:56:03北京时间，不结算、不重做。

请把真实问题、证据、严重性、必要补验及独立结论写入evidence/reviews/course-demo/round-01/，保留实际命令/失败/修正和代码指纹。不要直接修改业务或替开发标done。没有发现问题也不为数量编造；本次“通过”只限工具独立评审范围，不是全系统或课程完成。
```
