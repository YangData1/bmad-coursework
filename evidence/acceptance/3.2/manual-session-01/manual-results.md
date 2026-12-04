# 故事3.2本人检查实际记录

当前A已反馈M01—M15全部符合预期，M13差异经分段补查完成；人工15/15，accepted_at为空，等待最终汇总后的明确接受。故事review/规格in-review，不标done；原本人反馈、状态差异及补查历史分别保留。2026-12-04本会话按A明确委托开始本人验收准备，不自动接受或开始3.3。

## 独立复验和保留项

已读取round-02/report.md、handoff.md、findings.json；R32-01由原评审独立关闭，新增待修产品问题0项。302份源码/3份构建与已复验交付逐份匹配，运行指纹及Git索引匹配，见preparation.json。首评需修改/open及修前、修复历史保持，不倒写。

Git六项未执行/D22-01 medium/defer/open意味着真实Git检出/旧库启动/未来迁移门禁仍未放行；O26-01 open/root-cause-unknown意味着旧间歇核实异常根因仍待取证。二者不是本次独立评审留下的待修3.2产品问题，不阻止本故事在完整适用人工检查并明确接受后按保留项收口，但不能宣称对应门禁或全系统完成。若人工期间重现新问题，按实际结果暂停受影响步骤，不以此前技术通过代替。

真实交接/归属周期/E1-R4余段/完整F7及最终全系统义务继续归原后续范围；R1—R3效果不代评。实验A继续观察至2026-12-07T19:56:03+08:00，不提前结算。个人库/凭据/真实邮件/AutoDL、Git暂存提交推送均不操作。

## 环境与角色

新副本：`D:\UserData\Documents\ChatGPT\软件工程项目\.analysis\review-isolated-administration-demotion-manual-20261204T095058408953Z`，端口8032。原副本同版本但已保留，为本次使用新浏览器配置和全新业务前置，重新准备；原库摘要保持。机器Edge仅预检，业务库摘要及前后全字段均未改变，预检后限定停服。A使用head/member配置，与机器preflight配置不同。

主管`Review_主管`/ID1是唯一head（slot1/version1）；甲`Review_甲`/ID2是active/member、auth_version1、demotion_seq0，尚未任命/降级；长资料及另一候选有效member，乙pending。甲当前未结束登记ID3，原self ID1，原server_disabled ID2，服务器ID1 enabled/version3。密码仅由A用open-login本机查看，不复制聊天或证据。

## 本人检查批次

| 批次 | 编号 | 当前记录 |
| --- | --- | --- |
| 第一批 | M01—M03 | A反馈“均符合预期”；环境/角色窗口、甲原登记3、真实任命及原会话新增清单符合。只读核对甲active/admin、auth_version1/demotion_seq0，新增服务器ID3，head/原资料/登记保持，见batch-01-observation.json。 |
| 第二批 | M04—M06 | A反馈“都符合预期”；目标及保留影响、Tab循环/Escape/取消、重新核对仍admin和正式降级符合。只读核对仅甲management_role改member、demotion_seq由0到1，auth_version1/active/head/原资料密码指纹及全部登记保持，见batch-02-observation.json。 |
| 第三批 | M07—M09 | A反馈“均符合预期”；旧管理页清除及准确降级提醒、免密码P06/共享、原编号3及本人更新符合。A明确提供预计2027/01/02 20:00:00.000、更新时间2026/12/04 17:59:15.898（北京时间）、编号3/版本2；只读数据库逐项匹配，其他登记和账号/资料/head/服务器保持，见batch-03-observation.json。 |
| 第四批 | M10—M12 | A逐项反馈符合预期；明确新登记5/版本1、更新时间2026/12/04 18:01:04.332（北京时间）。只读核对登记3已self、新登记5为本人unknown/未结束且同人同台仅一条；甲再次任命降级后active/member/demotion_seq2/auth_version1，其他登记/资料/head/清单保持。关闭提醒及导航免密码继续符合；见batch-04-observation.json。 |
| 第五批 | M13—M15 | A反馈“均符合预期”。只读核对服务已停止，甲active/member/demotion_seq2/auth_version1、head1/version1、登记5/版本1及全部业务数据与第四批末相同；302源码/3构建与复验版本匹配，人工副本一致、Git索引未变。M14/M15按本人反馈符合；M13原步骤要求真实任命长资料ID4后打开降级窗口再取消，但ID4仍member且无其他角色变化，初次期望该任命的全表断言未过，复查实际变更为空。待A澄清实际窗口/目标/操作，不预判未操作、误操作或产品故障；见batch-05-initial-difference.json与batch-05-observation.json。 |

指导按manual-check-guide.md顺序，每批最多三项，明确窗口/账号/命令或点击/预期/差异反馈；收到本人实际反馈后再记结果，不预填通过。

## 技术证据与人工边界

精确悬挂、晚成功/失败、新核实或后续活动后焦点、旧finally隔离，引用round-02/original-edge-01/results.json、ack-matrix-01/results.json及identity-boundary-01.log，普通点击不冒称时序验证。密码重置不误用免密码继续，引用round-02/reset-pending-edge-01/results.json：两模式真实Mock找回改密期间旧降级ack仍悬挂，旧Cookie SESSION_RESET、无继续成员按钮和共享导航，清理后LOGIN_REQUIRED、旧响应返回不恢复权限；另有password-regression-01两模式/重启。不操作本人工副本改密或真实邮箱来重复该精确边界。

全部适用检查完成后再生成逐AC最终验收汇总，等待A明确接受后才同步done；当前不存在接受决定。

## M13末批差异澄清接续

A回复“我是取消了，没有降级”。保留为其实际说明，未推定取消了哪一种窗口。取消降级是M13原步骤的正确末步；待核对的前置仍是是否先确认任命。若真实任命已保存，取消降级应保留admin；目前长资料ID4为member/demotion_seq0，且第五批业务快照与第四批完全一致。继续只澄清取消窗口标题/是否确认任命，不把本人说明改写为产品故障或擅自把M13标通过；不重新启动服务或进行角色写入。

A随后回复“记不清了”，不推定首次实际操作顺序。仅补查M13，M01—M12及M14/M15保持已反馈结果，资料/登记/重启同版本证据复用。补查前只读确认原副本已停服、源码/构建仍匹配复验、长资料ID4仍active/member，全部业务快照与第五批核对一致；见m13-recheck-before.json。先单独确认主管保护及长资料任命已保存，待本人反馈/状态核对后再发降级窗口取消与长文本键盘检查，不重新prepare或改变原甲登记5。

M13补查第一段：A回复“是的，符合预期”，确认主管本人无降级按钮、明确任命长资料ID4并重新核对显示普通管理员。只读核对ID4 active/admin，auth_version1/revocation_seq0/demotion_seq0；全库快照仅ID4管理角色从member变admin，原甲登记5及其他数据保持，见m13-appointment-recheck.json。继续只补第二段降级窗口长文本/键盘/Escape取消，尚未据第一段将M13整体标通过。

M13补查第二段：A回复“符合预期”，确认降级窗口标题/目标/影响、长平台关联/课题组在正常及窄窗可读、Tab循环及Escape取消后仍普通管理员，最后stop成功。只读核对全库与任命后的快照完全一致，长资料ID4仍admin/demotion_seq0，取消未写业务；服务已停止。302份源码/3份构建与独立复验交付保持，人工副本一致，Git索引/暂存为空保持；见m13-final-recheck.json。M13现完成，合计15/15；原末批差异和“记不清”及初次断言失败不回改为从未发生，不推断首次操作经过或产品故障。全部反馈完成后先展示最终验收汇总，明确接受仍为空。
