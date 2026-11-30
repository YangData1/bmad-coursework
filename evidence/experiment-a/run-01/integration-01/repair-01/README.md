# INT-R1-F01修后封存与原评审round-02准备

2026-11-30。**开发自检已修，独立仍open，待原整合评审round-02判定。** 首评需修改及原X/Y历史保持；未人工接受/done/加点/主线应用，累计58点，7天观察未开始。

[原修复报告](delivery/report.md)、[3路径修复差异](delivery/fix-only.patch)、[修前失败/修后测试](delivery/failure-and-retest.json)、[独立交接](delivery/recheck-request.md)、[242项机械封存](freeze-report.json)。239原清单+清单/侧摘要/回执共242原字节外部冻结；主项目只归档103份公共证据，139份纯源码副本仅外部冻结/复验提供，未覆盖主项目产品。

专项34与前端292有重叠不相加；构建/两模式Edge原反例及正常重启为开发自检。后端完整541和迁移矩阵本轮未重跑，未改后端/迁移/锁原字节保持。原202标准/整合首交付/首评880输入及10份已冻结阶段保持、四端口空闲。首次目标工具观测与开发session起止分别保留，不当用户消息/聊天结束或有效工时；准确聊天ID/个人分钟等待缺测空。

新的只读复验候选：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project`。包含2147保护输入、202原标准、380本轮提交项、134修后产品、111净基线、242修复交付，以及原首评880输入/140输出历史副本。按白名单逐项复制，没有旧runtime、数据库、登录/收件箱/浏览器资料或依赖环境。

[材料准备记录](integration-recheck02-materials-ready-20261130.json)、[原整合评审聊天复验提示](../prompts/13-integration-recheck-round02-start.txt)。沿原评审聊天，无需新建或重做首评；每条命令显式workdir到新副本，先独立核验再复验，不覆盖原候选或首评输出。

R1-M01原合并决策摘要滞后以[追加补记](preparation/merge-decisions-addendum.json)说明，原件不改；[完整共同基线→修后差异](preparation/cumulative-baseline-to-fixed.patch)及[机械3路径核对](preparation/mechanical-product-delta.json)供独立检查。不把材料问题凑为第二个产品事件，也不把同一F01修复重新计PC。

当前只是机械封存和复验材料准备，复验尚未开始。原错误复制副本仍明确排除，没有访问或重试删除，不宣称强隔离；真实SMTP/AutoDL、个人库/凭据及Git暂存提交推送均未执行。
