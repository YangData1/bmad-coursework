"""Mechanical snapshot of X; no product code is executed or reviewed."""
from pathlib import Path, PurePosixPath
import csv
import hashlib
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
X = LAB / 'X/project'
EVIDENCE = X / 'evidence/implementation/1.7/development-01'
OUT = LAB / 'coordinator/frozen/X/first-delivery-01'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/X/first-delivery-01'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    pure = PurePosixPath(rel)
    assert not pure.is_absolute() and '..' not in pure.parts and ':' not in rel and '\\' not in rel, rel
    target = root / rel
    assert target.resolve().is_relative_to(root.resolve()), rel
    part = target
    while part != root:
        assert not part.is_symlink() and not part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, rel
        part = part.parent
    return target

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

assert not OUT.exists() and not ARCHIVE.exists()
art = rows(EVIDENCE / 'artifact-manifest.csv')
code = rows(EVIDENCE / 'code-before-after.csv')
build = rows(EVIDENCE / 'build-sha256.csv')
before = rows(EVIDENCE / 'before-sha256.csv')
for row in art + build:
    path = safe(X, row['path'])
    assert sha(path) == row['sha256'] and path.stat().st_size == int(row['bytes']), row['path']
for row in code:
    assert row['status'] != 'deleted', row['path']
    path = safe(X, row['path'])
    assert sha(path) == row['after_sha256'] and path.stat().st_size == int(row['after_bytes']), row['path']
for row in before:
    path = safe(EVIDENCE / 'before', row['path'])
    assert sha(path) == row['sha256'] and path.stat().st_size == int(row['bytes']), row['path']
assert sha(EVIDENCE / 'artifact-manifest.csv') == (EVIDENCE / 'artifact-manifest.sha256').read_text().split()[0]
baseline = rows(MAIN / 'evidence/experiment-a/preparation-01/baseline-source-files.csv')
code_map = {r['path']: r for r in code}
assert len(baseline) == 111
for row in baseline:
    assert row['path'] in code_map and code_map[row['path']]['before_sha256'] == row['sha256'], row['path']
    assert sha(LAB / 'baseline/code' / row['path']) == row['sha256']

submitted_paths = {r['path'] for r in art} | {r['path'] for r in code} | {r['path'] for r in build}
submitted_paths |= {'evidence/implementation/1.7/development-01/artifact-manifest.csv', 'evidence/implementation/1.7/development-01/artifact-manifest.sha256'}
delivery_paths = {p.relative_to(X).as_posix() for p in EVIDENCE.rglob('*') if p.is_file()}
assert delivery_paths <= submitted_paths, sorted(delivery_paths - submitted_paths)
actual_sources = set()
for rel in ['backend/app', 'backend/migrations', 'backend/tests', 'frontend/src', 'frontend/tests', 'tools']:
    for parent, dirs, files in os.walk(X / rel, followlinks=False):
        dirs[:] = [d for d in dirs if d not in {'__pycache__', '.pytest_cache'}]
        for name in files:
            if not name.endswith(('.pyc', '.pyo')):
                actual_sources.add((Path(parent) / name).relative_to(X).as_posix())
assert actual_sources <= set(code_map), sorted(actual_sources - set(code_map))

protected = ['AGENTS.md', '_bmad-output/project-context.md', 'tools/lab_runtime.py', 'uv.lock', 'frontend/package-lock.json', 'pyproject.toml', 'frontend/package.json', '.gitattributes', '.python-version', 'decision-log.md', 'README.md', 'RUN-BASELINE.txt', 'BASELINE-ID.txt', 'BASELINE-FILES.csv', 'BASELINE-STATUS.txt'] + [r['path'] for r in baseline if r['path'].startswith('backend/migrations/')]
assert all(code_map[p]['status'] == 'unchanged' for p in protected)
final = json.loads((EVIDENCE / 'final-checks.json').read_text(encoding='utf-8-sig'))

patterns = {
    'private_key': r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'auth_header': r'(?i)authorization\s*[:=]\s*[\x22\x27]?(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{12,}',
    'smtp_literal': r'(?im)(?:smtp_password|smtp_authorization_code|smtp_auth_code)\s*[:=]\s*[\x22\x27][^\x22\x27\r\n]{12,}[\x22\x27]',
}
findings = []
for rel in submitted_paths:
    assert not rel.startswith(('runtime/', '.venv/', 'frontend/node_modules/', '.git/')), rel
    file = safe(X, rel)
    if file.suffix == '.png':
        continue
    data = file.read_text(encoding='utf-8', errors='replace')
    for kind, pattern in patterns.items():
        if re.search(pattern, data):
            findings.append({'path': rel, 'kind': kind})
assert not findings, findings

yfreeze = LAB / 'coordinator/frozen/Y/first-delivery-01'
yrows = json.loads((yfreeze / 'freeze-manifest.json').read_text(encoding='utf-8'))
assert all(sha(yfreeze / 'project' / r['path']) == r['sha256'] for r in yrows)
standards = []
for label in ['review-X', 'review-Y']:
    entries = json.loads((LAB / label / 'standards-manifest.json').read_text(encoding='utf-8-sig'))
    assert len(entries) == 202 and all(sha(safe(LAB / label / 'standards', r['path'])) == r['sha256'] for r in entries)
    standards.append(entries)
assert standards[0] == standards[1]
ports = []
for port in [8041, 5041, 5141, 9241]:
    with socket.socket() as sock:
        sock.settimeout(.3)
        ports.append({'port': port, 'listening': sock.connect_ex(('127.0.0.1', port)) == 0})
assert not any(row['listening'] for row in ports), ports
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=MAIN).strip()
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md', 'backend', 'frontend', 'tools', 'uv.lock', 'pyproject.toml'], cwd=MAIN).strip()

frozen_rows = []
for rel in sorted(submitted_paths):
    src = safe(X, rel)
    dest = OUT / 'project' / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    assert sha(src) == sha(dest)
    frozen_rows.append({'path': rel, 'bytes': dest.stat().st_size, 'sha256': sha(dest)})
    if not rel.startswith('frontend/dist/'):
        archived = ARCHIVE / 'project' / rel
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dest, archived)
        assert sha(archived) == sha(dest)
assert all(sha(X / row['path']) == row['sha256'] for row in frozen_rows), 'X changed during freeze'
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
report = {
    'observed_at': now, 'condition': 'X', 'story': '1.7', 'action': 'mechanical-first-delivery-freeze',
    'baseline_commit': '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5',
    'original_project': str(X), 'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE),
    'code_inventory_rows': len(code), 'artifact_inventory_rows': len(art), 'before_inventory_rows': len(before),
    'submitted_manifests_hash_size_verified': True, 'artifact_manifest_sidecar_verified': True,
    'complete_baseline_source_count': len(baseline),
    'modified_baseline_source_count': sum(sha(X / r['path']) != r['sha256'] for r in baseline),
    'source_and_delivery_path_coverage_verified': True,
    'frozen_project_file_count': len(frozen_rows), 'main_archived_project_file_count': sum(not r['path'].startswith('frontend/dist/') for r in frozen_rows),
    'external_only_build_artifacts': [r['path'] for r in frozen_rows if r['path'].startswith('frontend/dist/')],
    'protected_files_unchanged': protected, 'Y_frozen_project_files_verified': len(yrows),
    'review_standard_files_each': len(standards[0]), 'review_standards_equal': True,
    'ports': ports, 'runtime_databases_configs_credentials_inboxes_copied': False,
    'privacy_scan': {'patterns': list(patterns), 'findings': findings, 'not_a_proof_of_absence': True},
    'development_started_at': '2026-11-29T17:31:32+08:00',
    'developer_final_checks_observed_at': final['observed_at'],
    'exact_delivery_message_at': None, 'development_chat_id': None,
    'personal_active_minutes': None, 'personal_wait_minutes': None,
    'developer_reported_tests': {'backend_regression_passed': 491, 'deselected': 1, 'git_checkout_module_ignored': True, 'later_final_feature_passed': 36, 'frontend_passed': 228, 'build': 'passed', 'final_full_493_backend_suite_rerun': False},
    'developer_reported_edge_version': '158.0.4370.45', 'browser_check_type': 'real-installed-Edge-headless-automation',
    'independent_review_performed': False, 'first_review_result': None, 'PC_violation_count': None,
    'ADR_conflict_count': None, 'human_acceptance': None, 'post_done_rework_story_count': None,
    'accepted_points': 58, 'tests_rerun_by_coordinator': False,
    'read_audit_complete_client_export_available': False,
    'read_audit_scope': 'Developer SESSION, tool-read-write-log and recorded command metadata only; cannot prove all reads.',
    'reported_single_explicitly_authorized_external_read': 'Exact coordinator continuation prompt 02-X-reading-boundary-clarified-20261129.txt; no directory traversal reported, no other condition results in this file.',
    'strong_isolation': False, 'copy_is_not_OS_immutable': True,
    'coordinator_packaging_events': ['Initial read-only original-input check encountered removed old frontend/dist filename; subsequent check separates regenerated build output and fictional runtime DB from immutable inputs. Product was not changed.'],
}
note = f'''# X首次交付封存

封存核验观测：{now}。原代码清单140项、附件清单248项、变更前121项及清单旁侧摘要核对通过。封存项目{len(frozen_rows)}项；主项目归档{report['main_archived_project_file_count']}项，3份生产构建文件仅保留外部封存，其摘要保留。

外部封存：{OUT}

主项目归档：{ARCHIVE}

共同基线111份源码中修改4份；完整新增源码、测试、工具、规格/上下文、开发交付文档/日志/截图、前后摘要和全部差异均已保留。规则、0001—0005迁移、依赖锁和共同运行器原字节保持。运行数据库/配置/收件箱/登录材料/依赖环境不复制。

491后端回归及后补36项专项、228前端/构建、Edge158.0.4370.45两模式/三窗口/重启均是开发自检，有原日志；没有宣称最终完整493后端回归重跑。Edge为真实安装浏览器的headless自动操作，不是A本人验收。协调侧只核验包装，不重跑测试、不评代码、不补做功能检查。

开发实际开始17:31:32 +08:00，原最终检查观测{final['observed_at']}；准确交付消息时刻、聊天ID、A有效投入/等待缺测留空，不以墙钟差计工时。首评、PC/ADR计数、人工接受、接受后7天返工均空，累计58点不变。

内部历史规划reviews路径列举/暂停/澄清，以及开发者报告的操作者精确指定读取单一外部继续提示文件均保留原SESSION。后者是报告的用户授权例外，不抹成从未访问X外文件；该提示仅含X边界说明，无其他条件结果。当前未取得完整客户端工具导出，不声称全面审计或强隔离。

两份首交付现均已封存，Y原封存158项未变，两评审标准各202份且字节相同。后续只从本条件封存件复制评审材料，各自不含对方新增结果。封存为副本+摘要约定，不是操作系统不可写保护。原服务已停止，8041/5041/5141/9241无监听。
'''
for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(frozen_rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(sha(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')
print(json.dumps({'observed_at': now, 'frozen_project_files': len(frozen_rows), 'main_archived_files': report['main_archived_project_file_count'], 'manifest_sha256': sha(OUT / 'freeze-manifest.json'), 'snapshot': str(OUT)}, ensure_ascii=False, indent=2))
