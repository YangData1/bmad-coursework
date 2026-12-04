"""单次生成交付清单及只读审核，不暂存/提交/推送，不覆盖已封存manifest。"""
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
V = runpy.run_path(str(BASE / 'verify-git-delivery.py'))
git, sha, oid, paths = (V[k] for k in ['git', 'sha', 'oid', 'paths'])
BASELINE = V['BASELINE']


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + '\n', encoding='utf-8', newline='\n')


def entry(name):
    raw = (ROOT / name).read_bytes()
    return dict(path=name, size=len(raw), sha256=sha(raw), git_blob_oid=oid(raw))


def run_check(args):
    result = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                             '-c', 'core.autocrlf=false', *args], cwd=ROOT, capture_output=True)
    return dict(exit_code=result.returncode, stdout=result.stdout.decode('utf-8', 'replace'),
                stderr=result.stderr.decode('utf-8', 'replace'))


def main():
    manifest_path = BASE / 'git-delivery-manifest.json'
    if manifest_path.exists():
        raise RuntimeError('已封存，不覆盖；变更需另批记录')
    head = git('rev-parse', 'HEAD').decode().strip()
    branch = git('branch', '--show-current').decode().strip()
    assert head == BASELINE and branch == 'main'
    assert not git('diff', '--cached', '--name-only', '-z')
    index_path = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index_path.is_absolute():
        index_path = ROOT / index_path
    index_before = sha(index_path.read_bytes())
    prior = V['load'](ROOT / 'evidence/system-verification/2026-12-05-02/baseline.json')
    assert index_before == prior['index_sha256']
    baseline_changed = [p for p, h in prior['protected'].items() if sha((ROOT / p).read_bytes()) != h]
    assert set(baseline_changed) == {'README.md', 'decision-log.md'}, baseline_changed
    candidate = V['load'](ROOT / V['CANDIDATE'])
    for e in candidate['files']:
        assert sha((ROOT / e['path']).read_bytes()) == e['sha256'], e['path']
    assert len(candidate['files']) == 322
    review_checks = []
    for relative in ['evidence/reviews/D22-01/round-01/review-manifest.json',
                     'evidence/reviews/system-verification-2026-12-05/round-01/manifest.json']:
        p = ROOT / relative
        data = V['load'](p)
        for e in data['files']:
            assert sha((p.parent / e['path']).read_bytes()) == e['sha256'], (relative, e['path'])
        review_checks.append(dict(path=relative, sha256=sha(p.read_bytes()), files_checked=len(data['files']), passed=True))
    decision = V['load'](ROOT / 'evidence/system-verification/2026-12-05-02/risk-decision-01/decision.json')
    assert decision['decision_id'] == 'D-222' and decision['choice'] == 'B'
    assert decision['O26_01']['status'] == 'open/root-cause-unknown'
    exclusion_old = V['load'](ROOT / 'evidence/acceptance/3.3/git-delivery-audit.json')['existing_local_exclusions']
    untracked = paths(git('ls-files', '--others', '--exclude-standard', '-z'))
    excluded = sorted(p for p in untracked if V['excluded'](p))
    assert set(excluded) == set(exclusion_old) and len(excluded) == 17
    for name in excluded:
        assert sha((ROOT / name).read_bytes()) == exclusion_old[name], name
    # Never read these excluded contents as text; binary hashing only.
    exclusion_entries = [entry(p) for p in excluded]
    tracked = paths(git('diff', '--name-only', '-z', BASELINE))
    expected_tracked = {'README.md', 'decision-log.md', 'evidence/issues.csv',
                        '_bmad-output/implementation-artifacts/deferred-work.md',
                        'backend/tests/test_git_checkout.py'}
    assert tracked == expected_tracked, tracked
    prefix = BASE.relative_to(ROOT).as_posix() + '/'
    generated = {prefix + name for name in ['commit-paths.txt', 'git-delivery-manifest.json',
                                            'git-delivery-audit.json', 'git-delivery-whitespace.json']}
    listed = sorted(V['delta']() | generated)
    allowed_single = {'KNOWN-LIMITATIONS.md', '_bmad-output/implementation-artifacts/spec-d22-01-git-validation.md',
                      'backend/tests/test_git_checkout_isolation.py'} | expected_tracked
    allowed_folders = [prefix, 'evidence/system-verification/2026-12-05-01/',
                       'evidence/system-verification/2026-12-05-02/', 'evidence/reviews/D22-01/',
                       'evidence/reviews/system-verification-2026-12-05/']
    for name in listed:
        assert name in allowed_single or any(name.startswith(p) for p in allowed_folders), name
        assert not any(s in Path(name).parts for s in ['.venv', 'node_modules', 'instance', '__pycache__', '.analysis', 'dist']), name
        assert Path(name).suffix.lower() not in ['.db', '.sqlite', '.sqlite3', '.pyc', '.env'], name
        assert not V['excluded'](name)
    # Raw whitespace diagnostics for actual pre-seal inputs, without adding them.
    whitespace = []
    for name in listed:
        if name in generated:
            continue
        args = (['diff', '--check', BASELINE, '--', name] if name in tracked
                else ['diff', '--no-index', '--check', '--', 'NUL', name])
        result = run_check(args)
        # --no-index combines difference (1) and whitespace error (2) as 3.
        assert result['exit_code'] in [0, 1, 2, 3], (name, result)
        if result['stdout'] or result['stderr']:
            whitespace.append(dict(path=name, **result))
    save(BASE / 'git-delivery-whitespace.json', dict(
        scope='每份实际输入：已跟踪相对基线diff --check；新增相对NUL/no-index --check；均单次core.autocrlf=false',
        generated_json_and_sorted_path_list='UTF-8/LF生成，不是历史证据；不改写其余文件',
        diagnostics=whitespace,
        interpretation='CR行尾、patch上下文及历史空白保留；本文件是Git格式诊断，不是产品故障或原六项测试'))
    current_check = run_check(['-c', 'core.whitespace=cr-at-eol,-blank-at-eof', 'diff', '--check', BASELINE,
                               '--', 'backend/tests', 'README.md', 'KNOWN-LIMITATIONS.md', 'decision-log.md',
                               '_bmad-output/implementation-artifacts/deferred-work.md', 'evidence/issues.csv'])
    assert current_check['exit_code'] == 0, current_check
    for name in ['KNOWN-LIMITATIONS.md', 'backend/tests/test_git_checkout_isolation.py',
                 '_bmad-output/implementation-artifacts/spec-d22-01-git-validation.md']:
        result = run_check(['-c', 'core.whitespace=cr-at-eol,-blank-at-eof', 'diff', '--no-index', '--check', '--', 'NUL', name])
        assert not result['stdout'] and not result['stderr'], (name, result)
    (BASE / 'commit-paths.txt').write_text('\n'.join(listed) + '\n', encoding='utf-8', newline='\n')
    # Remote branch only, never read or disclose its URL/configuration.
    remote = git('ls-remote', '--exit-code', 'origin', 'refs/heads/main').decode().strip()
    assert remote.split()[0] == BASELINE, remote
    index_after = sha(index_path.read_bytes())
    assert index_after == index_before
    audit = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                 head=head, branch=branch, worktree=str(ROOT),
                 candidate='baseline plus independently reviewed D22 two-file patch; no new commit',
                 patch_sha256=candidate['patch'], delivery_file_count=len(listed),
                 tracked_modifications=sorted(tracked), additions=len(listed)-len(tracked),
                 baseline_protected_files_checked=len(prior['protected']),
                 baseline_protected_changes=baseline_changed,
                 approved_rules_migrations_locks_and_sprint_status_unchanged=True,
                 candidate_sources_checked=319, candidate_builds_checked=3, all_match=True,
                 original_review_manifests=review_checks, local_exclusions_checked=17,
                 local_exclusions_unchanged_since_3_3_delivery=True,
                 source_and_current_docs_whitespace_check=current_check,
                 original_whitespace_diagnostic_files=len(whitespace),
                 remote_service_checked=True, remote_main=remote,
                 index_sha256_before=index_before, index_sha256_after=index_after,
                 staged_paths=[], head_unchanged=True, index_unchanged=True,
                 temporary_staging_settings=['core.longpaths=true', 'core.autocrlf=false', 'core.safecrlf=true'],
                 git_staged_committed_pushed=False, git_objects_written=False, product_tests_rerun=False,
                 risk_decision='D-222/B/current-course-candidate-only', O26='open/root-cause-unknown',
                 D22='independently closed/verified', epic_sprint_project_closed=False,
                 experiment_A_deadline='2026-12-07T19:56:03+08:00', experiment_A_settled=False,
                 historical_failures_and_pending_records_preserved=True,
                 index_and_commit_modes_executed=False,
                 self_reference_policy='manifest hashes every delivery file except itself; path list includes manifest; PS session pins manifest hash; audit contains no manifest hash',
                 scope_groups=dict(Counter('/'.join(p.split('/')[:3]) for p in listed)))
    save(BASE / 'git-delivery-audit.json', audit)
    assert set(listed) - {prefix+'git-delivery-manifest.json'} == V['delta']()
    entries = [entry(name) for name in listed if name != prefix+'git-delivery-manifest.json']
    save(manifest_path, dict(baseline=BASELINE, branch=branch,
                            self_path=prefix+'git-delivery-manifest.json',
                            delivery_file_count=len(listed),
                            total_bytes_excluding_manifest=sum(e['size'] for e in entries),
                            candidate_manifest=V['CANDIDATE'],
                            files=entries, existing_local_exclusions=exclusion_entries))
    # The complete actual path list and the single-command clean conversion must match.
    assert V['delta']() == set(listed)
    V['simulate'](listed)
    assert sha(index_path.read_bytes()) == index_before
    assert git('rev-parse', 'HEAD').decode().strip() == BASELINE
    print(json.dumps(dict(files=len(listed), tracked=len(tracked), additions=len(listed)-len(tracked),
                          total_bytes_including_manifest=sum(e['size'] for e in entries)+manifest_path.stat().st_size,
                          largest_file=max(entries, key=lambda e:e['size']),
                          manifest_sha256=sha(manifest_path.read_bytes()),
                          audit_sha256=sha((BASE/'git-delivery-audit.json').read_bytes()),
                          simulation_passed=True, git_staged_committed_pushed=False), ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
