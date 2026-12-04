"""只按A真实B选项记录限定风险接受，保留O26未决与历史原件。"""
from datetime import datetime,timezone,timedelta
import hashlib,json,re,subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=HERE.parent
QUOTE='''选择B。

我接受O26作为本次课程交付的已知剩余风险：可能出现身份核实失败、操作中断，以及未保存的名称或识别说明草稿丢失，需要重新核对状态并手动填写。

接受范围仅限当前已验证候选版本和课程交付，不代表根因已解决、所有环境均可靠或适合实际生产使用。

请在README、已知限制和最终有保留验收记录中披露影响、未知范围及恢复办法。O26继续保持open/root-cause-unknown，保留后续排查责任，不宣称全系统无保留通过。

记录本次真实决定后，准备准确Git交付清单、指纹及PowerShell上传指南。不要暂存、提交或推送，不自动关闭史诗、冲刺或项目；实验A按原期限观察。'''
SHA=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')

if (HERE/'decision.json').exists():raise RuntimeError('决定已存在，不覆盖')
assert ROOT.name=='软件工程项目',str(ROOT)
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert head=='bb6ef6a6c1e20128467847f933f063ac08599a96'
paths=['README.md','decision-log.md','_bmad-output/implementation-artifacts/deferred-work.md',
 'evidence/system-verification/2026-12-05-01/verification-ledger.md',
 'evidence/system-verification/2026-12-05-02/README.md',
 'evidence/system-verification/2026-12-05-02/final-qualified-acceptance-summary.md',
 'evidence/system-verification/2026-12-05-02/system-verification-matrix.md']
for name in paths:
    target=HERE/'before'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/name).read_bytes())
raw=(ROOT/'decision-log.md').read_bytes()
assert max(map(int,re.findall(r'^## D-(\d+)\b',raw.decode('utf-8-sig'),re.M)))==221
observed=datetime.now(timezone(timedelta(hours=8))).isoformat()
record=dict(decision_id='D-222',observed_after_user_message_at=observed,exact_user_message_time=None,
    user_quote=QUOTE,choice='B',risk_acceptance=dict(accepted=True,scope='仅当前已验证候选版本及本次课程交付',
    accepted_effects=['身份核实失败','操作中断','未保存的名称或识别说明草稿丢失，需要核对状态并手动填写'],
    unknowns=['根因','频率','持续时间/触发组合','其他页面与环境的完整影响范围'],
    recovery='会话/权限仍合法且依赖恢复时，核对当前登录状态，手动选择原ID重新读取；保存结果不明先核对，不自动重放；未保存草稿可能需重填',
    excludes=['根因已解决','所有环境可靠','适合实际生产','全系统无保留通过','教师门禁或现实外部价值已通过']),
    candidate=dict(base_commit=head,patch_sha256='6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6',new_commit=None),
    qualified_system_acceptance='accepted-with-O26-reservation-for-current-course-candidate',
    O26_01=dict(status='open/root-cause-unknown',followup_responsibility='保留项目后续排查责任；自然再现时脱敏取证、定位、最小修复、重测和独立复验，无虚构完成日期'),
    D22_01='closed/verified',epic_sprint_project_closed=False,
    experiment_A_deadline='2026-12-07T19:56:03+08:00',git_staged_committed_pushed=False,
    final_independent_review=dict(report='evidence/reviews/system-verification-2026-12-05/round-01/report.md',
        report_sha256=SHA(ROOT/'evidence/reviews/system-verification-2026-12-05/round-01/report.md'),
        handoff_sha256=SHA(ROOT/'evidence/reviews/system-verification-2026-12-05/round-01/handoff.md')))
save(HERE/'decision.json',record)
(ROOT/'decision-log.md').write_bytes(raw+f'''\n\n## D-222 2026-12-05 A选择B，限定本次课程候选作有保留接受\n\n- **用户原话**：\n\n{QUOTE}\n\n- **时刻口径**：收到决定后工具观测{observed}；不是准确消息/点击时刻，不推算工时。\n- **决定及范围**：仅接受当前已验证候选版本、本次课程交付中的已知剩余可用性风险；披露影响、未知范围和显式恢复/草稿重填办法。未另述选择理由，不将AI分析写成A理由。\n- **保留状态**：O26-01仍open/root-cause-unknown，后续排查责任保留；不是根因解决、任意环境可靠、生产适用或全系统无保留通过。D22独立关闭保持。20条done/162点、史诗/冲刺/项目/R1—R3状态与实验A原期限不变。\n- **接续授权**：决定记录后准备D22修复、系统验证、独立复核及风险说明的准确Git清单/指纹/PowerShell指南；不执行暂存提交推送。\n- **证据**：[真实决定](evidence/system-verification/2026-12-05-02/risk-decision-01/decision.json)、[最终独立复核](evidence/reviews/system-verification-2026-12-05/round-01/report.md)、[有保留验收汇总](evidence/system-verification/2026-12-05-02/final-qualified-acceptance-summary.md)、[已知限制](KNOWN-LIMITATIONS.md)。\n'''.encode('utf-8'))
readme=ROOT/'README.md';old=readme.read_bytes()
lead='''# 当前：本次课程候选有保留接受，O26继续未决（D-222）

A已明确选择B：接受当前已验证候选及本次课程交付中的O26已知剩余风险。可能发生身份核实失败、操作中断，未保存的服务器名称或识别说明草稿被清理并需手动重填；根因、频率、完整触发条件及其他页面/环境的影响范围尚不确定。O26仍为open/root-cause-unknown，保留后续排查责任，不宣称根因解决、全系统无保留通过、所有环境可靠或生产适用。

有证据的恢复路径是：会话/权限仍合法且网络/服务恢复后，点击“核对当前登录状态”，手动选择原服务器ID并重新读取已保存资料。若此前提交结果不明，先按原ID/当前版本核对保存结果，再决定手动修改；不自动重放保存。重新读取不能找回已清理的未提交草稿。其他页面草稿不承诺自动恢复。

候选仍为bb6ef6a6c1e20128467847f933f063ac08599a96加已独立评审D22两文件补丁（SHA-256：6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6），尚无新提交；新独立复核已通过，无新增必须补验。D22-01独立closed/verified保持。

[决定原文与范围](evidence/system-verification/2026-12-05-02/risk-decision-01/decision.json)、[最终有保留验收](evidence/system-verification/2026-12-05-02/final-qualified-acceptance-summary.md)、[已知限制与恢复办法](KNOWN-LIMITATIONS.md)。只准备Git交付清单和指南，不暂存提交推送；不关闭史诗/冲刺/项目，R1—R3待第二轮回顾，实验A至2026-12-07 19:56:03北京时间不提前结算。

以下保留各原时点的验证、接受和待决记录；旧待决表述由D-222及上述当前记录接续。

'''
readme.write_bytes(lead.encode('utf-8')+old)
summary=OUT/'final-qualified-acceptance-summary.md';text=summary.read_text(encoding='utf-8')
text=text.replace('# 最终有保留验收汇总（待A选择O26处置）','# 最终有保留验收记录（A已选择B，D-222）',1)
text=text.replace('**负责人对O26的处置/风险接受仍为空，不能将本汇总写成已作全系统有保留接受，更不能写成无保留通过。**',
 '**A已明确选择B，仅对当前已验证候选和本次课程交付作有保留接受。O26继续open/root-cause-unknown；风险接受不代表根因解决、生产适用或全系统无保留通过。**',1)
start=text.index('## 等待A明确选择');end=text.index('## 继续保留的边界',start)
text=text[:start]+'''## A真实决定与后续责任（D-222）

A明确选择B并接受本次课程交付的已知剩余风险：可能出现身份核实失败、操作中断，以及未保存名称/识别说明草稿丢失，需要重新核对状态并手动填写。范围仅限上述已验证候选与课程交付，不代表根因已解决、所有环境可靠或生产适用。原话及工具观测口径见[risk-decision-01/decision.json](risk-decision-01/decision.json)。本记录不是AI代填，原待决版本保存在该目录before中，final-risk-decision-pending.json保持其历史时点。

O26状态继续open/root-cause-unknown。保留原件及脱敏采集能力；自然再现时关联context网络/HTTP/解析/request_id及生命周期、目标/写请求时序，核对保存结果后定位最小修复，保留修前失败并重测/独立复验。不绕过核实、不自动重放、不以未复现强行销项，也不设虚构完成日期。

决定记录已完成，按用户授权接续准备准确Git交付清单、指纹与PowerShell指南；这些准备不执行暂存、提交或推送。已知限制另见[KNOWN-LIMITATIONS.md](../../../KNOWN-LIMITATIONS.md)。

'''+text[end:]
summary.write_text(text,encoding='utf-8',newline='\n')
matrix=OUT/'system-verification-matrix.md';text=matrix.read_text(encoding='utf-8')
text += '\n## 负责人有保留接受接续（D-222）\n\nA已明确选择B，风险接受仅限当前已验证候选与本次课程交付；见risk-decision-01/decision.json和最终有保留验收记录。O26仍open/root-cause-unknown，保留后续排查责任；历史未作接受的字段属于当时时点，不回填旧执行/评审原件。不扩大为根因解决、所有环境可靠、生产适用或全系统无保留通过。\n'
matrix.write_text(text,encoding='utf-8',newline='\n')
ledger=ROOT/'evidence/system-verification/2026-12-05-01/verification-ledger.md';text=ledger.read_text(encoding='utf-8')
text+='\n2026-12-05 D-222：A选择B，限定当前候选与课程交付有保留接受；O26仍open/root-cause-unknown，后续排查责任保留。当前已知风险及恢复见根KNOWN-LIMITATIONS.md，真实决定见02批risk-decision-01/decision.json；不将风险接受写成问题关闭或全系统无保留通过。\n'
ledger.write_text(text,encoding='utf-8',newline='\n')
deferred=ROOT/'_bmad-output/implementation-artifacts/deferred-work.md'
with deferred.open('ab') as f:f.write('\n\n### O26课程交付风险接受接续（D-222，2026-12-05）\n\nA已明确选择B，仅接受当前已验证候选和本次课程交付的身份核实失败/中断/未保存名称或说明草稿丢失风险。O26继续open/root-cause-unknown，保留自然再现后的脱敏取证、定位、修复及独立复验责任，不代表生产适用或全系统无保留通过。影响/未知范围/恢复与草稿限制见根KNOWN-LIMITATIONS.md及02批risk-decision-01/decision.json。D22独立关闭、原失败及未决历史保持；不自动关闭史诗/冲刺/项目或提前结算实验A。\n'.encode('utf-8'))
with (OUT/'README.md').open('ab') as f:f.write('\n\n## A最终限定风险决定（D-222）\n\nA已选择B，限定当前已验证候选与本次课程交付作有保留接受。O26仍open/root-cause-unknown，根因/频率/其他页面或环境范围未知；未保存名称/识别说明草稿可能丢失，恢复先核实身份与原ID保存结果，再手动填写，不自动重放。决定原话见risk-decision-01/decision.json，当前最终记录见final-qualified-acceptance-summary.md，根KNOWN-LIMITATIONS.md披露完整限制。原待决记录和独立评审保留；当前接续Git准备，不执行暂存/提交/推送，不关闭上层状态或提前结算实验A。\n'.encode('utf-8'))
print(json.dumps(dict(decision='D-222',choice='B',O26='open/root-cause-unknown',git_mutations=False),ensure_ascii=True))
