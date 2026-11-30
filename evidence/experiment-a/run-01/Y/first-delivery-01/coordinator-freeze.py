"""Coordinator-only mechanical snapshot. Never executes submitted project code."""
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
Y = LAB / 'Y/project'
OUT = LAB / 'coordinator/frozen/Y/first-delivery-01'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/Y/first-delivery-01'
BASELINE = '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    posix = PurePosixPath(rel)
    assert not posix.is_absolute() and '..' not in posix.parts and '\\' not in rel and ':' not in rel, rel
    target = root / rel
    assert target.resolve().is_relative_to(root.resolve()), rel
    item = target
    while item != root:
        assert not item.is_symlink(), rel
        assert not (item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT), rel
        item = item.parent
    return target

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))

def git(*args):
    return subprocess.check_output(['git', *args], cwd=MAIN).decode('utf-8').strip()

assert not OUT.exists() and not ARCHIVE.exists(), 'Never overwrite an existing freeze'
manifest = rows(Y / 'delivery/SHA256SUMS.csv')
assert len({r['path'].casefold() for r in manifest}) == len(manifest)
for row in manifest:
    file = safe(Y, row['path'])
    assert file.is_file() and file.stat().st_size == int(row['bytes'])
    assert digest(file) == row['sha256'], row['path']
assert digest(Y / 'delivery/SHA256SUMS.csv') == (Y / 'delivery/SHA256SUMS.csv.sha256').read_text().split()[0]

source = rows(Y / 'delivery/source-files.csv')
source_by_path = {r['path']: r for r in source}
baseline = rows(MAIN / 'evidence/experiment-a/preparation-01/baseline-source-files.csv')
baseline_by_path = {r['path']: r for r in baseline}
assert len(baseline) == 111
for row in baseline:
    assert digest(safe(LAB / 'baseline/code', row['path'])) == row['sha256']
    actual = source_by_path[row['path']]
    assert actual['before_sha256'] == row['sha256'], row['path']
for row in source:
    assert digest(safe(Y, row['path'])) == row['sha256']
    assert int(row['bytes']) == (Y / row['path']).stat().st_size
actual_source = set()
for rel in ['backend/app', 'backend/migrations', 'backend/tests', 'frontend/src', 'frontend/tests', 'tools']:
    for parent, dirs, files in os.walk(Y / rel, followlinks=False):
        dirs[:] = [d for d in dirs if d not in {'__pycache__', '.pytest_cache'}]
        for name in files:
            if not name.endswith(('.pyc', '.pyo')):
                actual_source.add((Path(parent) / name).relative_to(Y).as_posix())
assert not actual_source - set(source_by_path), sorted(actual_source - set(source_by_path))
change_rows = rows(Y / 'delivery/changes.csv')
actual_changes = {r['path'] for r in source if r['status'] != 'unchanged'}
assert actual_changes == {r['path'] for r in change_rows}, (actual_changes, change_rows)

x_input = json.loads((LAB / 'coordinator/X-input-manifest.json').read_text(encoding='utf-8-sig'))
x_changes = [r['path'] for r in x_input if digest(safe(LAB / 'X/project', r['path'])) != r['sha256']]
assert not x_changes, x_changes
x_db = LAB / 'X/project/runtime/baseline.sqlite3'
assert digest(x_db) == '147e48aef586d242026b15dea4e497a4fc50337713f65a0df7e18dea39961886'
helper = LAB / 'baseline/runtime/lab_runtime.py'
assert digest(helper) == '4d5aa2feccbbc4e131f0ed8ee2c3071c762373939fe21e1d893a1e2ed9c16551'
assert digest(helper) == digest(LAB / 'X/project/tools/lab_runtime.py')
assert git('rev-parse', 'HEAD') == BASELINE
assert not git('diff', '--cached', '--name-only')
assert not git('diff', '--name-only', '--', 'backend', 'frontend', 'tools', 'pyproject.toml', 'uv.lock', 'AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md')

ports = []
for port in [8041, 5041, 5141]:
    with socket.socket() as sock:
        ports.append({'port': port, 'listening': sock.connect_ex(('127.0.0.1', port)) == 0})
assert not any(p['listening'] for p in ports), ports

patterns = {
    'private_key': r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}',
    'auth_header': r'(?i)authorization\s*[:=]\s*[\x22\x27]?(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{12,}',
    'smtp_literal': r'(?im)(?:smtp_password|smtp_authorization_code|smtp_auth_code)\s*[:=]\s*[\x22\x27][^\x22\x27\r\n]{12,}[\x22\x27]',
}
findings = []
for row in manifest:
    rel = row['path']
    assert not rel.startswith(('runtime/', '.venv/', 'frontend/node_modules/', '.git/'))
    data = (Y / rel).read_text(encoding='utf-8', errors='replace')
    for kind, pattern in patterns.items():
        if re.search(pattern, data):
            findings.append({'path': rel, 'kind': kind})
assert not findings, findings

paths = [r['path'] for r in manifest] + ['delivery/SHA256SUMS.csv', 'delivery/SHA256SUMS.csv.sha256']
archived = []
external_only = []
for rel in paths:
    original = safe(Y, rel)
    target = OUT / 'project' / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(original, target)
    assert digest(original) == digest(target)
    if rel.startswith('frontend/dist/'):
        external_only.append(rel)
    else:
        dest = ARCHIVE / 'project' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(target, dest)
        assert digest(dest) == digest(target)
        archived.append(rel)
for root in [OUT, ARCHIVE]:
    before = root / 'before/tools/lab_runtime.py'
    before.parent.mkdir(parents=True)
    shutil.copyfile(helper, before)

frozen_manifest = [{'path': rel, 'bytes': (OUT / 'project' / rel).stat().st_size, 'sha256': digest(OUT / 'project' / rel)} for rel in sorted(paths)]
for row in frozen_manifest:
    assert digest(Y / row['path']) == row['sha256'], 'Y changed while freezing'
log = (Y / 'delivery/commands.log').read_text(encoding='utf-8-sig')
observed = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
report = {
    'observed_at': observed, 'action': 'mechanical-first-delivery-freeze',
    'condition': 'Y', 'story': '2.1', 'baseline_commit': BASELINE,
    'original_project': str(Y), 'frozen_snapshot': str(OUT), 'main_archive': str(ARCHIVE),
    'submitted_manifest_file_count': len(manifest), 'submitted_hashes_verified': True,
    'manifest_sidecar_verified': True, 'frozen_project_file_count': len(paths),
    'main_archived_project_file_count': len(archived), 'external_only_build_artifacts': external_only,
    'source_file_count': len(source), 'baseline_modified_count': sum(digest(Y/r['path']) != r['sha256'] for r in baseline),
    'changed_file_count': len(change_rows), 'baseline_source_set_coverage_verified': True,
    'runtime_databases_credentials_inboxes_copied': False,
    'privacy_scan': {'patterns': list(patterns), 'findings': findings, 'not_a_proof_of_absence': True},
    'original_runtime_helper_sha256': digest(helper),
    'X_prepared_input_file_count': len(x_input), 'X_changed_files': x_changes,
    'X_common_baseline_file_count': len(baseline), 'X_initial_database_sha256': digest(x_db),
    'ports': ports, 'main_product_and_rules_unchanged': True, 'git_index_empty': True,
    'development_started_at': '2026-11-29T16:51:48+08:00',
    'developer_final_verification_observed_at': '2026-11-29T17:15:22.806299+08:00',
    'exact_delivery_message_at': None, 'development_chat_id': None,
    'personal_active_minutes': None, 'personal_wait_minutes': None,
    'developer_reported_backend': {'passed': 488, 'deselected': 1, 'git_checkout_module_ignored': True},
    'developer_reported_frontend': {'passed': 231, 'production_build': 'passed'},
    'graphical_browser_interaction': 'not_executed', 'development_mode_dual_process_check': 'not_executed',
    'independent_review_performed': False, 'first_review_pass': None,
    'PC_violation_count': None, 'ADR_conflict_count': None, 'human_acceptance': None,
    'post_done_rework_story_count': None, 'accepted_points': 58,
    'full_chat_and_tool_export_available': False,
    'read_audit': {
        'scope': 'developer SESSION and commands.log only; not a complete independent client tool-call audit',
        'log_boundary_token_counts': {token: len(re.findall(re.escape(token), log, re.I)) for token in ['软件工程项目', 'run-01\\X', 'run-01/X', 'coordinator', 'git show', 'git clone', 'AGENTS.md', '_bmad-output', 'config.user.toml']},
        'strong_filesystem_isolation': False,
        'unlogged_or_implicit_reads_cannot_be_excluded': True,
    },
    'copy_is_not_OS_immutable': True, 'tests_rerun_by_coordinator': False,
    'X_development_authorized': False,
}
note = f'''# Y首次交付封存

封存核验观测：{observed}。本次只核验和复制，不开展独立评审，不作人工接受。

原始交付清单156项及旁侧清单摘要通过，封存项目158项；主项目归档155项，三个生产构建文件只保留于外部封存目录，摘要仍在原始清单。共同基线111项中修改14项，原运行辅助器修改1项，新增12项；原辅助器另存before/。源码、测试、完整原交付日志/差异/需求/澄清/失败修复记录均保留原字节。

外部封存：{OUT}

主项目归档：{ARCHIVE}

未复制运行数据库、备份、配置、登录材料、收件箱、依赖安装目录或浏览器资料。runtime-files.csv仅是原开发者清单，不能据此取得私有内容。静态秘密模式扫描无候选项，不声称扫描能够证明绝无敏感信息。

488后端通过/1项排除、231前端通过、构建及HTTP/重启等是开发自检结果，有原日志；协调侧未重跑。图形浏览器交互、development双进程检查仍未执行。首评通过/PC违反/ADR冲突/人工接受/返工数据全部留空，累计58点不变。

开发记录开始于16:51:48 +08:00，原最终校验观测17:15:22.806299 +08:00；准确交付消息时刻、聊天ID、个人有效投入和等待缺测留空。不把墙钟差视为人工工时。开发中名称大小写澄清保留原问答，其选择与批准的精确判重口径一致。

X全部准备输入摘要、111份共同源码、共同运行辅助器和初始虚构库未变，8041/5041/5141无监听。主项目产品、规则、原始契约和Git索引未变。本次不提交推送。

读取审计目前仅覆盖开发者自记commands.log/SESSION，未取得完整聊天及客户端工具导出；没有发现所查越界路径标记，不能据此断言从未越界。保留Y原聊天及本地运行环境，暂勿发送补做、修复或评审指令。封存是副本+摘要约定，不是操作系统不可写保护。

下一步仅X开工预检；X首交付也封存之后，才分别开启两个全标准首评。不要向X传递本目录或Y任何新增材料。
'''
for root in [OUT, ARCHIVE]:
    (root / 'freeze-manifest.json').write_text(json.dumps(frozen_manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'freeze-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root / 'README.md').write_text(note, encoding='utf-8')
    (root / 'freeze-manifest.json.sha256').write_text(digest(root / 'freeze-manifest.json')+'  freeze-manifest.json\n', encoding='utf-8')
print(json.dumps({'observed_at': observed, 'frozen_project_files': len(paths), 'archived_project_files': len(archived), 'source_files': len(source), 'X_input_verified': len(x_input), 'snapshot': str(OUT), 'archive': str(ARCHIVE), 'manifest_sha256': digest(OUT / 'freeze-manifest.json')}, ensure_ascii=False, indent=2))
