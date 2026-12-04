"""Read-only final audit after A's M13-M15 feedback; no acceptance/status transition."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from administration_manual import workspace, fingerprint
from verify_bootstrap_runtime import clean_env
from verify_runtime import flags


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*arguments):
    return subprocess.check_output(['git', *arguments], cwd=ROOT, encoding='utf-8').strip()


def write_new(name, data):
    with (OUT / name).open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    stamp = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
    baseline = json.loads((OUT / 'preparation-baseline.json').read_text(encoding='utf-8'))
    reviewed = json.loads((ROOT / 'evidence/reviews/3.1/fix-001/delivery/manifest.json').read_text(encoding='utf-8'))
    before_restart = json.loads((OUT / 'after-M12-status.log').read_text(encoding='utf-8'))
    command = [str(ROOT / '.venv/Scripts/python.exe'), 'scripts/administration_manual.py', 'status']
    started = stamp()
    result = subprocess.run(command, cwd=ROOT, env=clean_env(), capture_output=True,
                            text=True, encoding='utf-8', **flags())
    with (OUT / 'final-status.log').open('x', encoding='utf-8') as stream:
        stream.write(result.stdout + result.stderr)
    write_new('final-status-command.json', dict(command=command, cwd=str(ROOT), started_at=started,
                                               ended_at=stamp(), returncode=result.returncode, read_only=True))
    assert result.returncode == 0
    current = json.loads(result.stdout)
    isolated = workspace()
    protected_changes = [name for name, expected in baseline['protected_files'].items()
                         if not (ROOT / name).is_file() or sha(ROOT / name) != expected]
    source_changes = [item['path'] for item in reviewed['source_files'] + reviewed['build_files']
                      if sha(ROOT / item['path']) != item['sha256']]
    reviewed_change_differences = [item['path'] for item in reviewed['changes']
                                  if sha(ROOT / item['path']) != item['sha256']]
    patches_changed = [name for name, expected in reviewed['patches'].items()
                       if sha(ROOT / 'evidence/reviews/3.1/fix-001/delivery' / name) != expected]
    folder_matches = {folder: fingerprint(ROOT, folder) == fingerprint(isolated, folder)
                      for folder in ['backend/app', 'backend/migrations', 'frontend/dist']}
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute():
        index = ROOT / index
    statuses = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md').read_text(encoding='utf-8')
    review = json.loads((ROOT / 'evidence/reviews/3.1/round-02/findings.json').read_text(encoding='utf-8'))
    checks = dict(same_new_workspace=current['workspace'] == before_restart['workspace'],
                  owned_service_stopped=current['process'] is None,
                  complete_business_state_unchanged_since_before_restart=current['state'] == before_restart['state'],
                  source_dependencies_build_unchanged=not source_changes,
                  all_reviewed_changes_unchanged=not reviewed_change_differences,
                  source_migrations_build_copy_matches=all(folder_matches.values()),
                  protected_history_unchanged=not protected_changes,
                  complete_diff_and_fix_diff_unchanged=not patches_changed,
                  prior_manual_database_unchanged=sha(Path(baseline['prior_workspace']) / 'instance/app.sqlite3') == baseline['prior_database_sha256'],
                  head_unchanged=git('rev-parse', 'HEAD') == baseline['head'],
                  branch_unchanged=git('branch', '--show-current') == baseline['branch'],
                  index_unchanged=sha(index) == baseline['git_index_sha256'],
                  no_staged_paths=not git('diff', '--cached', '--name-only'),
                  story_remains_review='3-1-任命有效成员为管理员并分担管理工作: review' in statuses,
                  future_stories_remain_backlog=all(line in statuses for line in [
                      '3-2-降级管理员并立即收回管理权-保留成员能力: backlog',
                      '3-3-向现有有效管理员移交唯一主管理员职责: backlog']),
                  spec_remains_in_review="status: 'in-review'" in spec,
                  original_reviewer_closed_R31_01=any(f['id'] == 'R31-01' and f['status'] == 'closed' for f in review['findings']),
                  no_new_review_product_findings=not review['new_product_findings'])
    audit = dict(observed_at=stamp(), passed=all(checks.values()), checks=checks,
                 head=baseline['head'], branch=baseline['branch'], git_index_sha256=sha(index),
                 source_count=len(reviewed['source_files']), build_count=len(reviewed['build_files']),
                 reviewed_changes_count=len(reviewed['changes']), protected_files_count=len(baseline['protected_files']),
                 source_changes=source_changes, reviewed_change_differences=reviewed_change_differences,
                 protected_changes=protected_changes, patches_changed=patches_changed,
                 workspace=str(isolated), process=current['process'], final_state=current['state'],
                 database_sha256=sha(isolated / 'instance/app.sqlite3'),
                 manual_completion_from_user_feedback='15/15, including recorded followups',
                 user_reported_restart=True, restart_persistence_corroborated=True,
                 agent_executed_restart_this_turn=False, human_acceptance=None,
                 accepted_stories=17, accepted_points=128, remaining_stories=3, remaining_points=34,
                 backend_full_935_executed_this_session=False, frontend_full_suite_executed_this_session=False,
                 real_mail_attempts=0, personal_database_used=False, autodl_operations=0,
                 experiment_A_observe_until='2026-12-07T19:56:03+08:00')
    write_new('final-audit.json', audit)
    with (OUT / 'git-status-final.txt').open('x', encoding='utf-8') as stream:
        stream.write(git('status', '--short', '--untracked-files=all') + '\n')
    print(json.dumps(dict(passed=audit['passed'], checks=checks, source_count=audit['source_count'],
                          protected_files_count=audit['protected_files_count'], human_acceptance=None), ensure_ascii=False, indent=2))
    assert audit['passed'], 'See final-audit.json; preserve failure and do not accept'
