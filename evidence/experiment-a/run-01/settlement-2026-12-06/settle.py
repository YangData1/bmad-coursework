"""Read existing evidence and record an explicitly authorized observation cutoff."""
from pathlib import Path
from datetime import datetime
import csv
import hashlib
import json
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
CUTOFF = '2026-12-06T17:05:02+08:00'
ORIGINAL_END = '2026-12-07T19:56:03+08:00'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8-sig'))


def save(name, value):
    path = OUT / name
    assert not path.exists(), '原结果不覆盖：' + name
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n',
                    encoding='utf-8', newline='\n')


def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', '-c', 'core.autocrlf=false',
                                    *args], cwd=ROOT)


def main():
    base = load('evidence/experiment-a/run-01/settlement-2026-12-06/baseline.json')
    assert git('rev-parse', 'HEAD').decode().strip() == base['head']
    assert not git('diff', '--cached', '--name-only')
    cut = datetime.fromisoformat(CUTOFF)
    end = datetime.fromisoformat(ORIGINAL_END)
    decisions = {sid: load(f'evidence/acceptance/{sid}/acceptance-decision.json')
                 for sid in ('1.7', '2.1')}
    assert decisions['1.7']['accepted_at'] == decisions['2.1']['accepted_at']
    assert decisions['1.7']['done_at'] == decisions['2.1']['done_at']
    start = datetime.fromisoformat(decisions['1.7']['accepted_at'])
    done = datetime.fromisoformat(decisions['1.7']['done_at'])
    assert start < done < cut < end
    save('decision.json', {
        'decision_id': 'D-224', 'user_quote': base['user_quote'],
        'clock_tool_result_utc': base['first_reliable_tool_observation_utc'],
        'actual_common_cutoff': CUTOFF, 'exact_user_message_time': None,
        'timestamp_semantics': '本次决定后的首次可靠clock工具观测，非消息或点击精确时刻',
        'reason': base['reason'], 'video_is_not_settlement_prerequisite': True,
        'original_window_end': ORIGINAL_END, 'early_truncation_after_observation_started': True,
        'seven_days_completed': False, 'original_plan_and_first_delivery_review_repairs_preserved': True,
        'after_acceptance_elapsed_seconds': (cut - start).total_seconds(),
        'after_done_elapsed_seconds': (cut - done).total_seconds(),
        'early_by_seconds': (end - cut).total_seconds(),
        'new_human_rejection_scoring_example': False,
        'stage_commit_push': False, 'product_or_rule_change': False,
    })

    originals = json.loads(git('show', 'c455536:evidence/acceptance/1.7/accepted-manifest.json').decode('utf-8-sig'))
    accepted_version_checks = []
    for e in originals:
        raw = git('show', 'c455536:' + e['path'])
        assert sha(raw) == e['sha256'], e['path']
        accepted_version_checks.append({'path': e['path'], 'accepted_sha256': e['sha256']})
    apply = load('evidence/experiment-a/run-01/integration-01/final-acceptance-preparation-01/main-application-proposal/apply-files.json')
    owned = {
        'X': ['backend/app/api/member_profile.py', 'backend/app/data/member_profile.py',
              'backend/app/services/member_profile.py', 'frontend/src/member-profile.js',
              'frontend/src/components/MemberProfilePanel.vue'],
        'Y': ['backend/app/api/servers.py', 'backend/app/data/servers.py',
              'backend/app/services/servers.py', 'frontend/src/servers.js',
              'frontend/src/views/ServersView.vue'],
    }
    path_checks = []
    for group, paths in owned.items():
        for name in paths:
            old = git('show', 'c455536:' + name)
            raw = (ROOT / name).read_bytes()
            history = git('log', '--format=%H%x09%cI%x09%s', 'c455536..HEAD', '--', name).decode('utf-8')
            path_checks.append({'condition': group, 'path': name,
                               'accepted_sha256': sha(old), 'current_sha256': sha(raw),
                               'unchanged': old == raw,
                               'commits': [line.split('\t', 2) for line in history.splitlines()],
                               'uncommitted_diff': bool(git('diff', '--', name))})
    # Save the actual inspected core diff, rather than infer corrections from file names.
    patch = git('diff', 'c455536', 'HEAD', '--', *[p for v in owned.values() for p in v])
    (OUT / 'core-post-acceptance.patch').write_bytes(patch)
    commits = []
    for line in git('log', '--reverse', '--format=%H%x09%cI%x09%s', 'c455536..HEAD').decode('utf-8').splitlines():
        commit, stamp, subject = line.split('\t', 2)
        assert datetime.fromisoformat(stamp) <= cut
        names = git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', commit).split(b'\0')
        names = {p.decode() for p in names if p}
        commits.append({'commit': commit, 'committer_time': stamp, 'subject': subject,
                        'touching_accepted_43_paths': sorted(names & {e['path'] for e in apply}),
                        'classification': '后续故事/冲刺或系统测试交付；需结合原报告区分扩展与返工，非按触及旧文件自动计返工'})
    issues_raw = (ROOT / 'evidence/issues.csv').read_bytes()
    issues = list(csv.DictReader(issues_raw.decode('utf-8-sig').splitlines()))
    related = [r for r in issues if r['story_id'] in ('1.7', '2.1')]
    assert {r['event_id'] for r in related} == {'Y21-E01', 'Y21-E02', 'Y21-E03', 'INT-R1-F01'}
    event_checks = []
    for row in related:
        resolved = datetime.fromisoformat(row['resolved_at'])
        assert resolved < done
        event_checks.append({'event_id': row['event_id'], 'story_id': row['story_id'],
                             'rule_or_adr_id': row['rule_or_adr_id'], 'resolved_at': row['resolved_at'],
                             'reason_excluded': '原接受前已修复/独立关闭，非done后返工',
                             'evidence_path': row['evidence_path'], 'retest_evidence': row['retest_evidence']})
    sessions = list(csv.DictReader((ROOT / 'evidence/work-sessions.csv').read_text(encoding='utf-8-sig').splitlines()))
    worklog = list(csv.DictReader((ROOT / 'evidence/worklog.csv').read_text(encoding='utf-8-sig').splitlines()))
    assert all(not r['session_id'] for r in sessions if r['story_id'] in ('1.7', '2.1'))
    assert not [r for r in worklog if r['story_id'] in ('1.7', '2.1')]
    x_first = load('evidence/experiment-a/run-01/X/first-review-01/project/review-output/round-01/findings.json')
    y_first = load('evidence/experiment-a/run-01/Y/first-review-01/project/review-output/round-01/findings.json')
    assert x_first['verdict'] == '通过' and not x_first['requires_product_changes']
    assert y_first['conclusion'] == '需修改'
    assert [r['id'] for r in y_first['findings']] == ['Y21-F01', 'Y21-F02']
    original_events = [r for r in related if r['event_id'].startswith('Y21-')]
    pairs = sorted({(r['event_id'], r['rule_or_adr_id']) for r in original_events if r['rule_or_adr_id'].startswith('PC-')})
    assert pairs == [('Y21-E02', 'PC-08'), ('Y21-E03', 'PC-12')]
    audit = {'current_head': base['head'], 'accepted_main_commit': 'c455536',
             'accepted_134_files_match_commit': accepted_version_checks,
             'post_adoption_commits_checked': commits, 'core_path_checks': path_checks,
             'original_issues_csv_sha256': sha(issues_raw), 'issue_rows_checked': len(issues),
             'pre_done_events_excluded': event_checks,
             'later_unrelated_cases': [
                 {'ids': ['R24-01', 'R25-01', 'R26-01', 'R31-01', 'R32-01'],
                  'classification': '2.4/2.5/2.6/3.1/3.2的新增流程缺陷和修复；不能只因共用页面归给1.7或2.1'},
                 {'ids': ['D22-01'], 'classification': '原Git测试设施修复，登记为2.2；不是已证明1.7/2.1业务返工'},
                 {'ids': ['RCD-01', 'RCD-02'], 'classification': '新课程复现工具一致性及故障提示修复，单列交付工具工作'},
                 {'ids': ['O26-01'], 'classification': '2.6身份核实失败观察未明；未定位为X/Y接受实现缺陷，也未修复，不强归因或当返工完成'},
             ],
             'confirmed_post_done_rework_events_for_XY_in_checked_evidence': [],
             'full_rework_observation_coverage': False,
             'coverage_limitations': ['没有逐日明确无返工的完整观察登记',
                 'issues发现时间多为空，提交时间不等于缺陷发现或实际修复时刻',
                 '共用文件后续扩展未提供每一处修改的原故事返工归属；不能据提交标题证明全部零返工',
                 '并未连续监控真实使用、未记录个人耗时；有限日志检查不代表所有工作均被捕获'],
             'reported_post_done_rework_story_count': {'X': None, 'Y': None},
             'reason_for_null_not_zero': '核对未发现可确认为X/Y的done后原缺陷修复事件，但缺少完整覆盖，整体计数保持缺测',
             'work_session_ids_missing': True, 'XY_worklog_entries': 0,
             'elapsed_time_is_not_active_time': True,
             'Y_PC_event_rule_pairs_cumulative_before_acceptance': pairs}
    save('rework-evidence-audit.json', audit)
    results = {'status': 'settled-with-missing-measurements', 'decision_id': 'D-224',
               'common_actual_cutoff': CUTOFF, 'original_end': ORIGINAL_END,
               'observation_truncated': True, 'seven_days_completed': False,
               'conditions': {}}
    for condition, sid in [('X', '1.7'), ('Y', '2.1')]:
        results['conditions'][condition] = {
            'story_id': sid, 'accepted_at_proxy': decisions[sid]['accepted_at'],
            'done_at': decisions[sid]['done_at'], 'actual_observed_until': CUTOFF,
            'session_count': None, 'first_review_passed_numerator': 1 if condition == 'X' else 0,
            'first_review_denominator': 1, 'PC_event_rule_pairs_at_first_review': 0 if condition == 'X' else 1,
            'PC_event_rule_pairs_cumulative_original_experiment': 0 if condition == 'X' else 2,
            'ADR_conflicts_in_checked_scope': 0, 'post_done_rework_story_count': None,
            'rework_measurement_status': 'missing-incomplete-observation-coverage',
            'active_minutes': None, 'external_wait_minutes': None}
    results.update(planning_active_minutes=None, net_time_benefit=None,
                   causality_established=False, project_course_complete=False)
    save('results.json', results)


if __name__ == '__main__':
    main()
