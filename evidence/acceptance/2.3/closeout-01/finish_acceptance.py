"""接续首次CSV BOM读取失败后的文档收口；保留已写状态，不重复或回滚人工历史。"""
import csv
import difflib
import io
from pathlib import Path

from record_acceptance import ROOT, HERE, EVIDENCE, BASELINE, QUOTE, now, sha, read, write_json, git


def main():
    assert not (EVIDENCE / 'acceptance-decision.json').exists()
    pre = read(HERE / 'pre-closeout.json')
    accepted_at = pre['accepted_first_clock_observed_at']
    delivery = read(EVIDENCE / 'delivery/manifest.json')
    assert git('rev-parse', 'HEAD') == BASELINE
    for group in ['source_files', 'build_files', 'protected']:
        for item in delivery[group]: assert sha(ROOT / item['path']) == item['sha256']
    for name, digest in pre['original_evidence'].items(): assert sha(ROOT / name) == digest
    status_path = ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml'
    status = status_path.read_text(encoding='utf-8')
    assert '2-3-查看服务器各成员计划与当前联系信息: done' in status
    assert '2-4-确认结束本人登记并保留原记录: backlog' in status and status.count(': done') == 12
    assert 'status: done' in (ROOT / '_bmad-output/implementation-artifacts/spec-2-3-shared-server-plans.md').read_text(encoding='utf-8')
    metrics = ROOT / 'evidence/metrics.csv'
    assert sha(metrics) == pre['documents_before']['evidence/metrics.csv']
    reader = csv.DictReader(io.StringIO(metrics.read_text(encoding='utf-8-sig')))
    fields = reader.fieldnames
    assert all(row['story_id'] != '2.3' for row in reader)
    metric = dict.fromkeys(fields, '')
    metric.update(story_id='2.3', condition='非实验', started_at=read(EVIDENCE / 'preflight-baseline.json')['observed_at'],
        accepted_at=accepted_at, first_review_result='通过',
        evidence_paths='evidence/acceptance/2.3/closeout.md;evidence/acceptance/2.3/acceptance-decision.json;evidence/reviews/2.3/round-01/report.md;evidence/acceptance/2.3/manual-session-01/feedback.json;evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md',
        notes='D-202明确接受并保留Git六项未执行/D22-01 medium/defer；本故事5点、累计12条86点。独立首评通过0待修，M01—M15及M05/M09差异补核原件保留。623后端/336前端/两模式重启沿同字节证据，不将人工点击冒充并发/NFR。时间为工具观测代理，工时/等待/准确消息与聊天ID缺测空。实验A未结算，不补造返工零值，不Git写入或开始2.4；收口工具BOM失败及接续另记。')
    buffer = io.StringIO(newline=''); writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator='\n'); writer.writerow(metric)
    original = metrics.read_bytes()
    metrics.write_bytes(original + (b'' if original.endswith(b'\n') else b'\n') + buffer.getvalue().encode('utf-8'))
    done_at = now()
    feedback = read(EVIDENCE / 'manual-session-01/feedback.json')
    decision = dict(story_id='2.3', title='查看服务器各成员计划与当前联系信息', story_points=5, status='done', decision_id='D-202',
        user_quote=QUOTE, accepted_at=accepted_at, accepted_at_is_first_clock_observation_after_acceptance=True,
        accepted_exact_message_at=None, done_recorded_at=done_at,
        time_scope='接受为首次显式时钟工具观测，done为文档状态及度量接续写入后观测，均非消息/点击准确时刻或工时；首次BOM失败过程另记',
        baseline_commit=BASELINE, head=BASELINE, branch='main', product_state='未提交工作区；已评审源码和构建保持',
        manual_feedback='evidence/acceptance/2.3/manual-session-01/feedback.json',
        acceptance_summary='evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md',
        human_checks_passed=[x['id'] for x in feedback['checks']], preserved_supplements=['M05', 'M09'],
        independent_review='evidence/reviews/2.3/round-01/report.md', independent_review_result='通过，0待修',
        accepted_story_count=12, accepted_points=86, sprint_2_accepted_stories=2, sprint_2_accepted_points=18,
        remaining_stories=8, remaining_points=76, project_scope_points=162, approved_sprint_2_points=94,
        retained_debt=dict(D22_01='medium/defer，A明确保留', git_original_six_executed=False, unexecuted_count=6, fixed_0006_probe_collision_resolved=False),
        experiment_a=dict(observation_until='2026-12-07T19:56:03+08:00', settled=False),
        next_story_started=False, git_stage_commit_push_executed=False, personal_database_used=False,
        personal_credentials_read=False, real_mail_sent_this_phase=0, active_minutes=None, external_wait_minutes=None,
        teacher_acceptance=None, external_value_confirmed=None)
    write_json(EVIDENCE / 'acceptance-decision.json', decision)
    write_json(EVIDENCE / 'accepted-manifest.json', dict(story_id='2.3', status='done', baseline=BASELINE, head=BASELINE, branch='main',
        accepted_first_clock_observed_at=accepted_at, done_recorded_at=done_at,
        source_of_verified_fingerprints='evidence/acceptance/2.3/delivery/manifest.json', source_files=delivery['source_files'],
        build_files=delivery['build_files'], protected=delivery['protected'], git_index_sha256=pre['index_sha256'],
        independent_review_report_sha256=sha(ROOT / 'evidence/reviews/2.3/round-01/report.md'),
        final_manual_summary_sha256=sha(EVIDENCE / 'manual-session-01/final-acceptance-summary.md')))
    chunks = []
    for name in pre['documents_before']:
        old = git('show', BASELINE + ':' + name) if name != '_bmad-output/implementation-artifacts/spec-2-3-shared-server-plans.md' else ''
        current = (ROOT / name).read_text(encoding='utf-8')
        chunks.extend(difflib.unified_diff(old.replace('\r\n', '\n').splitlines(keepends=True), current.splitlines(keepends=True),
            fromfile='a/' + name if old else '/dev/null', tofile='b/' + name))
    (HERE / 'documents-from-story-baseline.patch').write_text(''.join(chunks), encoding='utf-8', newline='\n')
    write_json(HERE / 'tool-failure-history.json', [dict(id='CLOSE-TOOL-01',command='uv run --frozen python evidence/acceptance/2.3/closeout-01/record_acceptance.py',
        exit_code=1, actual="KeyError: 'story_id'；原CSV使用UTF-8 BOM，列名被读为\\ufeffstory_id",partial_state='状态/规格/README/决定/进度等文档已写，metrics尚未追加，接受决定JSON尚未生成，源码/构建/数据库未动',
        correction='显式utf-8-sig读取CSV列名；原工具改为先校验CSV再改状态；finish_acceptance.py只接续未完成收口，不重复追加或覆写原人工证据',
        result='接续完成并核对，保留首次失败，不计产品/实验返工')])
    index = Path(git('rev-parse', '--git-path', 'index')); index = index if index.is_absolute() else ROOT / index
    assert sha(index) == pre['index_sha256'] and not git('diff', '--cached', '--name-only')
    for name, digest in pre['original_evidence'].items(): assert sha(ROOT / name) == digest
    write_json(HERE / 'verification.json', dict(observed_at=now(), baseline=BASELINE, branch='main',
        source_files_unchanged=210, build_files_unchanged=3, protected_unchanged=14, original_evidence_unchanged=len(pre['original_evidence']),
        git_index_unchanged=True, staged_diff_empty=True, story_status='done', spec_status='done', done_story_count=12, accepted_points=86,
        next_story_backlog=True, tests_rerun_this_phase=False, documents_after={name: sha(ROOT / name) for name in pre['documents_before']},
        accepted_decision_sha256=sha(EVIDENCE / 'acceptance-decision.json'), accepted_manifest_sha256=sha(EVIDENCE / 'accepted-manifest.json'),
        document_patch_scope='相对故事真实基线的累计文档差异；不是首次收口失败时点的精确增量'))
    print('2.3接受收口接续完成：done，12条86点，剩8条76点；原源码/构建/证据/索引保持。')


if __name__ == '__main__': main()
