"""Document delivery audit only: no staging, Git object writes, tests or services."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import argparse
import collections
import hashlib
import json
import re
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
PREFIX = OUT.relative_to(ROOT).as_posix() + '/'


def git(*args, data=None):
    p = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                        *args], cwd=ROOT, input=data, capture_output=True)
    if p.returncode:
        raise RuntimeError(repr(args) + ': ' + p.stderr.decode('utf-8', 'replace'))
    return p.stdout


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n',
                            encoding='utf-8', newline='\n')


def entry(name):
    raw = (ROOT / name).read_bytes()
    return {'path': name, 'size': len(raw), 'sha256': sha(raw), 'git_blob_oid': blob(raw)}


def changed():
    tracked = git('-c', 'core.autocrlf=false', 'diff', '--name-only', '-z').split(b'\0')
    added = git('ls-files', '--others', '--exclude-standard', '-z').split(b'\0')
    return {p.decode('utf-8') for p in tracked + added if p}


def verify():
    m = load(OUT / 'manifest.json')
    baseline = load(OUT / 'baseline.json')
    listed = (OUT / 'commit-paths-CANDIDATE.txt').read_text(encoding='utf-8').splitlines()
    assert listed == sorted(set(listed))
    assert set(listed) == {v['path'] for v in m['files']} | {PREFIX + 'manifest.json'}
    assert changed() - set(baseline['local_exclusions']) == set(listed), '候选范围变化'
    for e in m['files']:
        assert entry(e['path']) == e, '文件指纹变化：' + e['path']
    for p, h in baseline['local_exclusions'].items():
        assert sha((ROOT / p).read_bytes()) == h, '排除原件变化：' + p
    assert git('rev-parse', 'HEAD').decode().strip() == baseline['head']
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    index = index if index.is_absolute() else ROOT / index
    assert sha(index.read_bytes()) == baseline['index_sha256']
    assert not git('diff', '--cached', '--name-only')
    return {'passed': True, 'verified_delivery_files': len(listed),
            'manifest_sha256': sha((OUT / 'manifest.json').read_bytes()),
            'index_unchanged': True, 'experiment_settled': False,
            'meaning': '候选快照一致；非最终封存或课程全部完成'}


def prepare():
    assert not (OUT / 'manifest.json').exists(), '旧manifest不覆盖'
    base = load(OUT / 'baseline.json')
    allowed = set(base['allowed_current_document_updates'])
    for name, h in base['existing_changed_files'].items():
        if name not in allowed:
            assert sha((ROOT / name).read_bytes()) == h, name
    preflight = load(ROOT / 'evidence/recording-preparation/2026-12-05/version-preflight.json')
    protected_changes = [n for n, h in preflight['protected'].items()
                         if sha((ROOT / n).read_bytes()) != h]
    assert set(protected_changes) <= allowed, protected_changes
    review = load(ROOT / 'evidence/reviews/course-demo/round-02/reviewed-delivery-manifest.json')
    review_doc_allow = allowed | {'docs/course-demo.md',
                                '_bmad-output/implementation-artifacts/spec-portable-course-demo.md'}
    reviewed_changes = [e['path'] for e in review['files']
                        if sha((ROOT / e['path']).read_bytes()) != e['sha256']]
    assert set(reviewed_changes) <= review_doc_allow, reviewed_changes
    for name, h in (review['build_inputs'] | review['build_files']).items():
        assert sha((ROOT / name).read_bytes()) == h, name
    candidate = load(ROOT / 'evidence/system-verification/2026-12-05-02/candidate-source-manifest.json')
    source_changes = [e['path'] for e in candidate['files']
                      if sha((ROOT / e['path']).read_bytes()) != e['sha256']]
    assert source_changes == ['frontend/package.json'], source_changes
    for name in review['source_files']:
        e = next(e for e in review['files'] if e['path'] == name)
        assert sha((ROOT / name).read_bytes()) == e['sha256'], name
    findings = load(ROOT / 'evidence/reviews/course-demo/round-02/findings.json')
    assert all(i['current_status'] == 'closed/verified' for i in findings['issues'])
    assert not findings['new_required_fixes']

    provenance = []
    folder = ROOT / 'evidence/course-delivery-audit/2026-12-05/conversation-evidence'
    for name in ['prd', 'ux', 'architecture', 'stories']:
        obj = load(folder / (name + '.json'))
        raw = Path(obj['source_path_local_only']).read_bytes()
        assert sha(raw) == obj['source_sha256_at_extraction'], name
        lines = raw.splitlines(keepends=True)
        for msg in obj['messages']:
            line = lines[msg['line'] - 1]
            assert sha(line) == msg['raw_line_sha256_including_newline']
            original = json.loads(line)
            pay = original['payload']
            assert original['type'] == 'response_item' and pay['type'] == 'message'
            assert pay['role'] in ('user', 'assistant')
            assert pay.get('channel') in (None, 'final', 'commentary')
            assert msg['text'] == '\n'.join(c['text'] for c in pay['content'])
            assert msg['recorded_at_utc'] == original['timestamp']
        provenance.append({'export': name, 'selected_messages': len(obj['messages']),
                           'full_source_hash_and_selected_raw_lines_match': True})
    assert sum(x['selected_messages'] for x in provenance) == 19
    acceptance = load(ROOT / 'evidence/sprints/sprint-2/closeout-preparation/acceptance-and-version.json')
    assert len(acceptance['stories']) == 20
    for s in acceptance['stories']:
        assert s['accepted'] and s['native_status'] == 'done' and s['spec_status'] == 'done'
        assert sha((ROOT / s['decision_path']).read_bytes()) == s['decision_sha256']
        assert sha((ROOT / s['spec_path']).read_bytes()) == s['spec_sha256']
    assert sum(s['points'] for s in acceptance['stories']) == 162
    remote = git('ls-remote', '--exit-code', 'origin', 'refs/heads/main').decode().split()[0]
    assert remote == base['head']
    generated = {PREFIX + x for x in ['audit.json', 'whitespace.json', 'manifest.json',
                                     'commit-paths-CANDIDATE.txt']}
    listed = sorted((changed() - set(base['local_exclusions'])) | generated)
    for name in listed:
        path = ROOT / name
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        assert not path.is_symlink() and path.resolve().is_relative_to(ROOT)
        assert not any(p in Path(name).parts for p in
                       ['instance', 'node_modules', '.venv', '__pycache__', '.analysis', 'dist', 'cache'])
        assert path.suffix.lower() not in {'.sqlite3', '.db', '.sqlite', '.env', '.pyc', '.zip', '.jsonl'}
    patterns = {
        'private_key': r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
        'api_token': r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}',
        'password_hash': r'scrypt:\d+:\d+:\d+\$[A-Za-z0-9]+\$[a-f0-9]{64,}',
        'secret_assignment': r'''(?im)^\s*["']?(?:SMTP_PASSWORD|SMTP_AUTH_CODE|SMTP_PASS|SECRET_KEY|OTP_HMAC_KEY)["']?\s*[:=]\s*["']([A-Za-z0-9_\-+/=]{24,})["']''',
    }
    secret_hits = []
    for name in listed:
        if name in generated:
            continue
        try:
            text = (ROOT / name).read_text(encoding='utf-8-sig')
        except UnicodeError:
            continue
        for kind, pattern in patterns.items():
            for match in re.finditer(pattern, text):
                secret_hits.append({'path': name, 'kind': kind,
                                    'line': text.count('\n', 0, match.start()) + 1})
    assert not secret_hits, secret_hits
    whitespace = []
    tracked = {v.decode('utf-8') for v in git('-c', 'core.autocrlf=false', 'diff', '--name-only', '-z').split(b'\0') if v}
    for name in listed:
        if name in generated:
            continue
        args = ['diff', '--check', 'HEAD', '--', name] if name in tracked else [
            'diff', '--no-index', '--check', '--', 'NUL', name]
        p = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                            '-c', 'core.autocrlf=false', *args], cwd=ROOT, capture_output=True)
        assert p.returncode in (0, 1, 2, 3)
        if p.stdout or p.stderr:
            whitespace.append({'path': name, 'exit_code': p.returncode,
                               'diagnostic': p.stdout.decode('utf-8', 'replace'),
                               'stderr': p.stderr.decode('utf-8', 'replace')})
    save('whitespace.json', {'scope': '单次autocrlf=false；历史原件不修改', 'files': whitespace})
    (OUT / 'commit-paths-CANDIDATE.txt').write_text('\n'.join(listed) + '\n', encoding='utf-8', newline='\n')
    probes = [n for n in listed if n not in generated]
    converted = git('-c', 'core.autocrlf=false', '-c', 'core.safecrlf=true',
                    'hash-object', '--stdin-paths', data=('\n'.join(probes) + '\n').encode()).decode().splitlines()
    assert converted == [blob((ROOT / n).read_bytes()) for n in probes], '暂存过滤改变原字节'
    save('audit.json', {'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
         'scope': '材料/来源/版本/排除项及候选清单核对，不是最终封存',
         'passed': True, 'head': base['head'], 'remote_main_readonly_checked': remote,
         'accepted_stories': 20, 'accepted_points': 162,
         'original_acceptance_and_specs_match': True,
         'review_protection_files_checked': len(preflight['protected']),
         'protected_changes': protected_changes,
         'candidate_sources_and_old_builds_checked': len(candidate['files']),
         'reviewed_source_changes_from_system_candidate': source_changes,
         'course_tool_source_files_checked': len(review['source_files']),
         'build_inputs_matched': len(review['build_inputs']),
         'build_outputs_matched': len(review['build_files']),
         'reviewed_doc_changes_allowed': reviewed_changes,
         'RCD_01_RCD_02': 'closed/verified', 'provenance': provenance,
         'full_conversation_logs_delivered': False, 'missing_historical_reasons_preserved': True,
         'local_exclusions_checked': 17, 'secret_scan_hits': secret_hits,
         'secret_scan_limitation': '高置信模式及路径检查，非逐图片人工审查或无秘密绝对保证',
         'whitespace_files': len(whitespace),
         'whitespace_diagnostic_lines': sum(len(v['diagnostic'].splitlines()) for v in whitespace),
         'raw_clean_probe_files': len(probes), 'raw_clean_changed': 0,
         'stage_commit_push': False, 'git_objects_written': False, 'services_started': False,
         'product_tests_rerun': False, 'experiment_actual_cutoff': None,
         'experiment_settled': False, 'formal_video_recorded': False,
         'O26': 'open/root-cause-unknown', 'D22': 'closed/verified',
         'course_all_complete': False,
         'candidate_groups': dict(collections.Counter('/'.join(n.split('/')[:3]) for n in listed))})
    entries = [entry(n) for n in listed if n != PREFIX + 'manifest.json']
    save('manifest.json', {'baseline': base['head'], 'branch': base['branch'],
         'candidate_only': True, 'files': entries, 'delivery_file_count': len(listed),
         'total_bytes_excluding_self': sum(e['size'] for e in entries),
         'self_reference': '自身哈希排除；清单含自身；后续定稿另出批次不覆盖',
         'existing_local_exclusions': base['local_exclusions']})
    return verify()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    print(json.dumps(verify() if args.verify else prepare(), ensure_ascii=False))
