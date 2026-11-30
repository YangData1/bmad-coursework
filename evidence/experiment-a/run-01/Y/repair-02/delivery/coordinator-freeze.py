from pathlib import Path, PurePosixPath
import csv
import hashlib
import io
import json
import os
import re
import shutil
import socket
import stat
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo

LAB = Path(r'D:\CourseLabs\ExperimentA\run-01')
MAIN = Path(r'D:\UserData\Documents\ChatGPT\软件工程项目')
Y = LAB / 'Y/project'
DELIVERY = Y / 'delivery-fix-02'
OUT = LAB / 'coordinator/frozen/Y/repair-02'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/Y/repair-02/delivery'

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
with (DELIVERY / 'SHA256-after.csv').open(encoding='utf-8-sig', newline='') as stream:
    manifest = list(csv.DictReader(stream))
assert len(manifest) == 1123
assert len({r['path'].casefold() for r in manifest}) == len(manifest)
for row in manifest:
    rel = row['path']
    if rel.startswith('runtime/'):
        assert rel.startswith(('runtime/fix-02/build/', 'runtime/fix-02/edge/', 'runtime/y-source-baseline/')) or (rel.startswith('runtime/fix-02/http-') and rel.endswith('.json')) or rel == 'runtime/fix-02/prepare-result.json'
        assert Path(rel).suffix in {'.py', '.js', '.css', '.html', '.vue', '.png', '.json'}
    assert not rel.startswith(('.venv/', 'frontend/node_modules/', '.git/'))
    assert Path(rel).suffix not in {'.sqlite3', '.db', '.bak'}
    file = safe(Y, rel)
    assert sha(file) == row['sha256'] and file.stat().st_size == int(row['bytes']), rel
assert sha(DELIVERY / 'SHA256-after.csv') == (DELIVERY / 'SHA256-after.csv.sha256').read_text().split()[0]
before = json.loads((DELIVERY / 'source-before.json').read_text(encoding='utf-8-sig'))
after = json.loads((DELIVERY / 'source-after.json').read_text(encoding='utf-8-sig'))
increment = json.loads((DELIVERY / 'fix01-to-fix02-changes.json').read_text(encoding='utf-8-sig'))
assert len(before) == 132 and len(after) == 138 and len(increment) == 11
for row in before:
    assert sha(safe(DELIVERY / 'source-before', row['path'])) == row['sha256']
for row in after:
    assert sha(safe(DELIVERY / 'source-after', row['path'])) == row['sha256']
    assert sha(safe(Y, row['path'])) == row['sha256']
before_map = {r['path']: r for r in before}
after_map = {r['path']: r for r in after}
changed = {p for p, row in after_map.items() if p not in before_map or before_map[p]['sha256'] != row['sha256']}
assert changed == {r['path'] for r in increment}
for row in increment:
    assert row['after_sha256'] == after_map[row['path']]['sha256']
    if row['before_sha256']:
        assert row['before_sha256'] == before_map[row['path']]['sha256']
    assert sha(Y / row['replacement']) == row['after_sha256']
protected = json.loads((DELIVERY / 'protected-before.json').read_text(encoding='utf-8-sig'))
assert len(protected) == 621
assert all(sha(safe(Y, row['path'])) == row['sha256'] for row in protected)
first = LAB / 'coordinator/frozen/Y/repair-01'
first_rows = json.loads((first / 'freeze-manifest.json').read_text(encoding='utf-8'))
first_map = {r['path']: r for r in first_rows}
assert all(sha(first / 'project' / row['path']) == row['sha256'] for row in first_rows)
assert all(row['path'] in first_map and first_map[row['path']]['sha256'] == row['sha256'] for row in before)
for row in first_rows:
    if row['path'].startswith(('delivery/', 'backend/migrations/', 'frontend/dist/')) or row['path'] in {'pyproject.toml', 'uv.lock', 'frontend/package.json', 'frontend/package-lock.json'}:
        assert sha(safe(Y, row['path'])) == row['sha256']
actual_sources = set()
for rel in ['backend/app', 'backend/migrations', 'backend/tests', 'frontend/src', 'frontend/tests', 'tools']:
    for parent, dirs, files in os.walk(Y / rel, followlinks=False):
        dirs[:] = [d for d in dirs if d not in {'__pycache__', '.pytest_cache'}]
        for name in files:
            if not name.endswith(('.pyc', '.pyo')):
                actual_sources.add((Path(parent) / name).relative_to(Y).as_posix())
assert actual_sources <= set(after_map), sorted(actual_sources - set(after_map))
all_paths = {row['path'] for row in manifest} | {'delivery-fix-02/SHA256-after.csv', 'delivery-fix-02/SHA256-after.csv.sha256'}
delivery_paths = {file.relative_to(Y).as_posix() for file in DELIVERY.rglob('*') if file.is_file()}
assert len(delivery_paths) == 335 and delivery_paths <= all_paths

patterns = {
    'private_key': r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'auth_header': r'(?i)authorization\s*[:=]\s*[\x22\x27]?(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{12,}',
    'signed_cookie': r'\.?eJ[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{20,}',
    'smtp_literal': r'(?im)(?:smtp_password|smtp_authorization_code|smtp_auth_code)\s*[:=]\s*[\x22\x27][^\x22\x27\r\n]{12,}[\x22\x27]',
}
hits = []
for rel in all_paths:
    file = safe(Y, rel)
    if file.suffix == '.png':
        continue
    text = file.read_text(encoding='utf-8', errors='replace')
    for kind, pattern in patterns.items():
        if re.search(pattern, text):
            hits.append({'path': rel, 'kind': kind})
assert not hits, hits

for condition in ['X', 'Y']:
    for phase in ['first-delivery-01', 'first-review-01']:
        frozen = LAB / 'coordinator/frozen' / condition / phase
        rows = json.loads((frozen / 'freeze-manifest.json').read_text(encoding='utf-8'))
        assert all(sha(frozen / 'project' / row['path']) == row['sha256'] for row in rows)
    project = LAB / ('review-' + condition) / 'project'
    inputs = json.loads((project / 'REVIEW-INPUTS.json').read_text(encoding='utf-8'))
    assert all(sha(project / row['path']) == row['sha256'] for row in inputs['files'])
ports = []
for port in [8041, 5041, 5141, 9241]:
    with socket.socket() as sock:
        sock.settimeout(.3)
        ports.append({'port': port, 'listening': sock.connect_ex(('127.0.0.1', port)) == 0})
assert not any(row['listening'] for row in ports)
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=MAIN).strip()
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md', 'backend', 'frontend', 'tools', 'uv.lock', 'pyproject.toml'], cwd=MAIN).strip()

frozen_rows = []
external_only = []
for rel in sorted(all_paths):
    source = safe(Y, rel)
    checksum = sha(source)
    target = OUT / 'project' / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert sha(target) == checksum
    frozen_rows.append({'path': rel, 'bytes': target.stat().st_size, 'sha256': checksum})
    if rel.startswith(('runtime/y-source-baseline/', 'runtime/fix-02/build/', 'frontend/dist/')):
        external_only.append(rel)
    else:
        dest = ARCHIVE / 'project' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(target, dest)
        assert sha(dest) == checksum
assert all(sha(Y / row['path']) == row['sha256'] for row in frozen_rows)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
final = json.loads((DELIVERY / 'final-verification.json').read_text(encoding='utf-8-sig'))
session = json.loads((DELIVERY / 'session.json').read_text(encoding='utf-8-sig'))
report = {
    'observed_at': now, 'action': 'mechanical-repair-delivery-freeze', 'condition': 'Y', 'story': '2.1',
    'source_project': str(Y), 'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE),
    'manifest_rows_verified': 1123, 'manifest_sidecar_verified': True,
    'source_before_files_verified': 132, 'source_after_files_verified': 138,
    'incremental_changed_files': 5, 'incremental_added_files': 6,
    'protected_file_count_verified': 621, 'source_and_evidence_coverage_verified': True,
    'frozen_project_files': len(frozen_rows), 'main_archived_project_files': len(frozen_rows) - len(external_only),
    'external_only': external_only,
    'external_runtime_whitelist_is_only_source_snapshots_build_artifacts_and_public_Edge_HTTP_evidence': True,
    'private_runtime_or_database_files_copied': False,
    'privacy_scan': {'patterns': list(patterns), 'findings': hits, 'not_a_proof_of_absence': True},
    'migrations_0001_through_0007_unchanged': True, 'new_migration': None,
    'first_deliveries_reviews_and_review_inputs_unchanged': True, 'ports': ports,
    'repair_started_at': session['started_at'], 'developer_final_verification_at': final['finished_at'],
    'developer_reported_backend_passed': 501, 'specified_test_deselected': 1, 'git_checkout_module_ignored': True,
    'developer_reported_frontend_passed': 258, 'developer_reported_Edge': '158.0.4370.45/headless',
    'coordinator_reran_tests_or_independently_reviewed': False,
    'issues': {'Y21-F01': 'closed independently in round-02', 'Y21-F02': 'closed independently in round-02', 'Y21-F03': 'developer-fixed; independent round-03 pending'},
    'first_review_result_unchanged': '需修改', 'PC_first_review_count_unchanged': 1, 'ADR_first_review_count_unchanged': 0,
    'independent_issue_closure': None, 'human_acceptance': None, 'accepted_points': 58,
    'repair_chat_id': None, 'personal_active_minutes': None, 'personal_wait_minutes': None, 'post_done_rework': None,
    'new_feedback_inputs_after_first_review': True, 'copy_is_not_OS_immutable': True,
}
note = f'''# Y F03修复交付fix-02封存

协调核验：{now}。1123项清单及旁侧摘要全部匹配；132修前/138修后源码快照、11项增量（5修改/6新增）和621保护项一致。完整封存{len(frozen_rows)}项，主归档{len(frozen_rows)-len(external_only)}项；旧源码快照/构建物仅外部封存，公开Edge/HTTP截图/JSON入主归档，无数据库/配置/凭据/浏览器资料/依赖复制。

外部封存：{OUT}

主项目归档：{ARCHIVE}

0001—0007、历史交付/反馈及原构建保持，无新增迁移。库存整数不因接口序列化修复而改写；时间格式/库存对应等是开发自检记录，独立复验尚未开始，协调未重跑测试或评代码。

开发开始{session['started_at']}，收口{final['finished_at']}；501后端/1指定排除且忽略Git模块、258前端/构建/两模式HTTP与Edge、停服重启按原日志保留。实际Edge自动操作不是A人工验收，工具解析/未命中/会话号失败及缺失stderr限制按SELF-CHECK保留。

原F01/F02在round-02关闭；F03仅开发已修，待原Y评审round-03独立决定。原首轮需修改及PC1/ADR0、本轮前累计PC2历史分别保留，不回填首次通过。两故事review/58点，未接受/整合/7天观察，投入/等待/聊天ID缺测留空。四端口无监听，前序封存件及受保护评审输入不改。

下一步仅在原Y评审project下创建recheck-03/project独立副本，沿原聊天输出round-03；同日边界11月30日00:00仍保持，不能提前称实验全部同日通过。
'''

for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(frozen_rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(sha(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')
shutil.copyfile(Path(__file__), ARCHIVE / 'coordinator-freeze.py')
print(json.dumps({'observed_at': now, 'frozen_project_files': len(frozen_rows), 'main_archived_project_files': len(frozen_rows)-len(external_only), 'repair_started_at': session['started_at'], 'independent_closure_pending': True, 'points': 58}, ensure_ascii=False, indent=2))
