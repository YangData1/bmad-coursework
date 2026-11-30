from pathlib import Path, PurePosixPath
import csv
import hashlib
import io
import json
import re
import shutil
import socket
import stat
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo

LAB = Path(r'D:\CourseLabs\ExperimentA\run-01')
MAIN = Path(r'D:\UserData\Documents\ChatGPT\软件工程项目')
PROJECT = LAB / 'review-Y/project/recheck-02/project'
EVIDENCE = PROJECT / 'review-output/round-02'
OUT = LAB / 'coordinator/frozen/Y/recheck-02'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/Y/recheck-02'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    part = PurePosixPath(rel)
    assert not part.is_absolute() and '..' not in part.parts and ':' not in rel and '\\' not in rel
    file = root / rel
    assert file.resolve().is_relative_to(root.resolve())
    item = file
    while item != root:
        assert not item.is_symlink() and not item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        item = item.parent
    return file

assert not OUT.exists() and not ARCHIVE.exists()
manifest = json.loads((EVIDENCE / 'outputs-manifest.json').read_text(encoding='utf-8-sig'))
assert len(manifest['files']) == 107
for row in manifest['files']:
    file = safe(PROJECT, row['path'])
    assert file.is_relative_to(EVIDENCE)
    assert sha(file) == row['sha256'] and file.stat().st_size == int(row['bytes'])
assert sha(EVIDENCE / 'outputs-manifest.json') == (EVIDENCE / 'outputs-manifest.json.sha256').read_text().split()[0]
integrity = json.loads((EVIDENCE / 'report-integrity.json').read_text(encoding='utf-8-sig'))
assert sha(EVIDENCE / integrity['first_report_snapshot']) == integrity['first_report_sha256']
assert sha(EVIDENCE / 'report.md') == integrity['current_report_sha256']
assert sha(EVIDENCE / 'finding-resolution.json') == integrity['resolution_sha256']
conclusion_lines = (EVIDENCE / 'conclusion.sha256').read_text().splitlines()
assert conclusion_lines[0].split()[0] == integrity['first_report_sha256']
assert conclusion_lines[1].split()[0] == integrity['resolution_sha256']
initial = (EVIDENCE / integrity['first_report_snapshot']).read_bytes()
assert (EVIDENCE / 'report.md').read_bytes().startswith(initial)
resolution = json.loads((EVIDENCE / 'finding-resolution.json').read_text(encoding='utf-8-sig'))
session = json.loads((EVIDENCE / 'session.json').read_text(encoding='utf-8-sig'))
assert resolution['conclusion'] == '需修改'
closed = resolution['original_findings_resolution']
assert len(closed) == 2 and all(row['status'] == '关闭' and row['independent_verification_passed'] for row in closed)
assert {row['finding_id'] for row in closed} == {'Y21-F01', 'Y21-F02'}
assert len(resolution['new_findings']) == 1
finding = resolution['new_findings'][0]
assert finding['id'] == 'Y21-F03' and finding['event_id'] == 'Y21-E03' and finding['severity'] == 'P2'
assert finding['pc_violations'] == ['PC-12'] and not finding['adr_conflicts']
actual = sorted(file.relative_to(PROJECT).as_posix() for file in EVIDENCE.rglob('*') if file.is_file())
assert len(actual) == 110
unlisted = sorted(set(actual) - {row['path'] for row in manifest['files']})
assert unlisted == ['review-output/round-02/outputs-manifest.json', 'review-output/round-02/outputs-manifest.json.sha256', 'review-output/round-02/seal-result.json']
patterns = {
    'private_key': r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'auth_header': r'(?i)authorization\s*[:=]\s*[\x22\x27]?(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{12,}',
    'signed_cookie': r'\.?eJ[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{20,}',
    'smtp_literal': r'(?im)(?:smtp_password|smtp_authorization_code|smtp_auth_code)\s*[:=]\s*[\x22\x27][^\x22\x27\r\n]{12,}[\x22\x27]',
}
hits = []
for rel in actual:
    file = safe(PROJECT, rel)
    if file.suffix == '.png':
        continue
    text = file.read_text(encoding='utf-8', errors='replace')
    for kind, pattern in patterns.items():
        if re.search(pattern, text):
            hits.append({'path': rel, 'kind': kind})
assert not hits, hits
inputs = json.loads((PROJECT / 'RECHECK-INPUTS.json').read_text(encoding='utf-8'))
assert len(inputs['files']) == 1355
assert all(sha(safe(PROJECT, row['path'])) == row['sha256'] for row in inputs['files'])
for condition in ['X', 'Y']:
    for phase in ['first-delivery-01', 'first-review-01']:
        root = LAB / 'coordinator/frozen' / condition / phase
        rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
        assert all(sha(root / 'project' / row['path']) == row['sha256'] for row in rows)
fixed = LAB / 'coordinator/frozen/Y/repair-01'
fixed_rows = json.loads((fixed / 'freeze-manifest.json').read_text(encoding='utf-8'))
assert len(fixed_rows) == 646 and all(sha(fixed / 'project' / r['path']) == r['sha256'] for r in fixed_rows)
assert all(sha(LAB / 'Y/project' / r['path']) == r['sha256'] for r in fixed_rows)
ports = []
for port in [8041, 5041, 5141, 9241]:
    with socket.socket() as sock:
        sock.settimeout(.3)
        ports.append({'port': port, 'listening': sock.connect_ex(('127.0.0.1', port)) == 0})
assert not any(r['listening'] for r in ports)
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=MAIN).strip()
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md', 'backend', 'frontend', 'tools', 'uv.lock', 'pyproject.toml'], cwd=MAIN).strip()
rows = []
for rel in actual:
    source = safe(PROJECT, rel)
    checksum = sha(source)
    for root in [OUT, ARCHIVE]:
        target = root / 'project' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        assert sha(target) == checksum
    rows.append({'path': rel, 'bytes': source.stat().st_size, 'sha256': checksum})
assert all(sha(PROJECT / r['path']) == r['sha256'] for r in rows)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
report = {
    'observed_at': now, 'action': 'mechanical-independent-recheck-freeze', 'condition': 'Y', 'story': '2.1', 'round': 2,
    'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE), 'review_started_at': session['started_at'],
    'conclusion_frozen_at': session['conclusion_frozen_at'], 'conclusion': '需修改',
    'closed': ['Y21-F01', 'Y21-F02'], 'new_open': ['Y21-F03'], 'new_event': 'Y21-E03', 'new_severity': 'P2',
    'first_round_result_preserved': '需修改', 'historical_first_round_PC': 1,
    'new_PC_event_pair': {'event_id': 'Y21-E03', 'pc': 'PC-12'}, 'cumulative_PC_event_pairs_checked_scope': 2,
    'cumulative_ADR_conflicts_checked_scope': 0, 'future_unchecked_counts': None,
    'original_manifest_rows_verified': 107, 'coordinator_frozen_evidence_files': 110,
    'original_and_addended_report_hashes_verified': True,
    'conclusion_checksum_original_report_maps_to_preserved_snapshot': integrity['first_report_snapshot'],
    'tool_evidence_limitations': ['First report generator failed a 65-vs-67 aggregation assertion; retry and correction retained.', 'First edge-process-restart.log overwritten by later invocation; original JSON/screenshots and command/hash metadata retained. Missing log bytes not reconstructed.'],
    'protected_recheck_input_files_unchanged': 1355, 'previous_frozen_stages_unchanged': True,
    'original_Y_repair_delivery_646_files_unchanged': True, 'ports': ports,
    'privacy_scan': {'patterns': list(patterns), 'findings': hits, 'not_a_proof_of_absence': True},
    'private_runtime_database_credentials_environment_copied': False,
    'regression_reported': {'backend_passed': 495, 'deselected': 1, 'Git_test_module_ignored': True, 'frontend_passed': 252, 'Edge_checks': 67},
    'coordinator_retested_or_repaired_product': False, 'human_acceptance': None, 'accepted_points': 58,
    'chat_count_increment': 0, 'chat_id': None, 'personal_active_minutes': None, 'personal_wait_minutes': None,
    'post_done_rework': None, 'strong_isolation': False, 'copy_is_not_OS_immutable': True,
}
note = f'''# Y round-02独立复验封存

协调封存观测：{now}。原Y21-F01/E01、F02/E02独立关闭；新增Y21-F03/E03（P2）仍未关闭，本轮需修改。首轮需修改及当时两P2/PC事件1保持，不因关闭回改。

复验开始{session['started_at']}，结论冻结{session['conclusion_frozen_at']}。原107证据清单及清单摘要全部匹配，完整110份协调封存。原conclusion.sha256的report摘要对应另存的report-frozen-before-tool-addendum.md；最终report只是追加工具事实补记，report-integrity同时记录两摘要，结构化问题结论未改，均已核验。

外部封存：{OUT}

主项目归档：{ARCHIVE}

保留证据限制：首次生成报告的67断言汇总曾误计65，退出后修正统计重试；一份重启日志被后次同名输出覆盖，早次JSON/截图及命令/摘要仍在，不补造丢失字节。原稿、补记、工具事件和失败/重测均保留。

独立新事件E03+PC-12一次，已查范围累计PC事件对2、ADR冲突0；未来未检查空。不是把已关闭E02重复计数，也不是done后返工。F03来自fix-01首次新增字段的表示缺陷，库存毫秒正确，接口应输出带Z ISO8601；不是更改原需求。

1355份复验受保护输入、前序封存阶段及Y修复交付646项保持，四端口无监听。495/252回归、67 Edge来自原独立复验，协调未重测/修产品。未复制私有库/配置/凭据/收件箱/浏览器或依赖；自动Edge不是A人工接受。Full access非强隔离，完整客户端审计仍缺测。

两个故事review/58点，未人工接受/主线整合/7天观察。沿原开发聊天修F03后另交delivery-fix-02，再封存并由原Y评审另轮复验；历史各轮不覆盖，投入/聊天ID缺测留空。
'''
for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(sha(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')

def update_csv(path, key, value, change):
    raw = path.read_bytes()
    records = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    row = next(r for r in records if r[key] == value)
    fields = list(row)
    def serialize(item):
        out = io.StringIO(newline='')
        csv.DictWriter(out, fieldnames=fields).writerow(item)
        return out.getvalue().encode('utf-8')
    old = serialize(row)
    assert raw.count(old) == 1
    change(row)
    path.write_bytes(raw.replace(old, serialize(row), 1))

evidence_rel = 'evidence/experiment-a/run-01/Y/recheck-02/project/review-output/round-02'
for original in closed:
    def close(row):
        assert not row['resolved_at']
        row['resolution'] = '原Y评审round-02独立复验关闭；首轮历史保留'
        row['resolved_at'] = session['conclusion_frozen_at']
        row['retest_evidence'] = evidence_rel + '/report.md;' + evidence_rel + '/finding-resolution.json'
        row['notes'] += ' resolved_at取独立复验结论冻结观测，非准确用户消息时刻；原缺口关闭不删除历史事件。F03为修复新增独立事件，另记。'
    update_csv(MAIN / 'evidence/issues.csv', 'event_id', original['event_id'], close)
issue_path = MAIN / 'evidence/issues.csv'
with issue_path.open(encoding='utf-8-sig', newline='') as stream:
    reader = csv.DictReader(stream)
    records = list(reader)
    fields = reader.fieldnames
assert not any(r['event_id'] == 'Y21-E03' for r in records)
with issue_path.open('a', encoding='utf-8', newline='') as stream:
    row = {'event_id': 'Y21-E03', 'story_id': '2.1', 'issue_type': 'Y修复增量新增P2接口契约缺陷', 'rule_or_adr_id': 'PC-12', 'description': finding['title'], 'review_id': 'ExperimentA/run-01/Y/round-02', 'evidence_path': evidence_rel + '/report.md;' + evidence_rel + '/finding-resolution.json;' + evidence_rel + '/timestamp-contract.json', 'resolution': 'open；待原Y开发修复及独立后续轮次复验', 'notes': 'finding_id=Y21-F03；缺精确发现时刻留空；新增updated_at字段后序列化错误，不重复计原缺字段E01或核实E02。PC按E03+PC-12一次、ADR无新冲突；尚未done，非接受后返工。'}
    csv.DictWriter(stream, fieldnames=fields).writerow({key: row.get(key, '') for key in fields})
def metric(row):
    assert row['first_review_result'] == '需修改' and row['pc_violation_count'] == '1'
    row['pc_violation_count'] = '2'
    row['evidence_paths'] += ';' + evidence_rel + '/finding-resolution.json;evidence/experiment-a/run-01/Y/recheck-02/README.md'
    row['notes'] += ' round-02独立关闭E01/E02，新增E03/F03 P2接口updated_at序列化未关闭。首轮仍需修改/当时PC1，当前累计PC2=E02+PC08及E03+PC12；ADR0限已查范围、未查未来空。495/252/67Edge为独立复验；工具汇总失败/原稿补记/一日志覆盖限制保留。58点/接受空，非done后返工。'
update_csv(MAIN / 'evidence/metrics.csv', 'story_id', '2.1', metric)
def review_session(row):
    row['evidence_path'] += ';' + evidence_rel + '/session.json'
    row['notes'] += ' 同原Y评审聊天round-02于21:04:34开始、21:32:48冻结需修改，原两项关闭/新增F03；不新增聊天数，session_id/工时缺测仍空。'
update_csv(MAIN / 'evidence/work-sessions.csv', 'work_item_id', 'E-A-Y-REVIEW-01', review_session)

decision = MAIN / 'decision-log.md'
text = decision.read_text(encoding='utf-8')
assert '## D-181 ' not in text
text += '''
## D-181 2026-11-29 封存Y round-02，原两问题关闭、新F03待修

- **类型**：记录A转贴独立复验、沿原问题关闭及新发现并机械封存；不是人工接受、需求/规则修改或实际第二次修复授权。
- **真实输入**：A报告round-02仍需修改，原Y21-F01/F02关闭，新增Y21-F03/E03 P2：updated_at直接返回毫秒整数而未按契约输出带Z ISO8601；495后端/1排除、252前端、Edge67，保护输入零差异、服务停止，首轮保持/58点。未另述理由。
- **核验**：原107份证据清单及侧摘要一致，完整110项协调封存；原冻结报告快照、追加工具补记报告及finding-resolution摘要均由report-integrity核对。conclusion.sha256原report摘要对应保留快照，不伪称追加后正文未变。保留报告生成67误计65失败/重试及一份重启日志被同名后次覆盖的限制，JSON/截图/命令摘要仍在，不补造丢失字节。
- **时刻与计数**：原Y同一评审聊天21:04:34开始、21:32:48.271792结论冻结；沿原E01/E02独立关闭，resolved_at取冻结观测而非用户消息。新增E03+PC-12一次，已查范围累计PC事件对2、ADR0；首轮仍需修改/原P2=2/当时PC=1。新问题属于fix-01首次引入字段后的序列化，不把它回填首轮或重复计E01，不计done后返工。聊天ID/A投入等待缺测空，不新计聊天。
- **后续与边界**：1355份复验输入、前序封存和Y修后646项均保持、四端口空闲；准备只含Y本轮结果/时间契约的反馈包及原开发聊天修F03提示，实际修复待A核实界面并发送指令。保留0001—0007与库存值，仅必要接口序列化/消费测试，独立关闭交原评审后续轮次。两故事review/58点，无人工接受/整合/7天观察；原同日/跨日说明继续。协调不重测或修产品、不改规则/主线/Git索引，不提交推送或结束冲刺。
- **入口**：[Y round-02封存](evidence/experiment-a/run-01/Y/recheck-02/README.md)、[原结构化复验](evidence/experiment-a/run-01/Y/recheck-02/project/review-output/round-02/finding-resolution.json)。
'''
decision.write_text(text, encoding='utf-8', newline='')
tracking = MAIN / '_bmad-output/implementation-artifacts/preparation-tasks.md'
text = tracking.read_text(encoding='utf-8')
update = '''**2026-11-29 Y round-02封存（D-181）**：原F01/F02独立关闭，新增F03/E03 P2时间接口格式未关闭，本轮仍需修改；累计已查PC事件对2（首轮E02/PC08＋本轮E03/PC12），首轮原PC1/需修改不回改，ADR0限已查范围。107原清单匹配、完整110份协调封存；冻结原报告和工具补记双摘要核对，一重启日志覆盖限制保留。1355输入/前序封存/Y修后646份均未变，服务停止。准备原Y开发聊天仅修F03的下一阶段反馈，实际修复待A发送；review/58点，无接受/整合/7天观察。见[round-02封存](../../evidence/experiment-a/run-01/Y/recheck-02/README.md)。

'''
text = text.replace('# 准备任务及实验门禁跟踪\n', '# 准备任务及实验门禁跟踪\n\n' + update, 1)
tracking.write_text(text, encoding='utf-8', newline='')
shutil.copyfile(Path(__file__), ARCHIVE / 'coordinator-freeze.py')
print(json.dumps({'observed_at': now, 'decision': 'D-181', 'frozen_evidence_files': 110, 'closed': ['Y21-F01', 'Y21-F02'], 'open': ['Y21-F03'], 'cumulative_PC': 2, 'first_review_unchanged': True, 'accepted_points': 58}, ensure_ascii=False, indent=2))
