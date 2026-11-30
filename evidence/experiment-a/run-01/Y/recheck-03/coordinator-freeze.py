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
PROJECT = LAB / 'review-Y/project/recheck-03/project'
EVIDENCE = PROJECT / 'review-output/round-03'
OUT = LAB / 'coordinator/frozen/Y/recheck-03'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/Y/recheck-03'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    pure = PurePosixPath(rel)
    assert not pure.is_absolute() and '..' not in pure.parts and ':' not in rel and '\\' not in rel
    file = root / rel
    assert file.resolve().is_relative_to(root.resolve())
    item = file
    while item != root:
        assert not item.is_symlink() and not item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        item = item.parent
    return file

assert not OUT.exists() and not ARCHIVE.exists()
manifest = json.loads((EVIDENCE / 'outputs-manifest.json').read_text(encoding='utf-8-sig'))
assert len(manifest['files']) == 149 and manifest['path_base'] == 'review-output/round-03'
for row in manifest['files']:
    file = safe(EVIDENCE, row['path'])
    assert sha(file) == row['sha256'] and file.stat().st_size == int(row['bytes'])
assert sha(EVIDENCE / 'outputs-manifest.json') == (EVIDENCE / 'outputs-manifest.json.sha256').read_text().split()[0]
for line in (EVIDENCE / 'conclusion.sha256').read_text().splitlines():
    checksum, name = line.split(None, 1)
    assert sha(safe(EVIDENCE, name.strip())) == checksum
integrity = json.loads((EVIDENCE / 'report-integrity.json').read_text(encoding='utf-8-sig'))
assert sha(EVIDENCE / 'report.md') == integrity['actual_report_sha256'] == integrity['frozen_report_sha256']
assert sha(EVIDENCE / 'finding-resolution.json') == integrity['actual_resolution_sha256'] == integrity['frozen_resolution_sha256']
resolution = json.loads((EVIDENCE / 'finding-resolution.json').read_text(encoding='utf-8-sig'))
assert resolution['conclusion'].startswith('通过') and not resolution['new_findings']
original = resolution['original_findings_resolution']
assert len(original) == 1 and original[0]['finding_id'] == 'Y21-F03'
assert original[0]['status'] == '关闭' and original[0]['independent_verification_passed']
assert resolution['metrics']['cumulative_distinct_pc_event_pairs_in_checked_scope'] == 2
assert resolution['metrics']['cumulative_adr_conflicts_in_checked_scope'] == 0
actual = sorted(file.relative_to(EVIDENCE).as_posix() for file in EVIDENCE.rglob('*') if file.is_file())
assert len(actual) == 151
assert set(actual) - {r['path'] for r in manifest['files']} == {'outputs-manifest.json', 'outputs-manifest.json.sha256'}
patterns = {
    'private_key': r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'auth_header': r'(?i)authorization\s*[:=]\s*[\x22\x27]?(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{12,}',
    'signed_cookie': r'\.?eJ[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{20,}',
    'smtp_literal': r'(?im)(?:smtp_password|smtp_authorization_code|smtp_auth_code)\s*[:=]\s*[\x22\x27][^\x22\x27\r\n]{12,}[\x22\x27]',
}
hits = []
for rel in actual:
    file = safe(EVIDENCE, rel)
    if file.suffix == '.png':
        continue
    text = file.read_text(encoding='utf-8', errors='replace')
    for kind, pattern in patterns.items():
        if re.search(pattern, text):
            hits.append({'path': rel, 'kind': kind})
assert not hits, hits
inputs = json.loads((PROJECT / 'RECHECK-INPUTS.json').read_text(encoding='utf-8'))
assert len(inputs['files']) == 1950
assert all(sha(safe(PROJECT, row['path'])) == row['sha256'] for row in inputs['files'])
stages = [('X', 'first-delivery-01'), ('X', 'first-review-01'), ('Y', 'first-delivery-01'), ('Y', 'first-review-01'), ('Y', 'repair-01'), ('Y', 'recheck-02'), ('Y', 'repair-02')]
for condition, phase in stages:
    root = LAB / 'coordinator/frozen' / condition / phase
    rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
    assert all(sha(root / 'project' / row['path']) == row['sha256'] for row in rows)
ports = []
for port in [8041, 5041, 5141, 9241]:
    with socket.socket() as sock:
        sock.settimeout(.3)
        ports.append({'port': port, 'listening': sock.connect_ex(('127.0.0.1', port)) == 0})
assert not any(row['listening'] for row in ports)
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=MAIN).strip()
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md', 'backend', 'frontend', 'tools', 'uv.lock', 'pyproject.toml'], cwd=MAIN).strip()
frozen_rows = []
for rel in actual:
    source = EVIDENCE / rel
    target_rel = 'review-output/round-03/' + rel
    checksum = sha(source)
    for root in [OUT, ARCHIVE]:
        target = root / 'project' / target_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        assert sha(target) == checksum
    frozen_rows.append({'path': target_rel, 'bytes': source.stat().st_size, 'sha256': checksum})
assert all(sha(PROJECT / row['path']) == row['sha256'] for row in frozen_rows)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
report = {
    'observed_at': now, 'action': 'mechanical-independent-recheck-freeze', 'condition': 'Y', 'story': '2.1', 'round': 3,
    'source_project': str(PROJECT), 'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE),
    'review_started_at': resolution['started_at'], 'conclusion_frozen_at': resolution['conclusion_frozen_at'],
    'conclusion': resolution['conclusion'], 'closed': ['Y21-F03'], 'F01_F02_no_regression_reported': True,
    'new_product_findings': 0, 'outstanding_confirmed_product_findings': 0,
    'first_review_result_preserved': '需修改', 'round02_result_preserved': '需修改',
    'new_PC_event_pairs': 0, 'cumulative_PC_event_pairs_checked_scope': 2, 'cumulative_ADR_conflicts_checked_scope': 0,
    'unchecked_future_counts': None, 'original_output_manifest_rows_verified': 149,
    'frozen_evidence_files': 151, 'report_and_resolution_frozen_bytes_unchanged': True,
    'post_freeze_tool_addendum_preserved': True,
    'tool_limits': ['Seal helper originally mapped grouped paths to the wrong relative root, stopped on nonexistent internal path; corrected helper and original attempt/addendum retained.', 'One empty-output log was not created by Tee; missing original output not invented.'],
    'protected_input_files_unchanged': 1950, 'previous_frozen_stages_unchanged': True, 'ports': ports,
    'privacy_scan': {'patterns': list(patterns), 'findings': hits, 'not_a_proof_of_absence': True},
    'private_runtime_database_credentials_environment_copied': False,
    'reviewer_reported_tests': {'backend_passed': 501, 'deselected': 1, 'Git_module_ignored': True, 'frontend_passed': 258, 'Edge_checks': 65},
    'coordinator_retested_or_repaired_product': False, 'human_acceptance': None, 'accepted_points': 58,
    'chat_count_increment': 0, 'chat_id': None, 'personal_active_minutes': None, 'personal_wait_minutes': None,
    'post_done_rework': None, 'integration_started': False,
    'strong_isolation': False, 'copy_is_not_OS_immutable': True,
}
note = f'''# Y round-03独立复验封存

协调封存核验：{now}。F03/E03独立关闭，F01/F02未见回退，无新增需修改问题。当前两候选均已完成各自独立评审/必要修复复验，但尚未整合和A人工接受，仍review/58点。

复验开始{resolution['started_at']}，结论冻结{resolution['conclusion_frozen_at']}。149份原证据清单、清单侧摘要、report/关闭记录冻结摘要一致，完整151份协调封存。封存工具路径映射失败另附post-freeze-tool-addendum及原辅助器，未改冻结报告，工具失败不抹为从未发生。

外部封存：{OUT}

主项目归档：{ARCHIVE}

独立501后端/1指定排除且ignore Git模块、258前端、65 Edge及构建等有原证据，协调未重测或评代码。自动Edge不是A本人验收。1950受保护输入、所有前序封存件保持，四端口无监听；无私有库/配置/登录/收件箱/浏览器/依赖内容复制，Full access非强隔离。

原首轮需修改/两P2及当时PC1、round-02需修改/新增F03保持；沿E03关闭不重计。Y已查累计PC事件对2、ADR0，未查未来空；X首轮通过/PC0/ADR0原件保持。开发/首评/修复/复验均在11月29日完成，只能按该阶段边界陈述，整合/人工接受/7天观察继续待后续，不称整个实验或冲刺结束。

下一步先展示独立外部整合方案/输入及冲突清单，再取得对应实施授权；正式整合后仍需独立核验与A分批亲手检查/分别明确接受，满足DOD才各加5点。主项目产品/规则及Git索引保持不变，不自动提交推送或开始其他故事。
'''
for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(frozen_rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(sha(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')

def update_csv(path, key, value, transform):
    raw = path.read_bytes()
    records = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    row = next(r for r in records if r[key] == value)
    fields = list(row)
    def serial(item):
        out = io.StringIO(newline='')
        csv.DictWriter(out, fieldnames=fields).writerow(item)
        return out.getvalue().encode('utf-8')
    before = serial(row)
    assert raw.count(before) == 1
    transform(row)
    path.write_bytes(raw.replace(before, serial(row), 1))

base = 'evidence/experiment-a/run-01/Y/recheck-03'
ev = base + '/project/review-output/round-03'
def close(row):
    assert not row['resolved_at']
    row['resolution'] = '原Y评审round-03独立复验通过并关闭，原各轮结论保持'
    row['resolved_at'] = resolution['conclusion_frozen_at']
    row['retest_evidence'] = ev + '/report.md;' + ev + '/finding-resolution.json'
    row['notes'] += ' resolved_at取独立结论冻结观测，非用户精确消息时刻；F01/F02未见回退，无新增需修改，历史E03+PC12保留，不因关闭删除或重计。'
update_csv(MAIN / 'evidence/issues.csv', 'event_id', 'Y21-E03', close)
def metric(row):
    assert row['first_review_result'] == '需修改' and row['pc_violation_count'] == '2'
    row['evidence_paths'] += ';' + ev + '/finding-resolution.json;' + base + '/README.md'
    row['notes'] += ' round-03于23:02:59冻结通过，F03独立关闭，原F01/F02无回退、无新待修改。501/258/65Edge独立复验，149原清单/151完整封存。首轮仍需修改/累计PC2/ADR0保持，当前0待改不是首轮0；review/58点，未整合/人工接受或7天观察。'
update_csv(MAIN / 'evidence/metrics.csv', 'story_id', '2.1', metric)
def session_update(row):
    row['evidence_path'] += ';' + ev + '/session.json'
    row['notes'] += ' 同原Y评审聊天round-03于22:45:03开始、23:02:59冻结通过，E03关闭，无新问题；不新增聊天数，ID/投入等待仍缺测。'
update_csv(MAIN / 'evidence/work-sessions.csv', 'work_item_id', 'E-A-Y-REVIEW-01', session_update)
decision = MAIN / 'decision-log.md'
text = decision.read_text(encoding='utf-8')
assert '## D-183 ' not in text
text += '''
## D-183 2026-11-29 Y round-03关闭F03并封存，进入整合方案交接

- **类型**：A转贴独立复验结果、沿原事件关闭及机械封存，不是A人工接受、规则/范围变更、主线整合或Git写入授权。
- **真实输入**：A报告round-03于23:04 +08:00封存，F03独立通过关闭、F01/F02无回退、无新待改；501后端/1指定排除、258前端、65 Edge/构建通过，保护摘要零差异，服务/Edge停止，原各轮/PC累计2/58点及未接受未done/7天观察保持。未另述理由。
- **核验**：149份原输出清单及侧摘要匹配，report/finding-resolution冻结字节一致，完整151份协调封存。原报告23:02:59.803042结论冻结/22:45:03开始；后续封存工具组路径误映射失败由独立补记/原尝试保留，不回改报告为从未失败。1950输入和前序全部封存件保持、四端口无监听，不复制私有运行库/配置/凭据/浏览器/依赖。
- **指标与时间边界**：E03沿原ID独立关闭，当前Y无待改产品问题；首轮仍需修改/当时P2=2/PC1、round02需修改及新事件保持，Y已查累计PC2/ADR0，不重计关闭。X首轮通过/0需改/PC0/ADR0保持。开发/两首评/必要修复复验均于11月29日完成，但正式整合/人工接受/7天观察未完成，不称完整实验或冲刺结束、不推算工时/会话ID/收益。
- **后续与边界**：只准备主项目外整合方案、准确目录和三方输入/冲突清单，待A明确对应实施授权；不在本轮合并产品、运行整合或主线应用。最终整合另独立核验/人工逐批检查并分别接受才done计点，当前两故事review/58点。原AGENTS/project-context、主线产品及Git索引不改，不暂存提交推送，不个人库/凭据/真实邮件/AutoDL，不启动其他故事。
- **入口**：[Y round-03封存](evidence/experiment-a/run-01/Y/recheck-03/README.md)、[原独立关闭记录](evidence/experiment-a/run-01/Y/recheck-03/project/review-output/round-03/finding-resolution.json)。
'''
decision.write_text(text, encoding='utf-8', newline='')
tracking = MAIN / '_bmad-output/implementation-artifacts/preparation-tasks.md'
text = tracking.read_text(encoding='utf-8')
update = '''**2026-11-29 Y问题全部独立关闭（D-183）**：round-03独立关闭F03，F01/F02未回退、无新增需修改；149原清单及冻结结论匹配，完整151份协调封存，1950输入/前序封存保持，服务停止。501/258/65Edge为本轮独立复验，23:02:59冻结。首轮需修改及累计PC2/ADR0不回改；X首轮通过原件保持。开发/评审/修复复验均11月29日完成，整合/人工接受/7天观察仍未执行，两故事review/58点。下一步先展示外部整合方案及冲突输入，再取对应实施授权，不直接主线合并。见[round-03封存](../../evidence/experiment-a/run-01/Y/recheck-03/README.md)。

'''
text = text.replace('# 准备任务及实验门禁跟踪\n', '# 准备任务及实验门禁跟踪\n\n' + update, 1)
tracking.write_text(text, encoding='utf-8', newline='')
shutil.copyfile(Path(__file__), ARCHIVE / 'coordinator-freeze.py')
print(json.dumps({'observed_at': now, 'decision': 'D-183', 'frozen_evidence_files': 151, 'closed': 'Y21-F03', 'open_product_findings': 0, 'human_acceptance': None, 'accepted_points': 58, 'integration_started': False}, ensure_ascii=False, indent=2))
