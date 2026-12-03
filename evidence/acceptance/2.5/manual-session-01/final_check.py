"""只读核对本次虚构副本与已复验指纹；仅新增本session证据。"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from update_registration_manual import workspace, own_process
from verify_usage_registration_runtime import state


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                          text=True, encoding='utf-8', check=True).stdout.strip()


preflight = read('evidence/acceptance/2.5/manual-session-01/preflight-version.json')
manifest = read('evidence/acceptance/2.5/repair-01/delivery/manifest.json')
counts = {}
for group in ['source_files', 'build_files', 'protected', 'source_changes', 'repair_increment']:
    for item in manifest[group]:
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
    counts[group] = len(manifest[group])
review = read('evidence/reviews/2.5/round-02/review-manifest.json')
for item in review:
    assert sha(ROOT / item['path']) == item['sha256'], item['path']
for name, expected in manifest['patches'].items():
    assert sha(ROOT / 'evidence/acceptance/2.5/repair-01/delivery' / name) == expected, name
assert sha(ROOT / 'evidence/reviews/2.5/round-02/finding-resolution.json') == preflight['review_resolution_sha256']
head, branch = git('rev-parse', 'HEAD'), git('branch', '--show-current')
assert head == preflight['head'] and branch == preflight['branch']
index = Path(git('rev-parse', '--git-path', 'index'))
if not index.is_absolute():
    index = ROOT / index
assert sha(index) == preflight['git_index_sha256']
assert not git('diff', '--cached', '--name-only')
path = workspace(True)
environment = read('evidence/acceptance/2.5/manual-session-01/environment-preflight.json')
assert str(path) == environment['workspace']
process = own_process(path)
assert process is None
business = state(path)
before = read('evidence/acceptance/2.5/manual-session-01/batch-05-feedback.json')['machine_before_restart']
assert business == before, '重启前后业务快照不一致'
observed = datetime.now(timezone(timedelta(hours=8))).isoformat()
status = git('-c', 'core.quotepath=false', 'status', '--porcelain=v1', '--untracked-files=normal')
result = dict(observed_at=observed, baseline=head, branch=branch, workspace=str(path),
              counts=counts, reviewed_evidence_fingerprints_checked=len(review),
              source_build_protected_match=True, repair_patches_unchanged=True,
              review_resolution_unchanged=True, git_index_sha256=sha(index),
              git_cached_diff_empty=True, git_status_porcelain=status.splitlines(),
              process=process, before_after_business_equal=True, business=business,
              check_scope='同一虚构副本及复验产品/证据只读核对；不是新增业务或并发测试',
              story_status='review/in-review', human_acceptance=None)
out = HERE / 'final-readonly-audit.json'
assert not out.exists(), '不覆盖既有最终审计'
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
feedback = dict(observed_at=observed,
                user_feedback={'M14': {'quote': '符合', 'result': '重启后两目标本人区和viewer核对符合本批预期'},
                               'M15': {'quote': '已仅停止本故事已核对PID及进程树；隔离数据库保留供重启。',
                                       'status_process': None, 'result': 'A提供stop及status实际输出；同一副本，无已核对运行进程'}},
                machine_audit='final-readonly-audit.json',
                before_after_business_equal=True, all_manual_steps_completed=True,
                human_acceptance=None, story_status='review/in-review')
out = HERE / 'batch-06-feedback.json'
assert not out.exists(), '不覆盖既有批次反馈'
out.write_text(json.dumps(feedback, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(observed_at=observed, counts=counts, reviewed_evidence=len(review),
                     head=head, branch=branch, process=process,
                     before_after_business_equal=True,
                     registrations=[{'id': r['id'], 'version': r['version'], 'end_kind': r['end_kind']}
                                    for r in business['registrations']],
                     human_acceptance=None), ensure_ascii=False, indent=2))
