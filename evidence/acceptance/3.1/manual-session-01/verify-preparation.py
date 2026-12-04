"""Read-only provenance and initial-state verification for the new manual copy."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from administration_manual import workspace, own_process, fingerprint
from verify_administration_runtime import state


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8').strip()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    baseline = json.loads((OUTPUT / 'preparation-baseline.json').read_text(encoding='utf-8'))
    reviewed = json.loads((ROOT / 'evidence/reviews/3.1/fix-001/delivery/manifest.json').read_text(encoding='utf-8'))
    current = workspace()
    assert str(current) != baseline['prior_workspace']
    assert own_process(current) is None
    protected_changes = [name for name, expected in baseline['protected_files'].items()
                         if not (ROOT / name).is_file() or sha(ROOT / name) != expected]
    source_changes = [item['path'] for item in reviewed['source_files'] + reviewed['build_files']
                      if sha(ROOT / item['path']) != item['sha256']]
    assert not protected_changes and not source_changes
    old_database = Path(baseline['prior_workspace']) / 'instance/app.sqlite3'
    assert sha(old_database) == baseline['prior_database_sha256']
    assert git('rev-parse', 'HEAD') == baseline['head']
    assert git('branch', '--show-current') == baseline['branch']
    index_path = Path(git('rev-parse', '--git-path', 'index'))
    if not index_path.is_absolute():
        index_path = ROOT / index_path
    assert sha(index_path) == baseline['git_index_sha256']
    assert not git('diff', '--cached', '--name-only')
    initial = state(current)
    assert initial['head'] == [dict(slot=1, account_id=1, version=1)]
    assert [(a['id'], a['membership_status'], a['management_role']) for a in initial['accounts']] == [
        (1, 'active', 'admin'), (2, 'active', 'member'), (3, 'none', 'member'),
        (4, 'active', 'member'), (5, 'active', 'member')]
    assert [(r['id'], r['account_id'], r['end_kind']) for r in initial['registrations']] == [
        (1, 2, 'self'), (2, 2, 'server_disabled'), (3, 2, None), (4, 4, None)]
    connection = sqlite3.connect((current / 'instance/app.sqlite3').as_uri() + '?mode=ro', uri=True)
    try:
        pending = connection.execute('SELECT account_id, status FROM membership_applications WHERE account_id=3').fetchall()
    finally:
        connection.close()
    assert pending == [(3, 'pending')]
    preflight = json.loads((OUTPUT / 'preflight-01/results.json').read_text(encoding='utf-8'))
    assert preflight['passed'] and preflight['business_unchanged'] and preflight['unappointed']
    copies = {folder: fingerprint(current, folder) for folder in ['backend/app', 'backend/migrations', 'frontend/dist']}
    assert copies == preflight['fingerprints']
    summary = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                   passed=True, head=baseline['head'], branch=baseline['branch'],
                   reviewed_source_count=len(reviewed['source_files']), reviewed_build_files=reviewed['build_files'],
                   source_matches_reviewed_manifest=True, copy_matches_current_source_and_build=True,
                   protected_files_checked=len(baseline['protected_files']), protected_changes=protected_changes,
                   prior_workspace_untouched=True, prior_database_sha256=sha(old_database),
                   workspace=str(current), process=None, initial_state=initial, pending_application=pending,
                   fingerprints=copies, git_index_sha256=sha(index_path), git_index_unchanged=True,
                   executed_this_session=['prepare', 'start', 'read-only Edge preflight', 'stop', 'status', 'provenance and initial-state checks'],
                   backend_pytest_executed=False, frontend_full_suite_executed=False,
                   human_checks=[], human_acceptance=None, story_status='review', spec_status='in-review',
                   real_mail_attempts=0, personal_database_used=False)
    result = OUTPUT / 'preparation-results.json'
    if result.exists():
        raise RuntimeError('Refusing to overwrite results')
    result.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (OUTPUT / 'git-status-after-preparation.txt').write_text(git('status', '--short', '--untracked-files=all') + '\n', encoding='utf-8')
    print(json.dumps({k: summary[k] for k in ['passed','workspace','reviewed_source_count','protected_files_checked','git_index_unchanged','human_checks','human_acceptance']}, ensure_ascii=False, indent=2))
