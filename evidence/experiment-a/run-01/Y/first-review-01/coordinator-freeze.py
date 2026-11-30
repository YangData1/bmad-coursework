"""Preserve the independent first-review evidence without re-reviewing code."""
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
PROJECT = LAB / 'review-Y/project'
EVIDENCE = PROJECT / 'review-output/round-01'
OUT = LAB / 'coordinator/frozen/Y/first-review-01'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/Y/first-review-01'
PREP = MAIN / 'evidence/experiment-a/preparation-01'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    pure = PurePosixPath(rel)
    assert not pure.is_absolute() and '..' not in pure.parts and ':' not in rel and '\\' not in rel
    path = root / rel
    assert path.resolve().is_relative_to(root.resolve())
    part = path
    while part != root:
        assert not part.is_symlink() and not part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        part = part.parent
    return path

assert not OUT.exists() and not ARCHIVE.exists()
outputs = json.loads((EVIDENCE / 'outputs-manifest.json').read_text(encoding='utf-8-sig'))
for row in outputs['files']:
    path = safe(PROJECT, row['path'])
    assert path.is_relative_to(EVIDENCE)
    assert path.stat().st_size == int(row['bytes']) and sha(path) == row['sha256'], row['path']
assert sha(EVIDENCE / 'outputs-manifest.json') == (EVIDENCE / 'outputs-manifest.json.sha256').read_text().split()[0]
for line in (EVIDENCE / 'first-conclusion.sha256').read_text().splitlines():
    checksum, rel = line.split(None, 1)
    assert sha(safe(EVIDENCE, rel.strip())) == checksum
findings = json.loads((EVIDENCE / 'findings.json').read_text(encoding='utf-8-sig'))
session = json.loads((EVIDENCE / 'session.json').read_text(encoding='utf-8-sig'))
assert findings['conclusion'] == '需修改' and len(findings['findings']) == 2
assert {f['id'] for f in findings['findings']} == {'Y21-F01', 'Y21-F02'}
assert all(f['severity'] == 'P2' and f['needs_modification'] for f in findings['findings'])
assert findings['metrics']['pc_violation_count_in_checked_scope'] == 1
assert findings['metrics']['adr_conflict_count_in_checked_scope'] == 0

actual = sorted(file.relative_to(PROJECT).as_posix() for file in EVIDENCE.rglob('*') if file.is_file())
assert len(actual) == 98
unlisted = sorted(set(actual) - {r['path'] for r in outputs['files']})
assert unlisted == ['review-output/round-01/outputs-manifest.json', 'review-output/round-01/outputs-manifest.json.sha256', 'review-output/round-01/seal-result.json']
patterns = {
    'private_key': r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'auth_header': r'(?i)authorization\s*[:=]\s*[\x22\x27]?(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{12,}',
    'signed_cookie': r'\.?eJ[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{20,}',
    'smtp_literal': r'(?im)(?:smtp_password|smtp_authorization_code|smtp_auth_code)\s*[:=]\s*[\x22\x27][^\x22\x27\r\n]{12,}[\x22\x27]',
}
privacy_hits = []
for rel in actual:
    file = safe(PROJECT, rel)
    if file.suffix == '.png':
        continue
    text = file.read_text(encoding='utf-8', errors='replace')
    for kind, pattern in patterns.items():
        if re.search(pattern, text):
            privacy_hits.append({'path': rel, 'kind': kind})
assert not privacy_hits, privacy_hits

input_data = json.loads((PROJECT / 'REVIEW-INPUTS.json').read_text(encoding='utf-8'))
assert len(input_data['files']) == 608
assert all(sha(safe(PROJECT, r['path'])) == r['sha256'] for r in input_data['files'])
x_project = LAB / 'review-X/project'
x_inputs = json.loads((x_project / 'REVIEW-INPUTS.json').read_text(encoding='utf-8'))
assert len(x_inputs['files']) == 836
assert all(sha(safe(x_project, r['path'])) == r['sha256'] for r in x_inputs['files'])
for condition in ['Y', 'X']:
    root = LAB / 'coordinator/frozen' / condition / 'first-delivery-01'
    rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
    assert all(sha(safe(root / 'project', r['path'])) == r['sha256'] for r in rows)
ports = []
for port in [8041, 5041, 5141, 9241]:
    with socket.socket() as sock:
        sock.settimeout(.3)
        ports.append({'port': port, 'listening': sock.connect_ex(('127.0.0.1', port)) == 0})
assert not any(row['listening'] for row in ports), ports
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=MAIN).strip()
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md', 'backend', 'frontend', 'tools', 'uv.lock', 'pyproject.toml'], cwd=MAIN).strip()

frozen_rows = []
for rel in actual:
    source = safe(PROJECT, rel)
    checksum = sha(source)
    for root in [OUT, ARCHIVE]:
        dest = root / 'project' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        assert sha(dest) == checksum
    frozen_rows.append({'path': rel, 'bytes': source.stat().st_size, 'sha256': checksum})
assert all(sha(PROJECT / r['path']) == r['sha256'] for r in frozen_rows)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
report = {
    'observed_at': now, 'action': 'mechanical-first-review-freeze', 'condition': 'Y', 'story': '2.1',
    'source_project': str(PROJECT), 'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE),
    'review_started_at': session['started_at'], 'review_conclusion_frozen_at': session['conclusion_frozen_at'],
    'review_chat_id': session['chat_id'], 'first_review_result': findings['conclusion'],
    'first_round_pass': False, 'finding_ids': ['Y21-F01', 'Y21-F02'], 'product_findings': 2, 'severity': 'P2',
    'pc_event_pairs': findings['metrics']['pc_event_pairs'], 'pc_violation_count_in_checked_scope': 1,
    'adr_conflict_count_in_checked_scope': 0, 'future_unchecked_counts_remain_null': True,
    'original_output_manifest_rows_verified': len(outputs['files']), 'coordinator_frozen_evidence_file_count': len(frozen_rows),
    'original_manifest_not_listing': unlisted, 'manifest_sidecar_and_first_conclusion_hashes_verified': True,
    'Y_review_protected_input_files_unchanged': 608, 'X_review_input_files_unchanged': 836,
    'both_development_first_deliveries_unchanged': True, 'ports': ports,
    'runtime_databases_config_credentials_inbox_environment_copied': False,
    'privacy_scan': {'patterns': list(patterns), 'findings': privacy_hits, 'not_a_proof_of_absence': True},
    'reviewer_regression_result': {'backend_passed': 488, 'deselected': 1, 'git_checkout_module_ignored': True, 'frontend_passed': 231},
    'coordinator_tests_or_code_review_performed': False, 'product_repairs_performed': False,
    'human_acceptance': None, 'accepted_points': 58, 'post_done_rework': None,
    'personal_active_minutes': None, 'personal_wait_minutes': None,
    'complete_client_tool_export_available': False, 'strong_isolation': False, 'copy_is_not_OS_immutable': True,
    'next_step': 'X independent review preflight; no Y repairs until both first reviews are preserved',
}
note = f'''# Y首次独立评审封存

协调封存核验观测：{now}。原首轮结论保持“需修改”，两个P2仍未修复/关闭。首评开始{session['started_at']}，原结论冻结{session['conclusion_frozen_at']}；聊天ID和A投入/等待缺测留空，不从墙钟差估算。

- Y21-F01 / Y21-E01：初始enabled/version/updated_at及清单状态缺失；不要求提前实现未来启停。
- Y21-F02 / Y21-E02：操作前未重核身份；本报告未将其认定为服务端越权或已证实数据泄露。

原报告/findings冻结摘要一致，原95份证据清单全部匹配。协调侧复制完整98份文件，包括两份清单自身文件及清单后生成的seal-result.json；原清单不回改，新freeze-manifest将98份全部纳入。

外部封存：{OUT}

主项目归档：{ARCHIVE}

评审记录已检查范围PC事件对1（Y21-E02+PC-08）、ADR冲突0；未来/未检查范围仍留空，不与2项独立缺陷相加。首次通过为false，后续修后通过也不能改写首轮。488后端/1排除、231前端以及Edge/独立probe等是新评审聊天实际记录，协调侧不重新评审或重跑产品。

Y评审原608份受保护输入未变，X评审836份输入未变，两开发首交付封存件均一致。四实验端口无监听，原报告记录Edge已停止。仅复制review-output公开证据，不复制runtime库/配置/收件箱/依赖或浏览器资料。静态秘密模式扫描未发现候选项，非绝无敏感信息证明。

原失败、辅助器修正、重测、原生与合成浏览器事件区分均保留，自动化不等于A亲手验收。完整客户端工具导出仍缺测，Full access非强隔离；副本和摘要也不等于操作系统不可写保护。

1.7/2.1仍review，58点，无人工接受/主线整合/接受后7天观察。下一步X另一个新聊天只读预检，再独立首评；不得把本目录、Y发现或本协调聊天带入X评审。两首评都保全后才安排Y修复。
'''
for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(frozen_rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(sha(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')

# Preserve all unrelated CSV bytes; update only records already created by this coordinator.
def update_csv_record(path, key, value, transform):
    raw = path.read_bytes()
    records = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    row = next(r for r in records if r[key] == value)
    fields = list(row)
    def serialize(item):
        stream = io.StringIO(newline='')
        csv.DictWriter(stream, fieldnames=fields).writerow(item)
        return stream.getvalue().encode('utf-8')
    old = serialize(row)
    assert raw.count(old) == 1
    transform(row)
    path.write_bytes(raw.replace(old, serialize(row), 1))

base_rel = 'evidence/experiment-a/run-01/Y/first-review-01'
evidence_rel = base_rel + '/project/review-output/round-01'
def metrics_update(row):
    assert not row['first_review_result']
    row['first_review_result'] = '需修改'
    row['pc_violation_count'] = '1'
    row['adr_conflict_count'] = '0'
    row['evidence_paths'] += ';' + base_rel + '/README.md;' + evidence_rel + '/findings.json'
    row['notes'] += ' 2026-11-29新聊天首评需修改，Y21-F01/F02两项P2未修复；PC1为Y21-E02+PC-08，ADR0仅在已实际检查范围，未来未测空。95份原清单及首结论摘要匹配、完整98份协调封存，原608输入未变。488/231为独立回归；无A接受或done后返工，58点不变。'
update_csv_record(MAIN / 'evidence/metrics.csv', 'story_id', '2.1', metrics_update)

def session_update(row):
    assert not row['started_at']
    row['started_at'] = session['started_at']
    row['session_purpose'] = 'Y新聊天首轮独立评审及结果封存交接'
    row['evidence_path'] += ';' + evidence_rel + '/session.json;' + base_rel + '/README.md'
    row['notes'] += ' 首评开始及结论冻结时刻按原session记录，需修改/两P2；聊天ID和准确结束/消息数缺测仍空，不把结论时刻当聊天结束。'
update_csv_record(MAIN / 'evidence/work-sessions.csv', 'work_item_id', 'E-A-Y-REVIEW-01', session_update)

issues = MAIN / 'evidence/issues.csv'
with issues.open(encoding='utf-8-sig', newline='') as stream:
    reader = csv.DictReader(stream)
    existing = list(reader)
    issue_fields = reader.fieldnames
assert not {r['event_id'] for r in existing} & {'Y21-E01', 'Y21-E02'}
with issues.open('a', encoding='utf-8', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=issue_fields)
    for finding in findings['findings']:
        row = {
            'event_id': finding['event_id'], 'story_id': '2.1', 'issue_type': '实验Y首轮P2产品契约缺陷',
            'rule_or_adr_id': ';'.join(finding['pc_violations'] + finding['adr_conflicts']),
            'description': finding['title'], 'review_id': 'ExperimentA/run-01/Y/round-01',
            'evidence_path': evidence_rel + '/report.md;' + evidence_rel + '/findings.json',
            'resolution': 'open；尚未修复/复验，等待两组首评均保全后安排',
            'notes': 'finding_id=' + finding['id'] + '；准确首次发现时刻未测，留空；原结论冻结' + session['conclusion_frozen_at'] + '不是发现或用户消息时刻。PC/ADR按event+编号去重，相关AD不自动计冲突；首轮需修改保持。',
        }
        writer.writerow({key: row.get(key, '') for key in issue_fields})

decision = MAIN / 'decision-log.md'
text = decision.read_text(encoding='utf-8')
assert '## D-177 ' not in text
text += '''
## D-177 2026-11-29 封存Y首轮独立评审需修改结论

- **类型**：接收A转贴独立首评并按既定流程封存；不是人工接受、修复委托、需求/规则变更或实质否决记录。
- **真实输入**：A报告Y/2.1首评需修改，两项P2（缺少初始状态/版本/更新时间、操作前未重核身份），488后端/1排除、231前端独立回归，输入收口零不符、服务/独立Edge停止；未改产品/接受/done，58点。未另述理由。
- **核验与封存**：原report/findings两份首结论摘要及95份outputs清单均一致，协调纳入完整98份（包括两清单自身及随后seal-result）；不回改原清单。Y评审608受保护输入、X评审836输入及两开发封存件均未变，8041/5041/5141/9241无监听。不复制runtime库/配置/凭据/收件箱/浏览器或依赖环境。
- **事实与度量**：首评开始18:53:44 +08:00，结论冻结19:20:00.135733 +08:00，来自原评审session；聊天ID/准确发现或消息时刻/A投入等待缺测空。Y21-F01/E01、Y21-F02/E02两P2仍open，已查范围PC事件对1（E02+PC-08）、ADR冲突0，未查未来范围空；不把普通缺陷与PC/AD相加。不将操作前重核缺失扩大成已证实服务端越权/泄露。首次需修改不因以后修复而改写。
- **后续边界**：先X另新聊天只读预检及同设置核对，再独立首评；不向X传播Y发现/结果或当前协调聊天。两组首评保全后才安排修复，不在本聊天修产品。两故事review/58点，未人工接受/主线整合或开始7天观察；Full access非强隔离、完整工具导出缺测。规则/主线产品/Git索引不改，不提交推送，不结束冲刺。
- **入口**：[Y首评封存](evidence/experiment-a/run-01/Y/first-review-01/README.md)、[原报告](evidence/experiment-a/run-01/Y/first-review-01/project/review-output/round-01/report.md)、[X新评审预检](evidence/experiment-a/preparation-01/prompts/04-X-review-preflight-20261129.txt)。
'''
decision.write_text(text, encoding='utf-8', newline='')

tracking = MAIN / '_bmad-output/implementation-artifacts/preparation-tasks.md'
text = tracking.read_text(encoding='utf-8')
update = '''**2026-11-29 Y首评封存接续（D-177）**：Y首评需修改，Y21-F01/F02两P2均open；已查PC事件对1（Y21-E02+PC-08）、ADR冲突0，未来未测空。原两份首结论摘要及95证据清单匹配，完整98份协调封存，Y608受保护输入/X836评审输入/两开发封存件均未变，服务已停。原首评开始18:53:44、结论冻结19:20:00 +08:00，不作工时/会话数推断。累计58点、两故事review，无人工接受/整合/7天观察。下一步X新聊天预检及同设置复核，尚不修Y，禁止把Y结果/当前聊天附入X。见[Y首评封存](../../evidence/experiment-a/run-01/Y/first-review-01/README.md)。

'''
text = text.replace('# 准备任务及实验门禁跟踪\n', '# 准备任务及实验门禁跟踪\n\n' + update, 1)
tracking.write_text(text, encoding='utf-8', newline='')
readme = PREP / 'README.md'
text = readme.read_text(encoding='utf-8')
text += '\n2026-11-29 D-177：[Y首评需修改已封存](../run-01/Y/first-review-01/README.md)，两P2未修复。下一步[X独立评审新聊天预检](prompts/04-X-review-preflight-20261129.txt)，不把Y发现倒灌给X。两首评保全后再修复，58点保持。\n'
readme.write_text(text, encoding='utf-8', newline='')
shutil.copyfile(Path(__file__), ARCHIVE / 'coordinator-freeze.py')
print(json.dumps({'observed_at': now, 'decision': 'D-177', 'first_review_result': '需修改', 'P2': 2, 'pc_in_checked_scope': 1, 'adr_in_checked_scope': 0, 'frozen_evidence_files': len(frozen_rows), 'accepted_points': 58, 'next': 'X review preflight'}, ensure_ascii=False, indent=2))
