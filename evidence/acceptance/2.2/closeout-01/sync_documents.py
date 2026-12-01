"""D-200限定文档收口；不执行Git写入、产品运行或数据库访问。"""
import csv
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
pre = json.loads((OUT / 'preflight.json').read_text(encoding='utf-8'))
sha = lambda value: hashlib.sha256(value).hexdigest()
before = {e['path']: (ROOT / e['path']).read_bytes() for e in pre['before_documents']}
assert all(sha(before[e['path']]) == e['sha256'] for e in pre['before_documents'])
assert all(sha((ROOT / p).read_bytes()) == h for p, h in pre['protected_files'].items())
updates = {p: b.decode('utf-8') for p, b in before.items()}
accepted = '2026-12-01T23:22:29+08:00'


def once(path, old, new):
    assert updates[path].count(old) == 1, (path, old, updates[path].count(old))
    updates[path] = updates[path].replace(old, new, 1)


current = (
    'A在最终验收汇总后明确“接受故事2.2，保留Git六项未执行及D22-01”（D-200）。'
    '原评审二轮复验通过并关闭R22-01/R22-02；本人M01—M15、加载恢复/重试/身份提醒及两处差异补核完成。'
    '原首评需修改/失败/后补保存记录保留。原生和规格done，本故事13点，累计11条81点；第二轮接受13点、剩9条81点。'
    '原批准范围与计划不改，不据点数或墙钟推算工时、速度或容量。'
)
debt = (
    'Git原六项仍未执行，D22-01继续medium/defer，固定0006探针重号未修。无索引clean/smudge补验不等于真实checkout-index通过；'
    '以后在明确允许临时仓库暂存的任务适配并实测。未来共享/终态/停用/角色及全系统NFR继续各故事接续。'
)
boundary = (
    '本次仅文档状态收口，产品/构建不变、隔离服务已停止；不个人库/凭据/真实邮件，不Git暂存提交推送、不开始2.3。'
    '实验A仍观察至2026-12-07T19:56:03+08:00未结算，不改X/Y历史。史诗/回顾字段和R1—R3 in-progress保持。'
)

p = 'README.md'
once(p, '# 当前：故事2.2首评需修改，两项已开发修复，待原评审复验', '# 故事2.2修复交付时点：两项已开发修复，待原评审复验')
updates[p] = (
    '# 当前：故事2.2已接受并同步done，累计11条81点\n\n' + current + '\n\n'
    '[正式接受及剩余义务](evidence/acceptance/2.2/closeout.md)、'
    '[逐AC/NFR最终汇总](evidence/acceptance/2.2/manual-session-01/final-acceptance-summary.md)、'
    '[已接受源码/构建指纹](evidence/acceptance/2.2/accepted-manifest.json)、'
    '[第二轮实际进度](evidence/sprints/sprint-2/progress.md)。' + debt + '\n\n'
    'HEAD仍cd620e756c4252d56ad210e646dbf7bedfcd3fec/main，工作区未提交。' + boundary +
    '以下各阶段文字保留其历史时点，当前以本节及closeout为准。\n\n' + updates[p]
)

p = '_bmad-output/implementation-artifacts/sprint-status.yaml'
once(p, '  2-2-在目标服务器创建本人使用登记并核对保存结果: review', '  2-2-在目标服务器创建本人使用登记并核对保存结果: done')
updates[p] += '\n# 2026-12-01 D-200：A明确接受2.2，保留Git原六项未执行与D22-01defer。\n# 13点、累计11条81点，第二轮剩9条81点，2.3仍backlog；史诗/回顾字段、R1—R3及实验观察保持。\n# 接受后首次工具观测23:22:29+08:00，成功同步记录时刻见acceptance-decision.json，不推算工时。\n# 无Git写入或新故事开工。证据：evidence/acceptance/2.2/closeout.md\n'

p = '_bmad-output/implementation-artifacts/spec-2-2-create-own-registration.md'
frozen = updates[p].split('<frozen-after-approval', 1)[1].split('</frozen-after-approval>', 1)[0]
once(p, 'status: in-review', 'status: done')
once(p, '## Implementation Notes\n', '## Implementation Notes\n\n以下开发/首修记录保持原时点，当前以末尾D-200接受接续及closeout为准。冻结意图块保留原文。\n')
once(p, '## Spec Change Log', '- D-200：' + current + '接受后首次工具观测2026-12-01T23:22:29+08:00，非精确消息或工时。成功done记录时刻另见[接受决定](../../evidence/acceptance/2.2/acceptance-decision.json)，[原评审复验](../../evidence/reviews/2.2/round-02/report.md)及[收口](../../evidence/acceptance/2.2/closeout.md)接续原历史。' + debt + boundary + '\n\n## Spec Change Log')
old = '开发已修，待原评审复验，未关闭。 |'
assert updates[p].count(old) == 2
updates[p] = updates[p].replace(old, '开发修复后由原评审第二轮独立复验关闭；原首评与失败原件保留，见round-02/report.md。 |')
assert updates[p].split('<frozen-after-approval', 1)[1].split('</frozen-after-approval>', 1)[0] == frozen

p = '_bmad-output/implementation-artifacts/epic-2-context.md'
once(p, '## Stories', '## 当前状态接续（2026-12-01，D-200）\n\n2.1与2.2均已接受并done；2.2的13点、原Git六项未执行/D22-01defer及证据见[收口](../../evidence/acceptance/2.2/closeout.md)。2.3及后续仍未开始，下方业务/依赖不变。\n\n## Stories')

p = '_bmad-output/implementation-artifacts/sprint-plan.md'
once(p, '# 两冲刺计划 v1.0（已批准）', '# 两冲刺计划 v1.0（已批准）\n\n**最新实际进度（D-200，2026-12-01）**：' + current + '第二轮实际开工工具观测2026-11-30T23:45:35+08:00，接受后首次观测2026-12-01T23:22:29+08:00，非精确消息/投入。见[收口](../../evidence/acceptance/2.2/closeout.md)、[第二轮实际进度](../../evidence/sprints/sprint-2/progress.md)。' + debt + boundary + '下方旧记录按原时点保留。')

p = '_bmad-output/implementation-artifacts/preparation-tasks.md'
updates[p] += '\n\n2026-12-01 D-200收口：' + current + '接受后首次工具观测23:22:29+08:00，非精确消息/工时；成功done记录见acceptance-decision.json。' + debt + boundary + '入口evidence/acceptance/2.2/closeout.md及evidence/sprints/sprint-2/progress.md。\n'

p = 'decision-log.md'
assert '## D-200 ' not in updates[p]
updates[p] += (
    '\n\n## D-200 2026-12-01 A明确接受故事2.2并保留Git测试债务\n\n'
    '- **用户原话**：“接受故事2.2，保留Git六项未执行及D22-01”。在最终验收汇总后正式接受，未另述理由，不将AI建议写成A理由。\n'
    '- **时刻**：接受后首次工具观测2026-12-01T23:22:29+08:00；成功done记录另见acceptance-decision.json。首次开工仍2026-11-30T23:45:35+08:00，非精确消息或工时。\n'
    '- **证据/状态**：' + current + '编号1时间差异与M08后补ID5保留；199项源码/构建保持复验字节、原评审及人工封存保持，未虚构差异原因。\n'
    '- **保留义务**：' + debt + '\n'
    '- **边界/交付**：' + boundary + '[接受决定](evidence/acceptance/2.2/acceptance-decision.json)、[收口](evidence/acceptance/2.2/closeout.md)、[第二轮进度](evidence/sprints/sprint-2/progress.md)。\n'
)

p = 'evidence/metrics.csv'
# 表头含UTF-8 BOM；保留原始文件前缀，只以去BOM后的表头解析追加行。
rows = list(csv.DictReader(io.StringIO(updates[p].lstrip('\ufeff'))))
fields = list(rows[0])
assert not any(row['story_id'] == '2.2' for row in rows)
row = {key: '' for key in fields}
row.update(story_id='2.2', condition='非实验', started_at='2026-11-30T23:45:35+08:00', accepted_at=accepted,
           first_review_result='需修改',
           evidence_paths='evidence/acceptance/2.2/closeout.md;evidence/acceptance/2.2/acceptance-decision.json;evidence/acceptance/2.2/manual-session-01/feedback.json;evidence/acceptance/2.2/manual-session-01/final-acceptance-summary.md;evidence/reviews/2.2/round-01/report.md;evidence/reviews/2.2/round-02/report.md;evidence/acceptance/2.2/repair-01/report.md',
           notes='D-200明确接受并保留Git六项未执行/D22-01defer，done计13点、累计81点。首轮需修改/独立关闭/本人检查及编号1时间差异与M08补做保持。真实NFR-2三类30轮同字节复用，不计本人点击。时间为工具观测代理；精确消息/聊天ID/个人分钟等待/正式PC与ADR汇总缺证留空，不按墙钟推算。done前修复不算done后返工；2.2非实验，实验A原观察未结算，无Git写入或新故事。')
stream = io.StringIO(newline='')
csv.DictWriter(stream, fieldnames=fields, lineterminator='\n').writerow(row)
updates[p] += ('' if updates[p].endswith('\n') else '\n') + stream.getvalue()

# 所有内容及前置检查齐备后，才写入已列明的八项跟踪文档。
sync_started = datetime.now(timezone(timedelta(hours=8)))
p = '_bmad-output/implementation-artifacts/sprint-status.yaml'
once(p, 'last_updated: "12-01-2026 14:33"', 'last_updated: "' + sync_started.strftime('%m-%d-%Y %H:%M') + '"')
for path, text in updates.items():
    (ROOT / path).write_bytes(text.encode('utf-8'))
patch = ''.join(''.join(difflib.unified_diff(before[p].decode('utf-8').splitlines(keepends=True), updates[p].splitlines(keepends=True), fromfile='a/' + p, tofile='b/' + p)) for p in before)
(OUT / 'status-documents.patch').write_text(patch, encoding='utf-8', newline='\n')
done_at = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='milliseconds')
decision_path = ROOT / 'evidence/acceptance/2.2/acceptance-decision.json'
decision = json.loads(decision_path.read_text(encoding='utf-8'))
decision['done_recording_tool_observed_at'] = done_at
decision['done_at'] = done_at
decision['time_scope'] = 'accepted_at is first clock observation after user acceptance; done_at is observed after successful document/status writes, not exact user message/action time or hours worked.'
decision_path.write_text(json.dumps(decision, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
# 准备阶段23:24:31不是成功同步时刻，准确接续为本脚本写入后的实际观测。
for relative in ['evidence/acceptance/2.2/closeout.md', 'evidence/sprints/sprint-2/progress.md']:
    file = ROOT / relative
    text = file.read_text(encoding='utf-8')
    text = text.replace('同步done的记录工具观测为23:24:31', '成功同步done后的工具观测为' + done_at)
    text = text.replace('done记录观测23:24:31', '成功done记录见acceptance-decision.json（' + done_at + '）')
    file.write_text(text, encoding='utf-8', newline='\n')
assert all(sha((ROOT / p).read_bytes()) == h for p, h in pre['protected_files'].items())
with (OUT / 'document-sync-history.log').open('a', encoding='utf-8') as log:
    log.write('Attempt 2 also stopped before eight-file writes: CSV header has UTF-8 BOM, so direct story_id lookup failed; all preflight hashes still matched.\nAttempt 3: explicit two-row handling and BOM-aware CSV parsing; eight document writes succeeded. Actual done observed after successful writes: ' + done_at + '\n')
print('Synced eight tracking documents; accepted 11 stories / 81 points; no product, Git index or next-story action.')
print('Actual done recording: ' + done_at)
