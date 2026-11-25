"""仅核对与记录本轮评审交付，不修改产品或送审/首轮历史。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import csv
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / 'evidence/reviews/1.9/fix-001/delivery-01/manifest.json').read_text('utf-8'))
preflight = json.loads((ROOT / 'evidence/reviews/1.9/fix-001/preflight.json').read_text('utf-8'))
allowed = {'evidence/issues.csv', '_bmad-output/implementation-artifacts/spec-1-9-password-reset.md'}
checks = []
for group in ['files', 'protected_files', 'derived']:
    for entry in manifest[group]:
        raw = (ROOT / entry['path']).read_bytes()
        checks.append({'path': entry['path'], 'ok': len(raw) == entry['bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256']})
changed_records = [entry['path'] for entry in checks if not entry['ok']]
assert set(changed_records) == allowed
assert all(hashlib.sha256((ROOT / entry['path']).read_bytes()).hexdigest() == entry['sha256'] for entry in preflight['review_original_files'])
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
staged = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT, text=True).splitlines()
assert head == manifest['baseline_commit'] and not staged
actual = set()
for command in [['git', 'diff', '--name-only', '-z', head], ['git', 'ls-files', '--others', '--exclude-standard', '-z']]:
    actual.update(filter(None, subprocess.check_output(command, cwd=ROOT).decode('utf-8').split('\0')))
expected = {entry['path'] for entry in manifest['files'] + manifest['derived']} | {'evidence/reviews/1.9/fix-001/delivery-01/manifest.json'}
unexpected = sorted(path for path in actual if path not in expected and not path.startswith('evidence/reviews/1.9/round-02/'))
assert not unexpected, unexpected
state = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text('utf-8')
spec = (ROOT / '_bmad-output/implementation-artifacts/spec-1-9-password-reset.md').read_text('utf-8')
manual = (ROOT / 'evidence/acceptance/1.9/manual-acceptance.md').read_text('utf-8')
assert re.search('1-9-.*: review', state) and re.search('1-7-.*: backlog', state) and re.search('2-1-.*: backlog', state)
assert 'status: in-review' in spec and '本人确认完成0项' in manual
issue = next(row for row in csv.DictReader((ROOT / 'evidence/issues.csv').read_text('utf-8').splitlines()) if row['event_id'] == 'S19-R1-001')
assert '已关闭' in issue['resolution'] and issue['resolved_at'] == '2026-11-25T18:17:41+08:00'
exits = ['frontend-01', 'build-01', 'original-repro-01', 'recovery-runtime-01', 'regression-password-reset-01']
assert all((OUT / (name + '.exit.txt')).read_text().strip() == '0' for name in exits)
result = {
    'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'head': head, 'branch': 'main', 'staged': staged,
    'input_fingerprints': {'checked': len(checks), 'matched_at_review_start': True, 'matched_after_review_records': len(checks) - len(changed_records), 'record_only_differences': changed_records},
    'first_review_74_files_unchanged': True, 'unexpected_paths': unexpected,
    'product_source_unchanged_since_fix_delivery': all(entry['ok'] for entry in checks if entry['path'] in manifest['source_paths']),
    'protected_files_unchanged': True, 'verdict': 'recheck_passed', 'closed_findings': ['S19-R1-001'],
    'open_product_findings': 0, 'new_product_findings': 0, 'story_status': 'review', 'spec_status': 'in-review',
    'human_checks': '0/15', 'human_acceptance': None, 'real_mail_attempts': 0, 'personal_config_or_database_accessed': False,
    'frozen_stories': ['1.7', '2.1'], 'backend_rerun': False, 'backend_464_result_owner': 'round-01独立评审',
    'checks': {'frontend_passed': 202, 'all_recorded_exits_zero': True, 'build': True, 'original_repro': True, 'expanded_two_modes': True, 'original_reset_two_modes': True},
}

def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

write('final-checks.json', result)
links = []
for target in re.findall(r'\]\(([^)]+)\)', (OUT / 'report.md').read_text('utf-8')):
    if not target.startswith(('http:', 'https:')):
        links.append({'target': target, 'exists': (OUT / target.split('#', 1)[0]).resolve().exists()})
assert all(entry['exists'] for entry in links), [entry for entry in links if not entry['exists']]
write('report-links.json', links)
result['report_links_valid'] = len(links)
write('final-checks.json', result)
artifacts = {'self_hash_excluded': 'review-artifacts-manifest.json', 'files': [
    {'path': path.relative_to(OUT).as_posix(), 'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    for path in sorted(OUT.rglob('*')) if path.is_file() and path.name != 'review-artifacts-manifest.json'
]}
write('review-artifacts-manifest.json', artifacts)
print(json.dumps({'verdict': result['verdict'], 'closed': result['closed_findings'], 'open': 0, 'original_history_unchanged': True, 'record_only_changes': changed_records, 'staged': staged, 'artifacts': len(artifacts['files']), 'links_valid': len(links)}, ensure_ascii=False))
