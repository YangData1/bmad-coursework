"""Seal a new exact delivery list; no staging, object writes, commits or services."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import ast
import collections
import json
import re
import runpy
import subprocess

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
PREFIX = BASE.relative_to(ROOT).as_posix() + '/'
V = runpy.run_path(str(BASE / 'verify-git-delivery.py'))
git, load, sha, oid, paths, excluded = [V[k] for k in ['git', 'load', 'sha', 'oid', 'paths', 'excluded']]


def save(name, value):
    (BASE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def entry(name):
    raw = (ROOT / name).read_bytes()
    return {'path': name, 'size': len(raw), 'sha256': sha(raw), 'git_blob_oid': oid(raw)}


def main():
    assert not (BASE / 'git-delivery-manifest.json').exists(), '封存不覆盖；变更另出批次'
    base = load(BASE / 'baseline.json')
    assert git('rev-parse', 'HEAD').decode().strip() == base['head'] == V['BASELINE']
    assert git('branch', '--show-current').decode().strip() == 'main'
    assert not git('diff', '--cached', '--name-only')
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    index = index if index.is_absolute() else ROOT / index
    assert sha(index.read_bytes()) == base['index_sha256']
    for n, h in base['existing_changed_files'].items():
        assert sha((ROOT / n).read_bytes()) == h, '本批意外改动已有文件：' + n
    exclusions = load(ROOT / 'evidence/acceptance/3.3/git-delivery-audit.json')['existing_local_exclusions']
    assert len(exclusions) == 17
    untracked = paths(git('ls-files', '--others', '--exclude-standard', '-z'))
    assert {n for n in untracked if excluded(n)} == set(exclusions)
    for n, h in exclusions.items():
        assert sha((ROOT / n).read_bytes()) == h, n
    settlement_base = load(ROOT / 'evidence/experiment-a/run-01/settlement-2026-12-06/baseline.json')
    protected = settlement_base['protected']
    assert len(protected) == 4208
    assert all(sha((ROOT / n).read_bytes()) == h for n, h in protected.items())
    settlement_manifest_path = ROOT / 'evidence/experiment-a/run-01/settlement-2026-12-06/manifest.json'
    for e in load(settlement_manifest_path)['files']:
        assert sha((ROOT / e['path']).read_bytes()) == e['sha256'], e['path']
    settlement = load(ROOT / 'evidence/experiment-a/run-01/settlement-2026-12-06/results.json')
    assert settlement['common_actual_cutoff'] == '2026-12-06T17:05:02+08:00'
    assert settlement['status'] == 'settled-with-missing-measurements'
    assert all(v['post_done_rework_story_count'] is None for v in settlement['conditions'].values())
    original = load(ROOT / 'evidence/system-verification/2026-12-05-02/candidate-source-manifest.json')
    sources = {e['path']: e for e in original['files'] if not e['path'].startswith('frontend/dist/')}
    assert len(sources) == 319
    review = load(ROOT / 'evidence/reviews/course-demo/round-02/reviewed-delivery-manifest.json')
    reviewed = {e['path']: e for e in review['files']}
    for n in review['source_files']:
        sources[n] = reviewed[n]
    source_entries = [entry(n) for n in sorted(sources)]
    assert all(e['sha256'] == sources[e['path']]['sha256'] for e in source_entries)
    assert len(source_entries) == 322
    builds = [entry(n) for n in sorted(review['build_files'])]
    assert len(builds) == 4
    for n, h in (review['build_inputs'] | review['build_files']).items():
        assert sha((ROOT / n).read_bytes()) == h, n
    findings = load(ROOT / 'evidence/reviews/course-demo/round-02/findings.json')
    assert all(x['current_status'] == 'closed/verified' for x in findings['issues'])
    assert not findings['new_required_fixes']
    # Verify frozen extracts against their original selected visible messages without printing content.
    provenance = []
    folder = ROOT / 'evidence/course-delivery-audit/2026-12-05/conversation-evidence'
    for n in ['prd', 'ux', 'architecture', 'stories']:
        obj = load(folder / (n + '.json'))
        raw = Path(obj['source_path_local_only']).read_bytes()
        assert sha(raw) == obj['source_sha256_at_extraction']
        lines = raw.splitlines(keepends=True)
        for msg in obj['messages']:
            line = lines[msg['line'] - 1]
            assert sha(line) == msg['raw_line_sha256_including_newline']
            item = json.loads(line)
            p = item['payload']
            assert item['type'] == 'response_item' and p['type'] == 'message'
            assert p['role'] in ['user', 'assistant'] and p.get('channel') in [None, 'final', 'commentary']
            assert msg['text'] == '\n'.join(c['text'] for c in p['content'])
        provenance.append({'source': n, 'visible_messages': len(obj['messages']), 'matched': True})
    assert sum(x['visible_messages'] for x in provenance) == 19
    generated = {PREFIX + n for n in ['commit-paths.txt', 'git-delivery-manifest.json',
                                     'git-delivery-audit.json', 'git-delivery-whitespace.json']}
    listed = sorted(V['delta']() | generated)
    allowed_single = {'README.md', 'retrospective.md', 'decision-log.md', 'evidence/metrics.csv',
        'frontend/package.json', 'backend/tests/test_course_demo.py', 'scripts/course_demo.py',
        'scripts/build_frontend.mjs', 'docs/course-demo.md',
        '_bmad-output/implementation-artifacts/spec-portable-course-demo.md',
        '_bmad-output/implementation-artifacts/sprint-plan.md',
        '_bmad-output/implementation-artifacts/sprint-status.yaml'}
    for i in [1, 2, 3]:
        allowed_single |= {f'_bmad-output/implementation-artifacts/epic-{i}-context.md',
                           f'_bmad-output/implementation-artifacts/epic-{i}-retro-2026-12-05.md'}
    allowed_prefix = ['evidence/course-delivery-audit/2026-12-05/', 'evidence/course-reproduction/',
                      'evidence/reviews/course-demo/', 'evidence/sprints/sprint-2/',
                      'evidence/recording-preparation/', 'evidence/delivery/course-closeout-2026-12-06/',
                      'evidence/experiment-a/run-01/settlement-2026-12-06/', PREFIX]
    allowed_single.add('evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md')
    for n in listed:
        assert n in allowed_single or any(n.startswith(p) for p in allowed_prefix), n
        assert not excluded(n)
        p = ROOT / n
        assert not Path(n).is_absolute() and '..' not in Path(n).parts and not p.is_symlink(), n
        assert p.resolve().is_relative_to(ROOT), n
        assert not any(x in Path(n).parts for x in ['instance', '.venv', 'node_modules', 'dist', '__pycache__', '.analysis', 'cache']), n
        assert p.suffix.lower() not in ['.db', '.sqlite', '.sqlite3', '.pyc', '.jsonl', '.env', '.zip', '.mp4', '.mp3', '.wav'], n
    tracked = paths(git('diff', '--name-only', '-z', V['BASELINE']))
    assert len(tracked) == 10, tracked
    # Patterns inspect text only, without reading private configuration or printing matched values.
    patterns = {'private_key': r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
                'api_token': r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}',
                'password_hash': r'scrypt:\d+:\d+:\d+\$[A-Za-z0-9]+\$[a-f0-9]{64,}',
                'secret_assignment': r'''(?im)^\s*["']?(?:SMTP_PASSWORD|SMTP_AUTH_CODE|SMTP_PASS|SECRET_KEY|OTP_HMAC_KEY)["']?\s*[:=]\s*["']([A-Za-z0-9_\-+/=]{24,})["']'''}
    scan_hits = []
    for n in listed:
        if n in generated:
            continue
        try:
            text = (ROOT / n).read_text(encoding='utf-8-sig')
        except UnicodeError:
            continue
        for kind, pattern in patterns.items():
            for m in re.finditer(pattern, text):
                scan_hits.append({'path': n, 'kind': kind, 'line': text.count('\n', 0, m.start()) + 1})
    assert not scan_hits, scan_hits
    whitespace = []
    for n in listed:
        if n in generated:
            continue
        args = ['diff', '--check', V['BASELINE'], '--', n] if n in tracked else [
            'diff', '--no-index', '--check', '--', 'NUL', n]
        p = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                            '-c', 'core.autocrlf=false', *args], cwd=ROOT, capture_output=True)
        assert p.returncode in [0, 1, 2, 3], (n, p.returncode)
        if p.stdout or p.stderr:
            # Git may print the full historic line below each diagnosis. Store exact location/type,
            # avoiding another multi-megabyte copy of those already-delivered originals.
            locations = [line for line in p.stdout.decode('utf-8', 'replace').splitlines() if not line.startswith('+')]
            whitespace.append({'path': n, 'exit_code': p.returncode,
                               'locations_and_types': locations,
                               'stderr': p.stderr.decode('utf-8', 'replace')})
    save('git-delivery-whitespace.json', {
        'scope': '每文件单次autocrlf=false；已跟踪相对HEAD，其余相对NUL',
        'source_lines_omitted': '只存Git准确路径/行号/类型，不重复存完整原行；原文件保持',
        'diagnostics': whitespace})
    current_paths = ['README.md', 'decision-log.md', 'evidence/metrics.csv', 'frontend/package.json',
                     'scripts/course_demo.py', 'scripts/build_frontend.mjs', 'backend/tests/test_course_demo.py',
                     'docs/course-demo.md', '_bmad-output/implementation-artifacts/sprint-status.yaml']
    p = subprocess.run(['git', '--no-optional-locks', '-c', 'core.autocrlf=false',
                        '-c', 'core.whitespace=cr-at-eol', 'diff', '--check', V['BASELINE'], '--',
                        *current_paths], cwd=ROOT, capture_output=True)
    assert p.returncode == 0, p.stdout.decode('utf-8', 'replace')
    for n in [PREFIX + 'prepare-delivery.py', PREFIX + 'verify-git-delivery.py']:
        ast.parse((ROOT / n).read_text(encoding='utf-8-sig'))
    remote = git('ls-remote', '--exit-code', 'origin', 'refs/heads/main').decode().split()[0]
    assert remote == V['BASELINE']
    probes = [n for n in listed if n not in generated]
    request = ('\n'.join(probes) + '\n').encode('utf-8')
    false_oids = git('-c', 'core.safecrlf=true', 'hash-object', '--stdin-paths', data=request).decode().splitlines()
    raw_oids = [oid((ROOT / n).read_bytes()) for n in probes]
    assert false_oids == raw_oids
    # A separate process omits the override to inspect the existing default only; never writes objects.
    default_proc = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                                   'hash-object', '--stdin-paths'], cwd=ROOT, input=request, capture_output=True)
    assert default_proc.returncode == 0
    default_oids = default_proc.stdout.decode().splitlines()
    assert len(default_oids) == len(probes)
    conversions = [n for n, a, b in zip(probes, default_oids, raw_oids) if a != b]
    (BASE / 'commit-paths.txt').write_text('\n'.join(listed) + '\n', encoding='utf-8', newline='\n')
    save('git-delivery-audit.json', {
        'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
        'baseline': V['BASELINE'], 'branch': 'main', 'remote_main_readonly_checked': remote,
        'delivery_files': len(listed), 'tracked_modifications': sorted(tracked),
        'additions': len(listed) - len(tracked), 'protected_history_files_checked': len(protected),
        'protected_history_changes': [], 'current_sources_checked': len(source_entries),
        'reviewed_course_tool_sources': len(review['source_files']), 'local_builds_checked': len(builds),
        'build_inputs_matched': len(review['build_inputs']), 'accepted_stories': 20, 'accepted_points': 162,
        'RCD_01_RCD_02': 'closed/verified', 'key_conversation_provenance': provenance,
        'existing_local_exclusions_checked': len(exclusions), 'secret_text_scan_hits': scan_hits,
        'secret_scan_limitation': '高置信模式/路径检查，非人工逐图片检查或绝无敏感信息保证',
        'raw_clean_probe_files': len(probes), 'autocrlf_false_changed': 0,
        'default_clean_changed_count': len(conversions), 'default_clean_changed_paths': conversions,
        'historical_whitespace_files': len(whitespace),
        'historical_whitespace_diagnostics': sum(len(x['locations_and_types']) for x in whitespace),
        'current_entry_whitespace_check_with_cr_at_eol': True,
        'index_sha256_before': base['index_sha256'], 'index_sha256_after': sha(index.read_bytes()),
        'head_unchanged': True, 'index_unchanged': sha(index.read_bytes()) == base['index_sha256'],
        'stage_commit_push': False, 'git_objects_written': False,
        'index_and_commit_modes_actually_executed': False, 'product_tests_rerun': False,
        'services_started': False, 'real_mail_sent': False,
        'experiment_actual_common_cutoff': settlement['common_actual_cutoff'],
        'experiment_settled': True, 'experiment_missing_rework_not_zero': True,
        'video_audio_generated': False, 'subtitle_actual_timing_verified': False,
        'O26': 'open/root-cause-unknown', 'D22': 'closed/verified', 'course_all_complete': False,
        'scope_groups': dict(collections.Counter('/'.join(n.split('/')[:3]) for n in listed)),
        'self_reference_policy': 'manifest排除自身摘要，清单包含自身；最终消息固定manifest SHA-256',
        'PowerShell_syntax_check': 'prepare前另以Parser.ParseInput读取指南代码块，不执行命令，结果见preflight记录'})
    entries = [entry(n) for n in listed if n != PREFIX + 'git-delivery-manifest.json']
    save('git-delivery-manifest.json', {
        'baseline': V['BASELINE'], 'branch': 'main', 'self_path': PREFIX + 'git-delivery-manifest.json',
        'delivery_file_count': len(listed), 'total_bytes_excluding_manifest': sum(x['size'] for x in entries),
        'files': entries, 'source_files': source_entries, 'local_build_files': builds,
        'protected_history': protected, 'existing_local_exclusions': exclusions,
        'initial_index_sha256': base['index_sha256'], 'video_not_included': True,
        'self_hash_excluded': True})
    assert V['delta']() == set(listed)
    V['simulate'](listed)
    assert sha(index.read_bytes()) == base['index_sha256']
    print(json.dumps({'files': len(listed), 'tracked': len(tracked),
          'total_bytes': sum((ROOT / n).stat().st_size for n in listed),
          'manifest_sha256': sha((BASE / 'git-delivery-manifest.json').read_bytes()),
          'default_clean_changed': len(conversions), 'historical_whitespace_files': len(whitespace),
          'historical_whitespace_diagnostics': sum(len(x['locations_and_types']) for x in whitespace)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
