---
title: 'D22-01：恢复真实Git检出六项验证及隔离取证'
type: 'bugfix'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="用户已授权本次隔离修复、原六项实跑及新聊天独立评审交接">

## Intent

修复原Git六项中固定0006探针与当前迁移链重号的问题，并证明真实检出后的原库校验、启动、内容变更拒绝及未来迁移升级。探针编号按真实链计算，不修改已应用SQL。补证并修复必要的测试子进程隔离边界，所有数据、配置和索引均限新建虚构临时环境。

只允许临时仓库内必要的git init/add/checkout-index；主项目不暂存、提交、推送、改配置或历史。先保存修前失败，再修复、逐项重测；独立评审请求交新空白聊天，D22-01保持open待独立确认。随后接续O26-01隔离取证，根因未知则继续open。用户未要求新增功能，不改变20条故事接受状态、史诗/冲刺/项目或实验A原观察期限。

</frozen-after-approval>

## Implementation Notes

- 依据：PC-15/16、技术契约编号迁移/配置边界、验证方案§1/5/6、D22-01原首评及用户本次临时仓库授权。
- 定位：backend/tests/test_git_checkout.py中两处固定0006_probe.sql；启动helper复制app到检出目录，仅删除SMTP环境且无子进程审计钩子。公共conftest原S18隔离已修复，不以缺证据虚构个人配置访问。
- 计划：改Git测试helper和增加独立虚构污染/哨兵回归，必要时增加同目录测试辅助模块；不改app、迁移、锁、规则和故事状态。验证台账/保护指纹及各轮证据存evidence/system-verification/2026-12-05-01。
- 门禁：原六项逐项留JUnit/日志，探针修前红灯与修后绿灯分开；隔离回归需证明在虚构污染下未读配置/库、未尝试真实网络。相关迁移/公共隔离回归按影响执行，不重跑1099或前端套件。
- 已实施：动态探针/独立子进程护栏/预先记录临时仓库绝对路径；新增虚构污染及四种预期拒绝，共5项隔离回归。原六项修前5绿1红；污染反例修前红；修复后的原六项和相关迁移/公共隔离共23项通过，普通入口另留最终轮。测试URI比较错误及重测保留。
- 当前仅开发自检，独立请求见evidence/system-verification/2026-12-05-01/independent-review-request.md。用户明确新空白聊天独立评审、无子agent、不提交；因此不执行技能默认Blind Hunter子agent/自动commit或done收口。D22-01保持open，规格in-review，无业务story_key，不修改20条故事或史诗状态。
- 按用户顺序已接续O26-01：两模式各1原生切回、10无故障注入focus及1回包挂起观察、3受控失败/恢复完成；原间歇根因未复现，继续open/root-cause-unknown。未为此改产品，采集工具失败/修正分轮保留。

- 2026-12-05用户带回新空白聊天独立报告：evidence/reviews/D22-01/round-01/report.md，closed/verified，新增待修0；据明确指令同步本维护规格done。原待审和修前历史保持，20条业务故事/史诗/冲刺不改；O26-01仍open。
