# 新聊天独立评审请求：故事1.9

请顺序独立评审故事1.9“通过邮箱验证重设密码并使全部旧登录失效”，用中文，每批最多三个问题，不启动子agent。本聊天是开发交付后的新评审上下文；开发者自检不等于本次独立评审。先报告真实问题和证据，未经后续委托不要修复产品，不暂存、提交或推送，不标done，不代填人工验收，不开始其他故事或冻结实验。

项目：`D:\UserData\Documents\ChatGPT\软件工程项目`。先完整读取[根AGENTS.md](../../../AGENTS.md)和[唯一规则主文](../../../_bmad-output/project-context.md)，再按来源索引读取正式epics故事1.9的全部13项AC，以及相关PRD/M3、technical-contract/verification-plan、DESIGN/EXPERIENCE；对照1.6真实撤销和1.8换邮箱留下的联动义务。不要用历史proposal或旧进度快照代替批准原文及当前接受状态。

真实基线：`6b94dc1c8b49bc0a25c614372a746819417661df`。开发交付时实际HEAD相同、分支main，本故事是未提交工作区、索引无暂存。开始先重新读取Git核对HEAD/分支/工作区，并核对[manifest](delivery-01/manifest.json)中的全部文件原字节指纹、保护文件及派生补丁指纹；不一致先说明，不拿旧故事补丁当本故事差异。

必须查看[完整源码差异](delivery-01/source.patch)、[全部修改/新增文件清单](delivery-01/files.txt)及实际源码。补丁含所有新增API/服务/数据层、0005迁移、前端页面/状态/测试及运行/人工/交付脚本，已在新临时目录从真实基线重放。没有递归ZIP或旧故事材料复制。说明中的结论都应自行追踪代码及测试证据，不能只复述[开发报告](../../acceptance/1.9/report.md)或[实施规格](../../../_bmad-output/implementation-artifacts/spec-1-9-password-reset.md)。

优先核对：

1. 公共当前邮箱找回、用途/账号/目标/代次/邮箱与登录版本隔离、600秒/60秒/五错落库、新代废旧和一次grant截止；发送在写锁外、异常/未知/晚回调不复活能力。
2. 比较/哈希在锁外，锁内重验；验证消费+签发grant原子，最终消费grant+换hash+auth_version递增+废旧能力同事务。检查重复/同码/同grant、登录与重置、哈希在途被新重置超越、换邮箱两种先后及中段回滚的真实独立请求/连接与第三连接核对。密码只禁止等于当前，不扩历史禁用、不trim/正规化/裁切或强制组合。
3. 两份独立旧登录对已交付本人/共享/管理接口全部失效、旧页清内容/准确重置提醒/晚响应；其他账号会话保持。原ID/资格/角色/head/profile/申请保留，真实1.6撤销及重申未获批找回不恢复共享；真实1.8换绑废旧grant。P03同页两步和三种未知反馈、无自动重放/自动登录、CSRF及秘密/持久存储/no-store边界。

开发证据入口：[最终后端464](../../acceptance/1.9/tests/backend-full-retest-02.log)、[前端196](../../acceptance/1.9/tests/frontend-01.log)、[构建](../../acceptance/1.9/tests/build-01.log)、[两模式Edge及重启](../../acceptance/1.9/runtime-01/results.json)、[失败/修复/重测](../../acceptance/1.9/failure-history.json)，其余原审核/换邮箱/context/IDNA回归在开发报告逐项列出。首次全量459通过/4失败的原日志不可改写；最终464包含新增一个竞争反例，不按数量差当缺陷数。

若执行测试，直接使用普通`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`及已核对的隔离运行脚本，每次新输出目录。沿1.8公共隔离机制，所有工厂只可用临时配置根、临时库、虚构配置和MockSMTP；不得隐式读取个人instance/config.toml、个人库、环境中的真实凭据或真实网络。运行/人工工具只连接`.analysis/review-isolated-*`新副本；不要直接启动项目个人库。不要索取密码、授权码或验证码到聊天，真实QQ未获本故事发信授权。

当前规格in-review、原生review；七条已接受业务累计50点，1.9的8点不计入，A检查0/15、接受空。AC-13的开发/Mock/两模式持久化部分通过，真实QQ收信及用码闭环仍待验证，不能将此AC或故事记完整通过。登记/日常任免/交接和完整NFR尚未引入的部分保留后续义务；1.7/2.1继续冻结，不生成候选代码。

请给出带文件/行号、复现路径、实际影响和严重程度的发现，区分产品缺陷、验证缺口、既有问题及已声明待验证项。按真实证据判断，不强凑问题数；报告与开发自检分开保存到本故事新的round目录，保留所有失败及复验历史。
