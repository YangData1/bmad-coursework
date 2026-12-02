"""2.3按A明确接受收口；仅文档/状态写入，Git只读，历史证据不改写。"""
from datetime import datetime, timezone, timedelta
import csv
import difflib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence/acceptance/2.3'
BASELINE = 'dbc6d5b4e0498a600113b1c04c5bdac232155707'
QUOTE = '接受故事2.3，保留Git六项未执行及D22-01'


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, stderr=subprocess.PIPE).decode('utf-8').strip()


def main():
    accepted_observed_at = now()
    assert not (EVIDENCE / 'acceptance-decision.json').exists(), '已有接受记录，禁止覆盖'
    assert git('rev-parse', 'HEAD') == BASELINE and git('branch', '--show-current') == 'main'
    delivery = read(EVIDENCE / 'delivery/manifest.json')
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute(): index = ROOT / index
    assert sha(index) == delivery['git_index_sha256'] and not git('diff', '--cached', '--name-only')
    for group in ['source_files', 'build_files', 'protected']:
        for item in delivery[group]:
            assert sha(ROOT / item['path']) == item['sha256'], item['path']
    feedback = read(EVIDENCE / 'manual-session-01/feedback.json')
    assert len(feedback['checks']) == 15 and all(x['status'] == 'passed' for x in feedback['checks'])
    findings = read(ROOT / 'evidence/reviews/2.3/round-01/findings.json')
    assert findings['patch'] == findings['decision_needed'] == findings['new_product_findings'] == []
    final = read(EVIDENCE / 'manual-session-01/status-after-batch-05.json')['checks']
    assert final['process'] is None and final['port_8023_available'] and final['all_registration_rows_unchanged']
    originals = {}
    for folder in [EVIDENCE / 'delivery', EVIDENCE / 'manual-session-01', ROOT / 'evidence/reviews/2.3/round-01']:
        for path in folder.rglob('*'):
            if path.is_file(): originals[path.relative_to(ROOT).as_posix()] = sha(path)
    for item in read(EVIDENCE / 'delivery/evidence-manifest.json'):
        assert sha(ROOT / item['path']) == item['sha256']
        originals[item['path']] = item['sha256']
    for folder in ['evidence/experiment-a', 'evidence/acceptance/2.2', 'evidence/reviews/2.2']:
        assert not git('diff', '--name-only', '--', folder)

    documents = ['README.md', '_bmad-output/implementation-artifacts/spec-2-3-shared-server-plans.md',
                 '_bmad-output/implementation-artifacts/sprint-status.yaml', 'decision-log.md',
                 'evidence/sprints/sprint-2/progress.md', '_bmad-output/implementation-artifacts/sprint-plan.md',
                 '_bmad-output/implementation-artifacts/epic-2-context.md',
                 '_bmad-output/implementation-artifacts/preparation-tasks.md', 'evidence/metrics.csv']
    before = {name: (ROOT / name).read_bytes() for name in documents}
    # 先校验所有输入再写状态；既有CSV含UTF-8 BOM，不能把BOM当列名一部分。
    reader = csv.DictReader(io.StringIO(before['evidence/metrics.csv'].decode('utf-8-sig')))
    fieldnames = reader.fieldnames
    assert all(row['story_id'] != '2.3' for row in reader)
    write_json(HERE / 'pre-closeout.json', dict(accepted_user_quote=QUOTE, accepted_first_clock_observed_at=accepted_observed_at,
        exact_message_at=None, baseline=BASELINE, branch='main', source_files=delivery['source_files'],
        build_files=delivery['build_files'], protected=delivery['protected'], index_sha256=sha(index),
        documents_before={name: hashlib.sha256(value).hexdigest() for name, value in before.items()},
        original_evidence=originals, human_checks_passed=15))
    common = ('A在最终验收汇总后明确“' + QUOTE + '”（D-202）。独立首评通过、0待修，'
              'M01—M15本人反馈及M05/M09差异补核齐备，原差异/中间状态和失败历史保留。'
              '2.3原生/规格done，本故事5点，累计12条86点；第二轮接受2条18点、剩8条76点。'
              'Git原六项仍未执行，D22-01继续medium/defer，固定0006探针重号未修。'
              '实验A仍观察至2026-12-07T19:56:03+08:00，未结算。'
              '本次仅文档状态收口，源码/构建/规则/迁移/锁保持，隔离服务已停止。'
              '不个人库/凭据/真实邮件，不Git暂存提交推送，不开始2.4；史诗/回顾与R1—R3保持。')

    spec_name = documents[1]
    spec = before[spec_name].decode('utf-8')
    assert 'status: in-review' in spec
    frozen = spec.split('<frozen-after-approval', 1)[1].split('</frozen-after-approval>')[0]
    assert hashlib.sha256(frozen.encode()).hexdigest() == read(EVIDENCE / 'spec-approval.json')['frozen_block_sha256']
    spec = spec.replace('status: in-review', 'status: done', 1)
    spec += '\n## D-202 接受收口（2026-12-02）\n\n' + common + '\n\n接受后首次显式时钟观测为' + accepted_observed_at + '，不是消息或操作准确时刻。见[接受决定](../../evidence/acceptance/2.3/acceptance-decision.json)、[收口](../../evidence/acceptance/2.3/closeout.md)。此前review/待接受文字按原时点保留。\n'
    (ROOT / spec_name).write_text(spec, encoding='utf-8', newline='\n')
    status_name = documents[2]
    status = before[status_name]
    old_key = '2-3-查看服务器各成员计划与当前联系信息: review'.encode()
    assert old_key in status
    status = status.replace(old_key, '2-3-查看服务器各成员计划与当前联系信息: done'.encode(), 1)
    status = re.sub(rb'last_updated: "[^"]+"', lambda _: ('last_updated: "' + datetime.now(timezone(timedelta(hours=8))).strftime('%m-%d-%Y %H:%M') + '"').encode(), status, count=1)
    status += ('\n# 2026-12-02 D-202：A明确接受2.3，保留Git原六项未执行/D22-01；原生done，累计12条86点。\n'
               '# 第二轮2条18点、剩8条76点；人工差异/原评审保留，实验A未结算，不开始2.4。\n'
               '# 接受时刻口径及最终证据见evidence/acceptance/2.3/acceptance-decision.json与closeout.md。\n').encode()
    (ROOT / status_name).write_bytes(status)

    readme = ('# 当前：故事2.3已接受并同步done，累计12条86点\n\n' + common + '\n\n'
        '[正式接受与剩余义务](evidence/acceptance/2.3/closeout.md)、[本人逐AC/NFR最终汇总](evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md)、'
        '[已接受源码及构建指纹](evidence/acceptance/2.3/accepted-manifest.json)、[第二轮实际进度](evidence/sprints/sprint-2/progress.md)。'
        '以下原review/待接受记录按其当时状态保留，当前以本节及接受决定为准。\n\n')
    (ROOT / 'README.md').write_bytes(readme.encode() + before['README.md'])

    decision = ('\n\n## D-202 2026-12-02 A明确接受故事2.3并保留Git测试债务\n\n'
        '- **用户原话**：“' + QUOTE + '”。在最终验收汇总之后正式接受，未另述理由，不把AI分析写成A理由。\n'
        '- **时刻**：接受后首次显式时钟观测为' + accepted_observed_at + '；准确消息时刻/个人工时缺测不补造，成功done记录另见acceptance-decision.json。\n'
        '- **结果**：' + common + '\n'
        '- **证据及边界**：[接受决定](evidence/acceptance/2.3/acceptance-decision.json)、[收口](evidence/acceptance/2.3/closeout.md)、'
        '[最终汇总](evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md)。15项本人检查与机器/NFR证据分别核对；'
        'M05先无另一目标条、补核后编号3，M09原反馈时仍未通过、补正获批后核对，原历史全部保留、不编造原因。'
        '适用后端623/前端336/两模式及重启沿同字节证据复用，本次不假报重跑套件，不将接受等同老师验收或外部价值证明。\n')
    assert b'## D-202 ' not in before['decision-log.md']
    (ROOT / 'decision-log.md').write_bytes(before['decision-log.md'] + decision.encode())

    progress_name = 'evidence/sprints/sprint-2/progress.md'
    progress = ('\n## 2026-12-02 故事2.3接受后轻量核对（D-202）\n\n'
        '- ' + common + '\n'
        '- 项目20条162点范围保持，当前12条86点接受、剩8条76点；首轮十条68点不重算。'
        '点数不换算个人工时、速度或剩余容量保证。课程期限未定、每天投入浮动，S2-D5和2.4闭环及实际收尾复核继续保留。\n'
        '- 当前共享段E1-R1/R2/R3已按2.3适用范围验证，真实终态/更新/服务器维护及E1-R4角色流程仍按对应故事接续。'
        'R1—R3实际指引和环境交接落实，M05/M09补核历史保留，效果未另外征集，不自动关闭。\n'
        '- 接受后首次时钟观测为' + accepted_observed_at + '，非消息准确时刻/工时；[接受收口](../../acceptance/2.3/closeout.md)。'
        '本次不宣布第二轮或史诗完成，不启动2.4。\n')
    (ROOT / progress_name).write_bytes(before[progress_name] + progress.encode())

    plan_name = '_bmad-output/implementation-artifacts/sprint-plan.md'
    plan_bytes = before[plan_name]
    heading = '# 两冲刺计划 v1.0（已批准）'.encode()
    insert = heading + ('\n\n**最新实际进度（D-202，2026-12-02）**：' + common +
        '见[2.3收口](../../evidence/acceptance/2.3/closeout.md)及[第二轮实际进度](../../evidence/sprints/sprint-2/progress.md)。'
        '不改原批准v1/v1.1的范围、顺序或验收；下方旧记录保持其原时点。').encode()
    assert heading in plan_bytes
    (ROOT / plan_name).write_bytes(plan_bytes.replace(heading, insert, 1))
    context_name = '_bmad-output/implementation-artifacts/epic-2-context.md'
    marker = '## 当前状态接续（2026-12-01，D-200）'.encode()
    context_add = ('## 当前状态接续（2026-12-02，D-202）\n\n'
        '2.3已明确接受并done，2.1—2.3现均done；累计12条86点，2.4及后续仍backlog。'
        'Git原六项未执行/D22-01 medium/defer保留；当前共享/身份联动符合当期证据，未来终态/维护/角色仍待对应故事。'
        '见[2.3收口](../../evidence/acceptance/2.3/closeout.md)。本次不启动2.4；下方旧状态按历史接续。\n\n').encode()
    assert marker in before[context_name]
    (ROOT / context_name).write_bytes(before[context_name].replace(marker, context_add + marker, 1))
    prep_name = '_bmad-output/implementation-artifacts/preparation-tasks.md'
    (ROOT / prep_name).write_bytes(before[prep_name] + ('\n\n2026-12-02 D-202收口：' + common +
        '接受后首次时钟观测' + accepted_observed_at + '；入口evidence/acceptance/2.3/acceptance-decision.json及closeout.md。\n').encode())
    metrics_name = 'evidence/metrics.csv'
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator='\n')
    metric = dict.fromkeys(fieldnames, '')
    metric.update(story_id='2.3', condition='非实验', started_at=read(EVIDENCE / 'preflight-baseline.json')['observed_at'],
        accepted_at=accepted_observed_at, first_review_result='通过',
        evidence_paths='evidence/acceptance/2.3/closeout.md;evidence/acceptance/2.3/acceptance-decision.json;evidence/reviews/2.3/round-01/report.md;evidence/acceptance/2.3/manual-session-01/feedback.json;evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md',
        notes='D-202明确接受并保留Git六项未执行/D22-01 medium/defer；本故事5点、累计12条86点。独立首评通过0待修，本人15项及M05/M09差异补核保留，原待接受材料不改。623后端/336前端/两模式重启沿已评审同字节证据，人工操作不计并发或完整NFR。时间为工具观测代理，消息/聊天ID/个人工时等待缺测空；实验A未结算，不补造返工零值，不Git写入或开始2.4。')
    writer.writerow(metric)
    (ROOT / metrics_name).write_bytes(before[metrics_name] + (b'' if before[metrics_name].endswith(b'\n') else b'\n') + buffer.getvalue().encode())

    done_observed_at = now()
    accepted = dict(story_id='2.3', title='查看服务器各成员计划与当前联系信息', story_points=5, status='done', decision_id='D-202',
        user_quote=QUOTE, accepted_at=accepted_observed_at, accepted_at_is_first_clock_observation_after_acceptance=True,
        accepted_exact_message_at=None, done_recorded_at=done_observed_at,
        time_scope='接受及done均为工具观测代理，不是精确消息/点击时刻或工时；done在状态文档写入后记录。',
        baseline_commit=BASELINE, head=BASELINE, branch='main', product_state='未提交工作区；源码和构建与独立评审同字节',
        manual_feedback='evidence/acceptance/2.3/manual-session-01/feedback.json',
        acceptance_summary='evidence/acceptance/2.3/manual-session-01/final-acceptance-summary.md',
        human_checks_passed=[x['id'] for x in feedback['checks']], preserved_supplements=['M05', 'M09'],
        independent_review='evidence/reviews/2.3/round-01/report.md', independent_review_result='通过，0待修',
        accepted_story_count=12, accepted_points=86, sprint_2_accepted_stories=2, sprint_2_accepted_points=18,
        remaining_stories=8, remaining_points=76, approved_sprint_2_points=94, project_scope_points=162,
        retained_debt=dict(D22_01='medium/defer，A明确保留', git_original_six_executed=False, unexecuted_count=6, fixed_0006_probe_collision_resolved=False),
        experiment_a=dict(observation_until='2026-12-07T19:56:03+08:00', settled=False),
        next_story_started=False, git_stage_commit_push_executed=False, personal_database_used=False,
        personal_credentials_read=False, real_mail_sent_this_phase=0, teacher_acceptance=None, external_value_confirmed=None,
        active_minutes=None, external_wait_minutes=None)
    write_json(EVIDENCE / 'acceptance-decision.json', accepted)
    write_json(EVIDENCE / 'accepted-manifest.json', dict(story_id='2.3', status='done', baseline=BASELINE, head=BASELINE, branch='main',
        accepted_first_clock_observed_at=accepted_observed_at, done_recorded_at=done_observed_at,
        source_of_verified_fingerprints='evidence/acceptance/2.3/delivery/manifest.json',
        source_files=delivery['source_files'], build_files=delivery['build_files'], protected=delivery['protected'],
        git_index_sha256=sha(index), independent_review_report_sha256=sha(ROOT / 'evidence/reviews/2.3/round-01/report.md'),
        final_manual_summary_sha256=sha(EVIDENCE / 'manual-session-01/final-acceptance-summary.md')))

    chunks = []
    for name in documents:
        old = before[name].decode('utf-8').replace('\r\n', '\n')
        current = (ROOT / name).read_text(encoding='utf-8')
        chunks.append('diff --git a/' + name + ' b/' + name + '\n')
        chunks.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name))
    (HERE / 'status-documents.patch').write_text(''.join(chunks), encoding='utf-8', newline='\n')
    for name, digest in originals.items(): assert sha(ROOT / name) == digest, name
    for group in ['source_files', 'build_files', 'protected']:
        for item in delivery[group]: assert sha(ROOT / item['path']) == item['sha256'], item['path']
    assert sha(index) == delivery['git_index_sha256'] and not git('diff', '--cached', '--name-only')
    statuses = (ROOT / documents[2]).read_text(encoding='utf-8')
    assert statuses.count(': done') == 12 and '2-4-确认结束本人登记并保留原记录: backlog' in statuses
    assert 'status: done' in (ROOT / spec_name).read_text(encoding='utf-8')
    assert frozen == (ROOT / spec_name).read_text(encoding='utf-8').split('<frozen-after-approval', 1)[1].split('</frozen-after-approval>')[0]
    write_json(HERE / 'verification.json', dict(observed_at=now(), head=BASELINE, branch='main',
        source_files_unchanged=len(delivery['source_files']), build_files_unchanged=len(delivery['build_files']),
        protected_unchanged=len(delivery['protected']), original_evidence_unchanged=len(originals),
        git_index_unchanged=True, staged_diff_empty=True, story_status='done', spec_status='done',
        done_story_count=12, accepted_points=86, remaining_points=76, next_story_backlog=True,
        tests_rerun_this_phase=False, accepted_frozen_block_unchanged=True,
        documents_after={name: sha(ROOT / name) for name in documents},
        accepted_decision_sha256=sha(EVIDENCE / 'acceptance-decision.json'),
        accepted_manifest_sha256=sha(EVIDENCE / 'accepted-manifest.json')))
    print(json.dumps(dict(story='2.3', status='done', accepted_first_clock_observed_at=accepted_observed_at,
        done_recorded_at=done_observed_at, accepted_stories=12, accepted_points=86, remaining_stories=8, remaining_points=76,
        source_unchanged=True, index_unchanged=True, old_evidence_unchanged=True), ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
