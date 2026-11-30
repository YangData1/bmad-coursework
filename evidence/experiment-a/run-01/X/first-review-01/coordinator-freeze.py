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
PROJECT = LAB / 'review-X/project'
EVIDENCE = PROJECT / 'review-output/round-01'
OUT = LAB / 'coordinator/frozen/X/first-review-01'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/X/first-review-01'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    part = PurePosixPath(rel)
    assert not part.is_absolute() and '..' not in part.parts and ':' not in rel and '\\' not in rel
    path = root / rel
    assert path.resolve().is_relative_to(root.resolve())
    item = path
    while item != root:
        assert not item.is_symlink() and not item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        item = item.parent
    return path

assert not OUT.exists() and not ARCHIVE.exists()
outputs = json.loads((EVIDENCE / 'artifacts-manifest.json').read_text(encoding='utf-8-sig'))
for row in outputs['files']:
    file = safe(PROJECT, row['path'])
    assert file.is_relative_to(EVIDENCE)
    assert sha(file) == row['sha256'] and file.stat().st_size == int(row['bytes'])
assert sha(EVIDENCE / 'artifacts-manifest.json') == (EVIDENCE / 'artifacts-manifest.sha256').read_text().split()[0]
verdict = json.loads((EVIDENCE / 'first-verdict-freeze.json').read_text(encoding='utf-8-sig'))
assert sha(EVIDENCE / 'report.md') == verdict['report_sha256']
assert sha(EVIDENCE / 'findings.json') == verdict['findings_sha256']
findings = json.loads((EVIDENCE / 'findings.json').read_text(encoding='utf-8-sig'))
session = json.loads((EVIDENCE / 'session.json').read_text(encoding='utf-8-sig'))
assert findings['verdict'] == '通过' and findings['findings'] == [] and not findings['requires_product_changes']
assert findings['observed_pc_event_pair_count_in_checked_scope'] == 0
assert findings['observed_adr_event_pair_count_in_checked_scope'] == 0
actual = sorted(file.relative_to(PROJECT).as_posix() for file in EVIDENCE.rglob('*') if file.is_file())
assert len(actual) == 83 and len(outputs['files']) == 81
unlisted = sorted(set(actual) - {row['path'] for row in outputs['files']})
assert unlisted == ['review-output/round-01/artifacts-manifest.json', 'review-output/round-01/artifacts-manifest.sha256']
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

input_counts = {}
for condition in ['X', 'Y']:
    project = LAB / ('review-' + condition) / 'project'
    inputs = json.loads((project / 'REVIEW-INPUTS.json').read_text(encoding='utf-8'))
    assert all(sha(safe(project, r['path'])) == r['sha256'] for r in inputs['files'])
    input_counts[condition] = len(inputs['files'])
    frozen = LAB / 'coordinator/frozen' / condition / 'first-delivery-01'
    manifest = json.loads((frozen / 'freeze-manifest.json').read_text(encoding='utf-8'))
    assert all(sha(safe(frozen / 'project', r['path'])) == r['sha256'] for r in manifest)
y_review = LAB / 'coordinator/frozen/Y/first-review-01'
y_rows = json.loads((y_review / 'freeze-manifest.json').read_text(encoding='utf-8'))
assert len(y_rows) == 98 and all(sha(y_review / 'project' / r['path']) == r['sha256'] for r in y_rows)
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
    source = safe(PROJECT, rel)
    checksum = sha(source)
    for root in [OUT, ARCHIVE]:
        target = root / 'project' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        assert sha(target) == checksum
    frozen_rows.append({'path': rel, 'bytes': source.stat().st_size, 'sha256': checksum})
assert all(sha(PROJECT / row['path']) == row['sha256'] for row in frozen_rows)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
report = {
    'observed_at': now, 'action': 'mechanical-first-review-freeze', 'condition': 'X', 'story': '1.7',
    'source_project': str(PROJECT), 'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE),
    'review_started_at': session['started_at'], 'review_conclusion_frozen_at': verdict['frozen_at'],
    'review_chat_id': None, 'first_review_result': '通过', 'first_round_pass': True, 'product_findings': 0,
    'pc_event_pairs': [], 'pc_violation_count_in_checked_scope': 0, 'adr_conflict_count_in_checked_scope': 0,
    'unchecked_future_counts_remain_null': True,
    'original_output_manifest_rows_verified': 81, 'coordinator_frozen_evidence_file_count': 83,
    'manifest_sidecar_and_first_conclusion_hashes_verified': True,
    'protected_review_inputs_unchanged': input_counts, 'both_development_first_deliveries_unchanged': True,
    'Y_first_review_frozen_files_unchanged': 98, 'ports': ports,
    'runtime_databases_configs_credentials_inbox_environment_copied': False,
    'privacy_scan': {'patterns': list(patterns), 'findings': hits, 'not_a_proof_of_absence': True},
    'reviewer_regression_result': {'backend_passed': 493, 'deselected': 1, 'git_checkout_module_ignored': True, 'frontend_passed': 228},
    'coordinator_tests_or_code_review_performed': False, 'product_repairs_performed': False,
    'human_acceptance': None, 'accepted_points': 58, 'post_done_rework': None,
    'personal_active_minutes': None, 'personal_wait_minutes': None,
    'complete_client_tool_export_available': False, 'strong_isolation': False, 'copy_is_not_OS_immutable': True,
    'both_first_reviews_preserved': True, 'repair_stage_not_started': True,
}
note = f'''# X首次独立评审封存

协调核验观测：{now}。首轮结论保持“通过”，0项需修改产品问题；不是人工接受或故事完成。首评开始{session['started_at']}，原结论冻结{verdict['frozen_at']}，可核聊天ID及A投入/等待缺测空，不按墙钟估算。

原81份证据清单、清单旁侧摘要、report/findings首结论摘要全部一致。协调纳入完整83份文件（含两份清单自身文件），保存原失败/重测、工具预期修正及未执行项；原文件不回改。

外部封存：{OUT}

主项目归档：{ARCHIVE}

493后端通过/1指定排除且忽略共同Git测试模块、228前端、构建/两模式Edge/竞争/回滚/晚响应是新评审记录；协调侧不重新评审或重跑。已查范围PC/ADR各0，未来/未查范围留空，不扩为全系统结论。自动Edge不是A亲手验收。

X836/Y608受保护评审输入、两开发首交付及Y首评98份封存件均未变，四端口无监听。未复制runtime库/配置/登录/收件箱/浏览器/依赖，仅保存公开评审证据。静态秘密模式扫描无候选项，非完全隐私证明；完整客户端工具导出仍缺测，Full access非强隔离。

两首评现都已保全：X首轮通过，Y首轮需修改；各只有1条不同故事，不能据此认定规划必然改善结果。两故事仍review，58点，未人工接受/主线整合或开始接受后7天观察。后续只把Y自己的反馈给原Y开发聊天，单列收到标准后的修复成本与结果，不能覆盖口述条件首交付/首评；不传X代码/报告/提示或结论给Y。
'''
for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(frozen_rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(sha(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')

def update_csv(path, key, value, transform):
    raw = path.read_bytes()
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    row = next(r for r in rows if r[key] == value)
    fields = list(row)
    def serialized(item):
        stream = io.StringIO(newline='')
        csv.DictWriter(stream, fieldnames=fields).writerow(item)
        return stream.getvalue().encode('utf-8')
    before = serialized(row)
    assert raw.count(before) == 1
    transform(row)
    path.write_bytes(raw.replace(before, serialized(row), 1))

base = 'evidence/experiment-a/run-01/X/first-review-01'
evidence_path = base + '/project/review-output/round-01'
def metric_update(row):
    assert not row['first_review_result']
    row['first_review_result'] = '通过'
    row['pc_violation_count'] = '0'
    row['adr_conflict_count'] = '0'
    row['evidence_paths'] += ';' + base + '/README.md;' + evidence_path + '/findings.json'
    row['notes'] += ' 2026-11-29新聊天首评通过、0需修改产品问题；PC/ADR各0仅限已实际检查范围，未来/未测空。81份原清单及首结论摘要一致、完整83份协调封存。493/228为独立回归，原836输入未改；两首评都保全，无A接受/主线整合/7天观察，58点不变。'
update_csv(MAIN / 'evidence/metrics.csv', 'story_id', '1.7', metric_update)
def session_update(row):
    assert not row['started_at']
    row['started_at'] = session['started_at']
    row['session_purpose'] = 'X新聊天首轮独立评审及结果封存交接'
    row['evidence_path'] += ';' + evidence_path + '/session.json;' + base + '/README.md'
    row['notes'] += ' 原session记录首评19:32:08开始、19:55:59结论冻结；通过、0需修改。聊天ID/准确聊天结束/消息数缺测保持空，不能把结论冻结当聊天终止或个人工时。'
update_csv(MAIN / 'evidence/work-sessions.csv', 'work_item_id', 'E-A-X-REVIEW-01', session_update)

decision = MAIN / 'decision-log.md'
text = decision.read_text(encoding='utf-8')
assert '## D-179 ' not in text
text += '''
## D-179 2026-11-29 封存X首评通过结果，两首评均保全

- **类型**：接收A转贴独立首评并按既定流程封存；不是A人工接受、产品/规则变更或新的开发/修复授权。
- **真实输入**：A报告X/1.7首评通过、0需修改产品问题，19:55:59 +08:00冻结；493后端/1指定排除并忽略共同Git测试模块、228前端，构建/Edge两模式/竞争/回滚/晚响应通过，836输入结束摘要一致，服务停止。未来联动/NFR继续、未接受/done，58点。未另述理由。
- **核验**：原81份证据清单及旁侧摘要、首结论report/findings摘要全部匹配，完整83份协调封存；X836/Y608评审输入、两开发首交付、Y首评98份封存均未变，四端口无监听。不复制runtime库/配置/凭据/收件箱/浏览器/依赖；无产品重评或测试重跑。
- **指标与边界**：原首评19:32:08开始、19:55:59.217505冻结，聊天ID/个人投入/等待缺测空；X首轮通过、已查PC/ADR各0、未查未来空。不新增零问题事件、不将自动Edge当A验收，不据不同两故事各n=1宣称规划的因果效果或工时收益。Y原首轮需修改及两P2仍保持。
- **后续**：两首评已保全，可准备只含Y自身问题/证据及相关契约的修复交接；实际修复待操作者在原Y开发聊天发送具体指令，不在协调聊天实施，不向Y传X新增代码/提示/报告/结果。两故事review/58点，尚未整合/人工接受/7天观察，同日边界和跨日说明保持。
- **入口**：[X首评封存](evidence/experiment-a/run-01/X/first-review-01/README.md)、[原首评报告](evidence/experiment-a/run-01/X/first-review-01/project/review-output/round-01/report.md)。规则/主线产品/Git索引不改，不暂存提交推送，不结束冲刺。
'''
decision.write_text(text, encoding='utf-8', newline='')
tracking = MAIN / '_bmad-output/implementation-artifacts/preparation-tasks.md'
text = tracking.read_text(encoding='utf-8')
update = '''**2026-11-29 两首评已保全（D-179）**：X首评通过/0需修改，81原证据清单及首结论摘要一致、完整83份协调封存；X836/Y608输入/两开发首交付/Y首评98份均未变，服务已停。原X首评19:32:08开始/19:55:59冻结，493后端/228前端独立回归。已查PC/ADR各0，未来未测空；Y首轮需修改/两P2保持。准备Y自身反馈修复包，实际修复待操作者发送指令，不向Y传X新增结果，不在协调实施。两故事review、58点，未人工接受/整合/7天观察。见[X首评封存](../../evidence/experiment-a/run-01/X/first-review-01/README.md)。

'''
text = text.replace('# 准备任务及实验门禁跟踪\n', '# 准备任务及实验门禁跟踪\n\n' + update, 1)
tracking.write_text(text, encoding='utf-8', newline='')
shutil.copyfile(Path(__file__), ARCHIVE / 'coordinator-freeze.py')
print(json.dumps({'observed_at': now, 'decision': 'D-179', 'first_review_result': '通过', 'findings': 0, 'frozen_evidence_files': 83, 'both_first_reviews_preserved': True, 'accepted_points': 58}, ensure_ascii=False, indent=2))
