# 发给原评审聊天：S18-REVIEW-001复验请求

```text
请在原故事1.8独立评审聊天中复验S18-REVIEW-001（P2既有测试隔离缺口）。中文、顺序执行，不启动子agent，不修改产品或人工验收，不标done，不暂存提交推送，不开始其他故事。

项目：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md及_bmad-output/project-context.md，再按来源索引核对相关测试/运行契约；原故事及规格仍是1.8，原生review/规格in-review，42点，人工0/12。

原评审报告和findings仍在evidence/reviews/1.8/round-01/，保持原字节、defer/open和有保留结论。初次隐式配置读取、受保护wrapper重跑、虚构复现及原始日志全部保留；不要回写首轮为无保留通过，不读真实个人配置确认其内容。

修复报告：evidence/reviews/1.8/fix-001/report.md
仅修复补丁：evidence/reviews/1.8/fix-001/fix-only.patch
最新完整故事差异/新增文件/指纹：evidence/reviews/1.8/fix-001/delivery-01/{source.patch,files.txt,manifest.json}
原件保护及修前指纹：evidence/reviews/1.8/fix-001/preflight.json
最终核对：evidence/reviews/1.8/fix-001/final-checks.json
真实基线/HEAD/main：823de9ab3ca313d9bbb418d137f168154676326a，未提交工作区。不要只看tracked diff而漏新文件。

本次只修改backend/tests/conftest.py并新增backend/tests/test_test_isolation.py，产品配置加载器/邮箱业务/前端/迁移/锁未改。
公共pytest前置在收集及每用例阶段隔离配置根和APP/SMTP环境，审计阻断个人文件/库直连或URI、真实SMTP及socket连接；普通入口不依赖wrapper。FakeSMTP协议单元测试仍可显式注入，不能靠禁用所有邮件测试宣称通过。

复现与重测：
- runs/red-01.log：初次2项红灯只有效证明环境污染，虚构文件根随后发现放错，限制已如实记录。
- runs/red-fictional-correct-root-02.log：正确instance/config.toml虚构根+基线旧conftest，3次虚构配置打开，77通过/1失败，个人库和网络0；不使用真实个人文件。
- runs/green-regression-03.log：正确虚构根下普通全量发现/单文件访问0，哨兵不变；8项故意越界在副作用前被公共防护拒绝。观察器的“reads/connections”是拒绝前的尝试记录，不是实际已读内容。
- runs/backend-all-01.log：可选CLI参数未识别的工具失败，参数已删除，保留原日志。
- runs/backend-all-03.log：最终普通uv run --frozen python -m pytest -v -s，390通过/无skip、TEST_ISOLATION越界计数空。此前green-targeted等只属于原时点。

请重点确认普通全量和单文件pytest均自动隔离；两个原bootstrap工厂触发入口不读个人config；污染SMTP/APP环境不进入测试；文件/SQLite URI/SMTP防护是在副作用前拦截；虚构子副本回归有正向执行、真实迁移/CSRF和未变化哨兵，不只是测补丁函数自身。

本次保留正常应用配置加载行为，不自动真实发信。真实QQ仍须另明确测试库/收件地址/用途并等A确认；不索取授权码，不用个人库，不读取个人配置。1.7/2.1冻结，登记/找回grant/角色未来联动保持。

请先核对最新指纹，再实际复验并在新的round-02目录记录结论、001是否关闭及有据的新发现。本聊天仅开发自检通过，未关闭001、未代替人工接受；原首轮报告不能覆盖改写。
```
