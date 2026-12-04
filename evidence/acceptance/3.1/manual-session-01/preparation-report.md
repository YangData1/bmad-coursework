# 故事3.1新版人工环境准备（非人工验收结果）

2026-12-04，北京时间。A告知原评审复验通过后，要求准备与复验源码/构建一致的新虚构隔离环境，再逐批完成M01—M15。完整读取根AGENTS.md、规则主文及round-02/report.md、handoff.md和原人工指南；不修改规则。故事review、规格in-review，人工0/15、接受空，已接受17条128点不变。

## 新副本与版本

- 基线/HEAD：`158e915b3b7ca58f1384b9f9aef3e52a13867cf2`，分支`main`；实现与修复仍为未提交工作区。
- 新副本：`D:\UserData\Documents\ChatGPT\软件工程项目\.analysis\review-isolated-administration-manual-20261204T045642267194Z`，本轮新建，不复用旧人工库。
- 对照`evidence/reviews/3.1/fix-001/delivery/manifest.json`，287份源码/依赖和3份构建摘要相符；新副本backend/app、migrations、dist与当前项目原字节一致。具体SHA-256见preparation-results.json及preflight-01/results.json。
- Git索引摘要保持`10aa9b0535f950d474c8608992f8e84305cf4bca899677c4cf01b56083a10aef`，无暂存路径。工作区清单见git-status-after-preparation.txt。
- 759份准备前保护文件原字节保持；原旧人工库摘要保持`bf2a8f6c71218908b6b6e0141f98b27b448dc5f4535b6fc985ce5039f4461c48`。原首评需修改/open及全部失败历史不覆盖。

位置指针`.analysis/administration-manual-location.json`已指向新副本；旧指针保存在prior-location.json，旧库仍保留。新增本目录证据、忽略目录下新副本/准备日志/Edge预检缓存；无产品、规则、锁文件或冲刺状态修改。

## 实际准备与必要补验

依次执行prepare、start、只读Edge预检、stop、status，五项命令均退出0；命令、cwd、起止工具时刻、退出码和日志各自保存。随后只读核对来源/状态，verify-preparation.py退出0。工具时刻不是A操作时间或工时。

真实注册/MockSMTP/审核API与唯一head CLI准备前置；没有直接改库冒充任命。只读Edge预检为Edg/158.0.4370.45，使用独立临时配置登录普通成员和head；前后业务状态相同。当前已停止本副本已核对PID，process=null；尚未打开供A验收的浏览器窗口，未任命甲。

| 虚构身份/对象 | 已核对的初始状态 |
| --- | --- |
| Review_主管，ID1 | active/admin，唯一head slot1，head version1 |
| Review_甲，ID2 | active/member，auth_version1，平台ReviewPlatform_A；尚未任命 |
| Review_乙，ID3 | none/member，原申请pending，留待甲任命后实际审核 |
| Review_长资料，ID4 | active/member，长资料、同台他人未结束登记 |
| Review_普通管理员，ID5 | 名称不代表角色；初始仍active/member |
| 虚构3.1原服务器，ID1 | enabled，version3；甲原self ID1、server_disabled ID2、未结束ID3；他人未结束ID4 |
| 虚构3.1其他服务器，ID2 | enabled，version1 |

虚构口令只保留新副本private-login.json，供A用open-login本地查看，不写入本证据或聊天。未操作个人库/凭据、真实邮件或AutoDL。

## 复用与保留项对接受的影响

round-02为原评审独立“通过，有保留项”，R31-01 closed、新增待修产品问题0；不改原首评结论。源码/构建相同，复用该轮前端555、构建、两模式原探针4组、实际DOM焦点矩阵34组、两模式完整流程及各自重启；场景存在重叠，不累加成不同AC或新的测试总量。精确旧GET/POST晚响应、页面切回/身份核对代次及焦点竞争引用独立技术证据，不用A普通点击冒充。

本轮没有执行后端pytest/935全量或前端全套；只补新版环境版本、角色、业务初始状态和只读Edge入口。后端未变，沿用首评独立90及原开发全套/专项的历史证据：历史932+后补3为分批去重口径，最终90和首评90为重跑子集，不表述为本轮935项通过。

Git六项仍未执行；D22-01 medium/defer/open，相关Git检出、原库启动、未来迁移门禁未放行。O26-01 open/root-cause-unknown，可用性风险及后续取证保留。这些保留不阻止开始本故事人工检查，也不因后续接受自动关闭。正式降级/交接、E1-R4余段、完整F7及最终全系统FR/NFR留待原范围；不提前实现或计通过。实验A继续至北京时间2026-12-07 19:56:03，不提前结算；R1—R3保持原状态。

## 人工接续

按原manual-check-guide.md发M01—M03；以A实际反馈逐项追加manual-results.md，未反馈不计通过。保留甲原member会话供真实P12任命后的管理/登记闭环；后续涵盖正常选择、任命、取消及纠错焦点。全部15项完成后先展示逐AC最终汇总，等A明确接受后才同步done；当前不提前接受、不暂存/提交/推送、不开始3.2。
