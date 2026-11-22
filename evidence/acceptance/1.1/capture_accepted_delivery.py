"""1.1接受后封存及只读核对；不暂存/提交/推送，不改应用或个人配置。"""

from datetime import datetime, timedelta, timezone
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[3]
BASELINE = '8c3177de7754025502783871d8eae2a6eae4944c'
ACCEPTANCE = 'evidence/acceptance/1.1/'
DELIVERY = 'evidence/reviews/1.1/accepted-delivery/'
EXACT = {'README.md', 'decision-log.md', 'pyproject.toml', 'uv.lock', 'config.example.toml', '.env.example',
         'evidence/metrics.csv', 'evidence/issues.csv', 'evidence/work-sessions.csv', 'evidence/worklog.csv'}
PREFIXES = ('backend/', 'frontend/', 'scripts/', '_bmad-output/implementation-artifacts/',
            'evidence/acceptance/1.1/', 'evidence/reviews/1.1/')
OUTPUTS = {DELIVERY + name for name in ('complete.patch', 'manifest.json', 'files.txt', 'review-input.zip', 'git-full.patch')}
OUTPUTS |= {ACCEPTANCE + name for name in ('commit-paths.txt', 'accepted-delivery-manifest.json', 'accepted-delivery-checks.json')}
SELF_METADATA = {ACCEPTANCE + 'accepted-delivery-manifest.json', ACCEPTANCE + 'accepted-delivery-checks.json'}


def utc8():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*arguments):
    result = subprocess.run(['git', '-c', 'core.quotepath=false', *arguments], cwd=ROOT, capture_output=True)
    if result.returncode:
        raise RuntimeError('只读Git命令未完成：' + arguments[0])
    return result.stdout


def allowed(name):
    return name in EXACT or name.startswith(PREFIXES)


def pending():
    changed = git('diff', '--name-only', '-z', BASELINE).decode('utf-8').split('\0')
    untracked = git('ls-files', '--others', '--exclude-standard', '-z').decode('utf-8').split('\0')
    return (set(changed) | set(untracked)) - {''}, set(untracked) - {''}


def write_json(name, value):
    with (ROOT / name).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def main():
    assert git('rev-parse', 'HEAD').decode().strip() == BASELINE
    assert not git('diff', '--cached', '--name-only').strip()
    assert not any((ROOT / name).exists() for name in OUTPUTS), '本轮派生文件已存在，拒绝覆盖'
    decision = json.loads((ROOT / (ACCEPTANCE + 'acceptance-decision.json')).read_text(encoding='utf-8'))
    assert decision['user_reply'] == '接受'
    assert digest((ROOT / decision['reviewed_summary']).read_bytes()) == decision['reviewed_summary_sha256']
    all_paths, _ = pending()
    selected = {name for name in all_paths if allowed(name)}
    excluded = all_paths - selected
    paths = sorted(selected | OUTPUTS)
    for name in selected:
        path = ROOT / name
        assert path.resolve().is_relative_to(ROOT.resolve()) and path.is_file()
        assert not {'.analysis', 'instance', 'node_modules', '.venv', 'dist', '__pycache__'}.intersection(path.relative_to(ROOT).parts)
        assert path.suffix.lower() not in {'.db', '.sqlite', '.sqlite3', '.bak', '.pyc'}
    (ROOT / (ACCEPTANCE + 'commit-paths.txt')).write_text('\n'.join(paths) + '\n', encoding='utf-8')

    # 只在内存读取本机已配置秘密以比对泄露，不输出、序列化或归档任何值。
    needles = []
    config_path = ROOT / 'instance/config.toml'
    if config_path.exists():
        config = tomllib.loads(config_path.read_text(encoding='utf-8'))
        for key in ('SECRET_KEY', 'OTP_HMAC_KEY', 'SMTP_APP_PASSWORD', 'SMTP_USERNAME', 'SMTP_FROM'):
            value = config.get(key)
            if isinstance(value, str) and len(value) >= 8:
                needles.append(value.encode('utf-8'))
    test_state_path = ROOT / '.analysis/s11-manual-20261123T0109/state.json'
    state = json.loads(test_state_path.read_text(encoding='utf-8')) if test_state_path.exists() else None
    if state:
        assert state['audit']['mode'] == 'test' and state['audit']['real_smtp_attempts'] == 0
        for mail in state['audit']['mock_mail']:
            if mail['recipient'].lower().endswith('@qq.com'):
                needles.append(mail['recipient'].encode('utf-8'))
    needles = set(needles)
    seen = set()
    hits = []

    def scan(name, raw, depth=0):
        fingerprint = digest(raw)
        if fingerprint in seen:
            return
        seen.add(fingerprint)
        if any(needle in raw for needle in needles):
            hits.append(name)  # 只留位置，不留命中值/附近文本。
        if zipfile.is_zipfile(io.BytesIO(raw)):
            assert depth < 8, '封存嵌套深度超出检查范围'
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                for info in archive.infolist():
                    if not info.is_dir():
                        scan(name + '!' + info.filename, archive.read(info), depth + 1)

    for name in sorted(selected):
        scan(name, (ROOT / name).read_bytes())
    assert not hits, '候选中发现本机秘密或个人地址，仅按脱敏位置处理，不得交付'

    # 原捕获规则只嵌入源码/原始证据，旧派生封存仍在最终Git清单中。
    process = subprocess.run([sys.executable, str(ROOT / 'scripts/capture_registration_review.py'), '--output', str(ROOT / DELIVERY)],
                             cwd=ROOT, capture_output=True)
    assert process.returncode == 0, '源码封存命令失败，已有文件不得覆盖'
    source_capture = json.loads(process.stdout.decode('utf-8'))
    current, untracked = pending()
    actual = {name for name in current if allowed(name)}
    expected_so_far = set(paths) - {DELIVERY + 'git-full.patch'} - SELF_METADATA
    assert actual == expected_so_far, '候选列表在封存期间出现未预期变化'

    # 包含所有旧派生封存和本轮源码快照；只排除当前差异自身与最终元数据。
    patch_names = sorted(set(paths) - {DELIVERY + 'git-full.patch'} - SELF_METADATA)
    tracked = [name for name in patch_names if name not in untracked]
    patch = bytearray(git('diff', '--binary', BASELINE, '--', *tracked))
    for name in patch_names:
        if name in untracked:
            diff = subprocess.run(['git', '-c', 'core.quotepath=false', 'diff', '--no-index', '--binary', '--', '/dev/null', name],
                                  cwd=ROOT, capture_output=True)
            assert diff.returncode in (0, 1), '新增文件差异生成失败'
            patch.extend(diff.stdout)
    with (ROOT / (DELIVERY + 'git-full.patch')).open('xb') as stream:
        stream.write(patch)

    reference = json.loads((ROOT / 'evidence/reviews/1.1/fix-001/delivery/manifest.json').read_text(encoding='utf-8'))
    product = {name: value for name, value in reference['files'].items()
               if name.startswith(('backend/', 'frontend/', 'scripts/')) or name in {'pyproject.toml', 'uv.lock'}}
    assert all(digest((ROOT / name).read_bytes()) == value for name, value in product.items())
    assert not [name for name in actual if (name.startswith(('backend/', 'frontend/', 'scripts/')) or name in {'pyproject.toml', 'uv.lock'}) and name not in product]
    protected = ['AGENTS.md', '_bmad-output/project-context.md', '.gitattributes', 'backend/migrations/0001_schema_metadata.sql',
                 '_bmad-output/planning-artifacts/epics.md', '_bmad-output/implementation-artifacts/sprint-plan-v1-baseline.md']
    assert all(git('show', BASELINE + ':' + name) == (ROOT / name).read_bytes() for name in protected)
    history = {}
    for round_id in ('round-01', 'round-02'):
        folder = ROOT / 'evidence/reviews/1.1' / round_id
        manifest = json.loads((folder / 'output-manifest.json').read_text(encoding='utf-8'))
        assert all(digest((folder / name).read_bytes()) == entry['sha256'] for name, entry in manifest['files'].items())
        history[round_id] = len(manifest['files'])
    fix_inputs = {name: value for name, value in reference['files'].items() if name.startswith('evidence/reviews/1.1/fix-001/')}
    assert all(digest((ROOT / name).read_bytes()) == value for name, value in fix_inputs.items())
    assert all(digest((ROOT / name).read_bytes()) == reference['excluded_unrelated'][name] for name in excluded if name in reference['excluded_unrelated'])
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    stories = re.findall(r'^  (\d+-\d+-[^:]+): (\S+)$', status, re.M)
    assert len(stories) == 20 and sum(value == 'done' for _, value in stories) == 1
    assert dict(stories)['1-1-通过邮箱验证注册本人系统账号'] == 'done' and sum(value == 'backlog' for _, value in stories) == 19
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-1-1-email-registration.md').read_text(encoding='utf-8')
    assert '\nstatus: done\n' in spec and decision['accepted_at'] in spec
    with (ROOT / 'evidence/metrics.csv').open(encoding='utf-8', newline='') as stream:
        metric = next(row for row in csv.DictReader(stream) if row['story_id'] == '1.1')
    assert metric['accepted_at'] == decision['accepted_at'] and metric['session_count'] == '2' and metric['first_review_result'] == '需修改'
    assert not metric['active_minutes'] and not metric['external_wait_minutes'] and not metric['post_done_rework']
    whitespace = subprocess.run(['git', 'diff', '--check'], cwd=ROOT, capture_output=True)
    assert whitespace.returncode == 0
    reverse = subprocess.run(['git', 'apply', '--check', '--reverse', '--binary', str(ROOT / (DELIVERY + 'git-full.patch'))], cwd=ROOT, capture_output=True)
    # 只--check，不执行apply或改索引；保留实际失败诊断而不伪称成功。
    if reverse.returncode:
        write_json(ACCEPTANCE + 'accepted-patch-check-failure.json', {'recorded_at': utc8(), 'exit_code': reverse.returncode,
                   'stderr': reverse.stderr.decode('utf-8', errors='replace'), 'command': 'git apply --check --reverse --binary',
                   'mutation': False})
        raise RuntimeError('完整差异反向只读校验失败；证据已保留')
    for name in patch_names + [DELIVERY + 'git-full.patch']:
        scan(name, (ROOT / name).read_bytes())
    assert not hits
    payload = {name: {'sha256': digest((ROOT / name).read_bytes()), 'bytes': (ROOT / name).stat().st_size}
               for name in paths if name not in SELF_METADATA}
    write_json(ACCEPTANCE + 'accepted-delivery-manifest.json', {
        'recorded_at': utc8(), 'accepted_at': decision['accepted_at'], 'baseline_commit': BASELINE, 'current_head': BASELINE,
        'thread_id': os.environ.get('CODEX_THREAD_ID'), 'commit_path_count': len(paths), 'files': payload,
        'self_exclusions': sorted(SELF_METADATA), 'source_capture': source_capture,
        'complete_git_patch': DELIVERY + 'git-full.patch', 'complete_git_patch_input_count': len(patch_names),
        'complete_git_patch_excludes_self_and_final_metadata': sorted({DELIVERY + 'git-full.patch'} | SELF_METADATA),
        'note': '最终manifest不自哈希且不反向纳入校验文件；checks单向引用本manifest指纹。全部派生物仍在commit-paths清单。旧封存均保留。'})
    docs = ['README.md', 'decision-log.md', '_bmad-output/implementation-artifacts/spec-1-1-email-registration.md',
            '_bmad-output/implementation-artifacts/sprint-plan.md', '_bmad-output/implementation-artifacts/preparation-tasks.md',
            ACCEPTANCE + 'manual-acceptance.md', ACCEPTANCE + 'manual-remaining-plan.md', ACCEPTANCE + 'real-mail-summary.md',
            ACCEPTANCE + 'closeout.md', ACCEPTANCE + 'git-delivery.md', 'evidence/reviews/1.1/handoff.md',
            'evidence/reviews/1.1/review-history-summary.md']
    broken = []
    for name in docs:
        for link in re.findall(r'\]\(([^)]+)\)', (ROOT / name).read_text(encoding='utf-8')):
            link = link.split('#', 1)[0]
            if not link or '://' in link:
                continue
            target = (ROOT / name).parent / link
            if str(target.resolve()) == str((ROOT / (ACCEPTANCE + 'accepted-delivery-checks.json')).resolve()):
                continue  # 本次唯一尚待写出的自校验输出。
            if not target.exists():
                broken.append({'source': name, 'target': link})
    assert not broken
    write_json(ACCEPTANCE + 'accepted-delivery-checks.json', {
        'recorded_at': utc8(), 'baseline_commit': BASELINE, 'accepted_at': decision['accepted_at'], 'story_status': 'done',
        'accepted_points': 13, 'other_story_backlog_count': 19, 'epic_1_status': 'in-progress', 'frozen': ['1.7', '2.1'],
        'first_review_result': '需修改', 'S11_REVIEW_001': 'closed after round-02 passed', 'distinct_story_sessions': 2,
        'compared_product_inputs_unchanged': len(product), 'extra_product_changes': [], 'protected_paths_unchanged': protected,
        'review_output_files_unchanged': history, 'fix_source_evidence_files_unchanged': len(fix_inputs),
        'commit_path_count': len(paths), 'excluded_unrelated_unchanged': sorted(excluded), 'staged_paths': [],
        'native_git_diff_check_exit': whitespace.returncode, 'full_patch_reverse_check_exit': reverse.returncode,
        'patch_check_method': 'git apply --check --reverse --binary：只读核对当前内容与差异相符，未执行apply/暂存',
        'secret_check': {'configured_secrets_and_private_addresses_compared_only_in_local_memory': True,
                         'unique_blobs_checked_including_nested_archives': len(seen), 'hits': [],
                         'no_secret_values_or_config_copied_to_output': True},
        'local_link_files_checked': docs, 'broken_links': [],
        'delivery_manifest_sha256': digest((ROOT / (ACCEPTANCE + 'accepted-delivery-manifest.json')).read_bytes()),
        'summary_presented_before_acceptance_sha256': decision['reviewed_summary_sha256'],
        'manual_test_audit': {'real_smtp_attempts': state['audit']['real_smtp_attempts'],
                             'temporary_accounts': state['audit']['account_count'], 'test_clock_offset_ms': state['options']['offset_ms']} if state else None,
        'personal_minutes': None, 'post_done_rework_observation': None,
        'note': '仅文档/交付收口，未重复已通过的150/22产品测试；未触碰真实库或改本机配置；不执行Git写操作或下一故事。'})
    final, _ = pending()
    assert {name for name in final if allowed(name)} == set(paths)
    assert all((ROOT / name).is_file() for name in paths)
    assert all(digest((ROOT / name).read_bytes()) == entry['sha256'] for name, entry in payload.items())
    assert not git('diff', '--cached', '--name-only').strip()
    print(json.dumps({'commit_files': len(paths), 'source_input_files': source_capture['input_files'],
                      'git_patch_input_files': len(patch_names), 'git_patch_bytes': len(patch), 'git_patch_sha256': digest(patch),
                      'review_history_unchanged': history, 'secret_hits': 0, 'reverse_check_exit': reverse.returncode,
                      'accepted_at': decision['accepted_at'], 'status': 'done', 'staged_files': 0}, ensure_ascii=False))


if __name__ == '__main__':
    main()
