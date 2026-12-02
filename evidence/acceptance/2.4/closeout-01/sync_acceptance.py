"""按A明确接受同步文档；保留既有证据，只读核对产品/索引，不运行业务写入。"""
import csv
from datetime import datetime, timedelta, timezone
import difflib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
BASE = ROOT / 'evidence/acceptance/2.4'
ACCEPTED = '2026-12-03T00:29:40+08:00'
QUOTE = '接受故事2.4'
sys.path.insert(0, str(ROOT / 'scripts'))
import end_registration_manual as manual


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def save(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8').strip()


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def main():
    assert not (OUT / 'preflight.json').exists(), '不能覆盖既有收口轮次'
    manifest = read('evidence/acceptance/2.4/repair-01/delivery/manifest.json')
    final = read('evidence/acceptance/2.4/manual-session-01/finalcheck.json')
    feedback = read('evidence/acceptance/2.4/manual-session-01/feedback.json')
    assert feedback['all_applicable_manual_checks_feedback_received']
    assert final['user_terminal_matches'] and final['process'] is None
    assert git('rev-parse', 'HEAD') == manifest['baseline'] == final['head']
    assert git('branch', '--show-current') == 'main'
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute(): index = ROOT / index
    assert sha(index.read_bytes()) == manifest['git_index_sha256']
    assert not git('diff', '--cached', '--name-only')
    for group in ['source_files', 'build_files', 'protected']:
        assert all(sha((ROOT / e['path']).read_bytes()) == e['sha256'] for e in manifest[group]), group
    assert manual.own_process(manual.workspace()) is None
    # 现有人工/评审材料全部只读取指纹，不回填待接受历史。
    evidence_before = {}
    for folder in [BASE, ROOT / 'evidence/reviews/2.4']:
        for p in folder.rglob('*'):
            if p.is_file() and OUT not in p.parents:
                evidence_before[p.relative_to(ROOT).as_posix()] = sha(p.read_bytes())
    names = ['README.md', 'decision-log.md', 'evidence/metrics.csv', 'evidence/issues.csv',
        '_bmad-output/implementation-artifacts/sprint-status.yaml',
        '_bmad-output/implementation-artifacts/spec-2-4-end-own-registration.md',
        '_bmad-output/implementation-artifacts/sprint-plan.md',
        '_bmad-output/implementation-artifacts/epic-2-context.md',
        'evidence/sprints/sprint-2/progress.md']
    before = {name: (ROOT / name).read_bytes() for name in names}
    specname = names[5]
    oldspec = before[specname].decode('utf-8')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', oldspec).group()
    assert re.search(r'^status: in-review\s*$', oldspec, re.M)
    statusname = names[4]
    oldstatus = before[statusname].decode('utf-8')
    assert '2-4-确认结束本人登记并保留原记录: review' in oldstatus
    assert max(map(int, re.findall(r'^## D-(\d+)', before['decision-log.md'].decode('utf-8'), re.M))) == 202
    save('evidence/acceptance/2.4/closeout-01/preflight.json', dict(observed_at=now(),
        head=final['head'], branch='main', index_sha256=sha(index.read_bytes()),
        product_manifest='evidence/acceptance/2.4/repair-01/delivery/manifest.json',
        before_document_sha256={n: sha(b) for n, b in before.items()},
        preserved_evidence=evidence_before, frozen_block_sha256=sha(frozen.encode('utf-8')),
        user_quote=QUOTE, first_clock_observation_after_acceptance=ACCEPTED))
    summary = ('A在最终验收汇总后明确“接受故事2.4”（D-203）。M01—M15本人反馈齐备，'
        'R24-01由原评审round-02独立关闭，无新增待修；首轮需修改及全部失败历史保留。'
        '原生/规格done，本故事8点，累计13条94点；第二轮接受3条26点，剩7条68点。'
        'Git原六项未执行、D22-01 medium/defer未关闭，未来真实更新/停用启用/角色联动继续。'
        '实验A观察至2026-12-07T19:56:03+08:00，未结算最终返工数。'
        '完整使用闭环检查及R1—R3实际效果反馈接续中，尚未完成，不自动关闭行动。'
        '本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持，隔离服务已停止。'
        '不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.5；史诗/回顾字段保持。')
    stamp = now()
    newstatus = oldstatus.replace('2-4-确认结束本人登记并保留原记录: review',
        '2-4-确认结束本人登记并保留原记录: done', 1)
    newstatus = re.sub(r'^last_updated:.*$', 'last_updated: "' + datetime.now(timezone(timedelta(hours=8))).strftime('%m-%d-%Y %H:%M') + '"', newstatus, flags=re.M)
    newstatus += '\n# 2026-12-03 D-203：2.4经独立复验、本人检查及明确接受后done，累计13条94点。\n# Git六项/D22-01及未来义务保留；闭环/R1—R3检查接续中，不开始2.5。\n# 证据：evidence/acceptance/2.4/acceptance-decision.json与closeout.md；原待接受注释保留历史。\n'
    (ROOT / statusname).write_text(newstatus, encoding='utf-8')
    newspec = re.sub(r'^status: in-review\s*$', 'status: done', oldspec, count=1, flags=re.M)
    newspec += '\n## 正式接受接续（2026-12-03，D-203）\n\n' + summary + '\n\n[接受决定](../../evidence/acceptance/2.4/acceptance-decision.json)、[收口](../../evidence/acceptance/2.4/closeout.md)、[最终逐AC汇总](../../evidence/acceptance/2.4/final-acceptance-summary.md)。上方review/待复验/验收空为历史时点，冻结块保持原文，不倒填旧材料。\n'
    assert re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', newspec).group() == frozen
    (ROOT / specname).write_text(newspec, encoding='utf-8')
    readme = before['README.md'].decode('utf-8')
    readme = readme.replace('# 当前：故事2.4首评需修改，R24-01修复待原评审复验', '# 故事2.4修复待原评审复验（历史）', 1)
    (ROOT / 'README.md').write_text('# 当前：故事2.4已接受并同步done，累计13条94点\n\n' + summary +
        '\n\n[正式接受及保留事项](evidence/acceptance/2.4/closeout.md)、[逐AC最终汇总](evidence/acceptance/2.4/final-acceptance-summary.md)、[已接受源码指纹](evidence/acceptance/2.4/accepted-manifest.json)、[接受后完整使用闭环及改进检查](evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.md)。以下各段保持原时点，由本接受接续。\n\n' + readme, encoding='utf-8')
    addition = '\n\n## 2026-12-03 故事2.4正式接受接续（D-203）\n\n' + summary + '\n\n接受后首次时钟观测`' + ACCEPTED + '`，非消息准确时刻或工时；[接受收口](../../acceptance/2.4/closeout.md)。点数不折算工时或容量，第二轮/史诗尚未结束。\n'
    p = ROOT / 'evidence/sprints/sprint-2/progress.md'
    p.write_text(p.read_text(encoding='utf-8') + addition, encoding='utf-8')
    for name, link in [('_bmad-output/implementation-artifacts/sprint-plan.md', '../../evidence/acceptance/2.4/closeout.md'),
                       ('_bmad-output/implementation-artifacts/epic-2-context.md', '../../evidence/acceptance/2.4/closeout.md')]:
        p = ROOT / name
        p.write_text('> 当前接续（2026-12-03，D-203）：' + summary + '\n> [接受收口](' + link + ')。下方为历史背景或原批准计划，不修改其范围。\n\n' + p.read_text(encoding='utf-8'), encoding='utf-8')
    p = ROOT / 'decision-log.md'
    p.write_text(p.read_text(encoding='utf-8') + '\n\n## D-203 2026-12-03 A明确接受故事2.4\n\n'
        '- **用户原话**：“接受故事2.4”（消息以粗体显示）；未另述理由。\n'
        '- **时刻**：接受后首次显式时钟观测`' + ACCEPTED + '`，非消息准确时刻/个人工时。\n'
        '- **结果及边界**：' + summary + '\n'
        '- **证据**：[接受决定](evidence/acceptance/2.4/acceptance-decision.json)、[收口](evidence/acceptance/2.4/closeout.md)、[最终逐AC汇总](evidence/acceptance/2.4/final-acceptance-summary.md)。不以本人接受代替教师验收或外部价值，不回写首轮通过。\n', encoding='utf-8')
    # CSV按原BOM/字段读取；既有行逐字段保持，缺失的2.4汇总在接受时补登，不倒称先前已记。
    for name in ['evidence/metrics.csv', 'evidence/issues.csv']:
        raw = before[name]
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
        fields = reader.fieldnames
        rows = list(reader)
        original = [dict(r) for r in rows]
        if name.endswith('metrics.csv'):
            assert not any(r['story_id'] == '2.4' for r in rows)
            r = dict.fromkeys(fields, '')
            r.update(story_id='2.4', condition='非实验',
                started_at=read('evidence/acceptance/2.4/preflight-baseline.json')['observed_at'],
                accepted_at=ACCEPTED, first_review_result='需修改', pc_violation_count='2',
                evidence_paths='evidence/acceptance/2.4/acceptance-decision.json;evidence/acceptance/2.4/closeout.md;evidence/reviews/2.4/round-01/report.md;evidence/reviews/2.4/round-02/report.md;evidence/acceptance/2.4/manual-session-01/feedback.json',
                notes=summary + ' 本行在接受时补登记，started_at为原基线工具观测代理。首评R24-01关联PC-08/13两对，不重复计缺陷；会话ID/ADR统计/分钟及done后返工缺测留空，不预填0。')
            rows.append(r)
        else:
            assert not any(r['event_id'] == 'R24-01' for r in rows)
            for pc in ['PC-08', 'PC-13']:
                r = dict.fromkeys(fields, '')
                r.update(event_id='R24-01', story_id='2.4', issue_type='首轮medium/P2晚响应及未知结果恢复缺陷',
                    rule_or_adr_id=pc, description='结束POST或原IDGET晚失败在目标切换返回后回填孤立未知、缺原ID入口并阻塞新登记',
                    review_id='2.4-round-01', evidence_path='evidence/reviews/2.4/round-01/report.md',
                    resolution='原评审round-02独立复验按原编号关闭，无新增待修；本聊天仅补登',
                    resolved_at=read('evidence/reviews/2.4/round-02/final-state.json')['observed_at'],
                    retest_evidence='evidence/reviews/2.4/round-02/report.md;evidence/reviews/2.4/round-02/matrix-audit.json',
                    notes='同一R24-01事件分别关联PC-08/13，不计两个独立缺陷；2026-12-03接受时补登。首次发现准确时刻缺测空，resolved_at为原复验最终工具观测。接受前修复，不计done后返工。')
                rows.append(r)
        assert rows[:len(original)] == original
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\r\n')
        writer.writeheader(); writer.writerows(rows)
        (ROOT / name).write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + stream.getvalue().encode('utf-8'))
    done_at = now()
    decision = dict(story_id='2.4', title='确认结束本人登记并保留原记录', story_points=8,
        status='done', decision_id='D-203', user_quote=QUOTE, accepted_at=ACCEPTED,
        accepted_at_is_first_clock_observation_after_acceptance=True, accepted_exact_message_at=None,
        done_recorded_at=done_at, time_scope='接受为首次显式时钟观测；done为状态同步后工具观测，不是消息准确时刻或工时',
        baseline_commit=manifest['baseline'], head=manifest['head'], branch='main',
        product_state='已独立复验源码及构建，未提交工作区',
        manual_feedback='evidence/acceptance/2.4/manual-session-01/feedback.json',
        acceptance_summary='evidence/acceptance/2.4/final-acceptance-summary.md',
        independent_review='evidence/reviews/2.4/round-02/report.md',
        independent_review_result='R24-01由原评审关闭，无新增待修；首轮仍需修改',
        accepted_story_count=13, accepted_points=94, sprint_2_accepted_stories=3,
        sprint_2_accepted_points=26, remaining_stories=7, remaining_points=68,
        retained_debt=dict(git_original_six_executed=False, D22_01='medium/defer，未关闭', fixed_0006_probe_collision_resolved=False),
        experiment_a=dict(observation_until='2026-12-07T19:56:03+08:00', settled=False),
        complete_usage_loop_check='in-progress，待A反馈', R1_R2_R3_effectiveness_feedback=None,
        next_story_started=False, git_stage_commit_push_executed=False,
        personal_database_used=False, personal_credentials_read=False, real_mail_sent_this_phase=0,
        autodl_operations=0, active_minutes=None, external_wait_minutes=None, teacher_acceptance=None,
        external_value_confirmed=None)
    save('evidence/acceptance/2.4/acceptance-decision.json', decision)
    accepted_manifest = {k: manifest[k] for k in ['baseline', 'head', 'branch', 'source_files', 'build_files', 'protected', 'patches']}
    accepted_manifest.update(observed_at=done_at, story_status='done', acceptance_decision='D-203',
        source_delivery='evidence/acceptance/2.4/repair-01/delivery/manifest.json',
        index_sha256=sha(index.read_bytes()), scope='已接受产品源码/依赖、构建与保护字节；文档增量单列，不复制源码封存')
    save('evidence/acceptance/2.4/accepted-manifest.json', accepted_manifest)
    (BASE / 'closeout.md').write_text('# 故事2.4已接受收口\n\nA在阅读[最终逐AC验收汇总](final-acceptance-summary.md)后明确回复：\n\n> 接受故事2.4\n\n' + summary + '\n\n'
        '接受后首次显式时钟观测`' + ACCEPTED + '`，同步done工具观测`' + done_at + '`；均不是消息准确时刻/个人工时。'
        '[接受决定](acceptance-decision.json)、[已接受源码指纹](accepted-manifest.json)、[本人实际反馈](manual-session-01/feedback.json)、[最终只读核对](manual-session-01/finalcheck.json)、[原评审复验](../../reviews/2.4/round-02/report.md)。'
        '所有旧review/待接受材料、首评需修改及失败记录保留，不改写历史；人工检查后的核对脚本引号误判与修正重测也保留于manual-session-01/final-status-check.json。\n\n'
        '本次复用已验证同字节技术证据，没有重跑产品套件。首评R24-01对应PC-08/13两个event+PC对，在度量/问题表补登记；同一缺陷不重复计，首轮结果仍需修改。会话ID、ADR统计及工时缺测留空。\n\n'
        'Git六项排除的实际影响与固定0006_probe重号、未来完整索引检出义务见最终汇总；保护指纹一致不能替代该验证。真实更新/结束两序、修正、停用/启用/恢复及角色联动继续各故事接续，非全系统FR/NFR已通过。实验A不结算最终次数。\n\n'
        '接受后按[完整使用闭环与改进检查](../../sprints/sprint-2/usage-loop-checkpoint-2.4.md)接续，复用刚完成同版本真实业务证据，由A评价实际结果和R1—R3效果。当前只开始检查，尚无检查点反馈，不关闭行动、不宣布第二轮或史诗完成。\n', encoding='utf-8')
    checkpoint = ROOT / 'evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.md'
    checkpoint.write_text('# 2.4正式接受后的完整使用闭环与R1—R3检查（进行中）\n\n'
        '触发：D-203，A明确接受2.4之后另行接续。不是重填人工验收、S2-D5会议或第二轮回顾；尚未收到本检查点实际反馈。\n\n'
        '目录仍为`D:\\UserData\\Documents\\ChatGPT\\软件工程项目`，已有开发聊天；当前隔离服务已停止。本批核对刚完成的真实操作和同版本技术证据，不运行新命令或重建环境；真实库、邮件、AutoDL均不操作。\n\n'
        '已存在的链：真实API/CLI准备管理员及清单→甲从清单进入服务器→甲乙分别登记→第三成员共享查看及当前联系→甲取消/确认结束原1→共享移除1且乙2保持→甲新建3/原ID核对1→撤销/重申/重审后归属和终态保持→同库重启后核对→限定停止。原1/4为self，甲3及乙2未结束。准备阶段和精确竞争/晚响应引用原技术证据，不冒称A亲手执行了管理员准备或并发。\n\n'
        '技术边界：旧请求不能影响3，未知仍按原ID核对且不自动重放由round-02独立矩阵补足；正常收尾仅核对资源释放提示，系统不控制/检测/证明真实释放。真实计划更新、停用启用、角色和全系统完整恢复尚未具备，留对应故事。\n\n'
        '第一批待A回答（最多三项）：\n\n'
        '1. C01完整使用闭环：根据以上实际流程，现在能否完成“找到目标→登记→查看他人计划/联系→结束本人登记→必要时新登记”？有没有缺少或难以理解的步骤？仅评价当前已交付范围，不推定现实外部价值。\n'
        '2. R1指引清晰度：相较第一轮，目录/窗口、账号、具体动作、预期及不符反馈是否更清楚？可答更清楚/差不多/更不清楚，并指出具体一步。\n'
        '3. R2准备及补查负担：版本预检、复用隔离副本、提前点击确认后的顺序接续、按影响复用证据，是否减少了准备或重复检查负担？可答减少/差不多/增加，并按实际感受说明。\n\n'
        '收到这批实际反馈后，再单独询问R3目录聊天交接负担并处理实际遗漏；四项反馈齐备后才形成检查点结论。R1—R3保持in-progress并在第二轮回顾再次检查，不把操作符合推定为效率改善，不补造工时或0次返工。\n', encoding='utf-8')
    save('evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.json', dict(story_acceptance='D-203',
        started_after_acceptance=True, status='in-progress', reused_manual_evidence='evidence/acceptance/2.4/manual-session-01/feedback.json',
        feedback=[], pending=['C01', 'R1', 'R2', 'R3'], current_batch=['C01', 'R1', 'R2'],
        completed_at=None, effects_confirmed=None, new_commands_required=False))
    # 最终收口验证与本轮文档精确增量；不重新生成/覆盖旧源码交付。
    assert all(sha((ROOT / p).read_bytes()) == expected for p, expected in evidence_before.items())
    for group in ['source_files', 'build_files', 'protected']:
        assert all(sha((ROOT / e['path']).read_bytes()) == e['sha256'] for e in manifest[group])
    assert sha(index.read_bytes()) == manifest['git_index_sha256'] and not git('diff', '--cached', '--name-only')
    done_keys = re.findall(r'^  (\d-\d-[^:\n]+): done\s*$', newstatus, re.M)
    assert len(done_keys) == 13 and '2-5-更新本人计划并按规则说明延期: backlog' in newstatus
    assert newstatus.count('    status: in-progress') == 3
    created = ['evidence/acceptance/2.4/acceptance-decision.json', 'evidence/acceptance/2.4/accepted-manifest.json',
        'evidence/acceptance/2.4/closeout.md', 'evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.md',
        'evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.json']
    patch = []
    for name in names + created:
        left = before.get(name, b'').decode('utf-8-sig')
        right = (ROOT / name).read_text(encoding='utf-8-sig')
        patch.extend(difflib.unified_diff(left.splitlines(keepends=True), right.splitlines(keepends=True),
            fromfile='a/' + name if name in before else '/dev/null', tofile='b/' + name))
    (OUT / 'documents-increment.patch').write_text(''.join(patch), encoding='utf-8')
    save('evidence/acceptance/2.4/closeout-01/verification.json', dict(observed_at=now(),
        head=manifest['head'], branch='main', story_status='done', spec_status='done',
        done_story_count=13, accepted_points=94, sprint_2_accepted_points=26, remaining_points=68,
        next_story_backlog=True, R1_R2_R3_status='in-progress', usage_loop_feedback_pending=True,
        product_groups_unchanged={g: len(manifest[g]) for g in ['source_files', 'build_files', 'protected']},
        previous_evidence_unchanged=len(evidence_before), frozen_block_unchanged=True,
        index_sha256=sha(index.read_bytes()), staged_diff_empty=True, tests_rerun_this_phase=False,
        documents_after={n: sha((ROOT / n).read_bytes()) for n in names + created},
        doc_patch_scope='相对本次接受同步前已存在文档原字节的精确增量；新增文档含全文，不覆盖旧交付'))
    files = [ROOT / n for n in names + created] + list(OUT.iterdir())
    files = sorted(set(p for p in files if p.is_file()))
    save('evidence/acceptance/2.4/closeout-01/final-manifest.json', dict(observed_at=now(),
        scope='本次接受文档及本轮证据指纹，不递归封存、不复制源码/旧材料',
        head=manifest['head'], files=[dict(path=p.relative_to(ROOT).as_posix(), size=p.stat().st_size,
        sha256=sha(p.read_bytes())) for p in files]))
    print(json.dumps(dict(decision='D-203', story_status='done', accepted_story_count=13,
        accepted_points=94, sprint_2_accepted_points=26, remaining_points=68,
        previous_evidence_preserved=len(evidence_before), product_unchanged=True,
        index_unchanged=True, next_story_started=False, usage_loop_feedback_pending=True), ensure_ascii=False))


if __name__ == '__main__':
    main()
