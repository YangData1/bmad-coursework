"""Verify the acceptance-only mutation scope and generate the exact document increment."""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
ACCEPTANCE = ROOT / 'evidence/acceptance/3.1'
sys.path.insert(0, str(ROOT / 'scripts'))
from administration_manual import workspace, own_process


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, encoding='utf-8').strip()


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    pre = json.loads((OUT / 'preflight.json').read_text(encoding='utf-8'))
    allowed = set(pre['documents'])
    changed = [name for name, expected in pre['protected_files'].items()
               if not (ROOT / name).is_file() or sha(ROOT / name) != expected]
    unexpected = [name for name in changed if name not in allowed]
    source_changes = [row['path'] for row in pre['source_files'] + pre['build_files']
                      if sha(ROOT / row['path']) != row['sha256']]
    document_changes = [name for name, expected in pre['documents'].items() if sha(ROOT / name) != expected]
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute(): index = ROOT / index
    manual = workspace()
    process = own_process(manual)
    statuses = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    old_statuses = (OUT / 'before-documents/_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    statuses_map = lambda text: dict(re.findall(r'^  ((?:epic-\d(?:-retrospective)?)|(?:\d-\d-[^:\n]+)): ([a-z-]+)$', text, re.M))
    current_map, old_map = statuses_map(statuses), statuses_map(old_statuses)
    expected_map = dict(old_map)
    expected_map['3-1-任命有效成员为管理员并分担管理工作'] = 'done'
    done_count = sum(value == 'done' for key, value in current_map.items() if re.match(r'\d-\d-', key))
    backlog_count = sum(value == 'backlog' for key, value in current_map.items() if re.match(r'\d-\d-', key))
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md').read_bytes()
    frozen = spec.split(b'<frozen-after-approval', 1)[1].split(b'</frozen-after-approval>', 1)[0]
    decision = json.loads((ACCEPTANCE / 'acceptance-decision.json').read_text(encoding='utf-8'))
    unchanged_older_manual = Path(json.loads((ACCEPTANCE / 'manual-session-01/preparation-baseline.json').read_text(encoding='utf-8'))['prior_workspace'])
    checks = dict(only_six_expected_documents_changed=not unexpected and set(document_changes) == allowed,
                  reviewed_source_dependencies_build_unchanged=not source_changes,
                  all_prior_evidence_unchanged=not unexpected,
                  frozen_spec_unchanged=hashlib.sha256(frozen).hexdigest() == pre['frozen_spec_sha256'],
                  original_review_manifest_unchanged=sha(ROOT / 'evidence/reviews/3.1/fix-001/delivery/manifest.json') == pre['reviewed_manifest_sha256'],
                  exactly_one_story_transition=current_map == expected_map,
                  accepted_story_count_matches=done_count == 18 and backlog_count == 2,
                  spec_done=b"status: 'done'" in spec,
                  user_acceptance_recorded=decision['accepted'] and decision['user_quote'] == '接受故事3.1',
                  count_totals_consistent=decision['counts'] == dict(accepted_stories=18, accepted_points=136, remaining_stories=2, remaining_points=26, sprint_2_accepted_stories=8, sprint_2_accepted_points=68),
                  head_unchanged=git('rev-parse', 'HEAD') == pre['head'],
                  branch_unchanged=git('branch', '--show-current') == pre['branch'],
                  git_index_unchanged=sha(index) == pre['git_index_sha256'],
                  no_staged_paths=not git('diff', '--cached', '--name-only'),
                  same_manual_workspace=str(manual) == pre['workspace'],
                  manual_service_stopped=process is None,
                  manual_database_unchanged=sha(manual / 'instance/app.sqlite3') == pre['database_sha256'])
    prior_baseline = json.loads((ACCEPTANCE / 'manual-session-01/preparation-baseline.json').read_text(encoding='utf-8'))
    checks['old_manual_database_unchanged'] = sha(unchanged_older_manual / 'instance/app.sqlite3') == prior_baseline['prior_database_sha256']
    diff = ''
    for name in pre['documents']:
        before = (OUT / 'before-documents' / name).read_text(encoding='utf-8').splitlines(keepends=True)
        after = (ROOT / name).read_text(encoding='utf-8').splitlines(keepends=True)
        diff += ''.join(difflib.unified_diff(before, after, fromfile='before-closeout/' + name, tofile='after-closeout/' + name))
    with (OUT / 'documents-increment.patch').open('x', encoding='utf-8', newline='\n') as stream: stream.write(diff)
    audit = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), passed=all(checks.values()),
                 checks=checks, expected_document_changes=sorted(allowed), actual_document_changes=document_changes,
                 unexpected_protected_changes=unexpected, source_changes=source_changes,
                 protected_files_checked=len(pre['protected_files']), head=pre['head'], branch=pre['branch'],
                 git_index_sha256=sha(index), process=process, database_sha256=pre['database_sha256'],
                 story_status='done', spec_status='done', accepted_stories=18, accepted_points=136,
                 remaining_stories=2, remaining_points=26, human_checks=15, formal_ac_count=15,
                 product_tests_rerun=False, backend_full_935_executed=False, git_write_operations=False,
                 started_3_2=False, experiment_A_settled=False)
    write_new(OUT / 'final-audit.json', audit)
    with (OUT / 'git-status-final.txt').open('x', encoding='utf-8') as stream: stream.write(git('status', '--short', '--untracked-files=all') + '\n')
    files = set(allowed)
    files.update(row['path'] for row in pre['source_files'] + pre['build_files'])
    files.update(['evidence/acceptance/3.1/acceptance-decision.json', 'evidence/acceptance/3.1/closeout.md',
                  'evidence/acceptance/3.1/manual-session-01/final-session-manifest.json'])
    files.update(path.relative_to(ROOT).as_posix() for path in OUT.rglob('*') if path.is_file())
    manifest = dict(observed_at=audit['observed_at'], baseline=pre['head'], branch=pre['branch'], accepted=True,
                    decision='D-215', source_delivery='evidence/reviews/3.1/fix-001/delivery/manifest.json',
                    source_delivery_sha256=pre['reviewed_manifest_sha256'],
                    files=[dict(path=name, size=(ROOT / name).stat().st_size, sha256=sha(ROOT / name)) for name in sorted(files)],
                    audit='evidence/acceptance/3.1/closeout-01/final-audit.json',
                    excluded_existing_local_paths=['evidence/acceptance/2.7/backend-target-01.log',
                         'evidence/reviews/2.4/round-01/empty-npm-config/cache/',
                         'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
                         'evidence/reviews/2.6/round-02/empty-npm-config/cache/'],
                    original_history_preserved=True, human_checks=15, story_status='done', spec_status='done',
                    counts=decision['counts'], no_source_archive_copied=True)
    write_new(ACCEPTANCE / 'accepted-manifest.json', manifest)
    print(json.dumps(dict(passed=audit['passed'], checks=checks, protected_files_checked=audit['protected_files_checked'],
                          accepted_stories=18, accepted_points=136, remaining_points=26), ensure_ascii=False, indent=2))
    assert audit['passed'], 'Preserve final-audit.json failure and correct before claiming closeout'
