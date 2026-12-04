"""记录A明确接受3.2；只同步六份文档，核对并保留原交付/人工/评审证据。"""
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
ACCEPT = OUT.parent
TZ = timezone(timedelta(hours=8))
BASELINE = '323820e704002d5b372215d0295cd0c61606a21c'
ACCEPTED_AT = '2026-12-04T18:18:32+08:00'
DOCS = [
    'README.md',
    '_bmad-output/implementation-artifacts/epic-3-context.md',
    '_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md',
    '_bmad-output/implementation-artifacts/sprint-status.yaml',
    'decision-log.md',
    'evidence/sprints/sprint-2/progress.md',
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return path.read_bytes().decode('utf-8-sig')


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value.encode('utf-8'))


def dump(path, value):
    save(path, json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotePath=false', *args], cwd=ROOT,
        env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'), text=True, encoding='utf-8').strip()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    assert not (ACCEPT/'acceptance-decision.json').exists(), '已有接受决定，拒绝覆盖'
    protect = json.loads(read(ACCEPT/'manual-session-01/pre-acceptance-protection.json'))
    pending = json.loads(read(ACCEPT/'manual-session-01/pending-acceptance.json'))
    assert pending['manual_checks_completed'] == pending['manual_checks_total'] == 15
    assert pending['human_acceptance'] is None and pending['new_pending_product_issues'] == 0
    assert sha(ACCEPT/'manual-session-01/final-acceptance-summary.md') == pending['summary_sha256']
    assert git('rev-parse', 'HEAD') == BASELINE and git('branch', '--show-current') == 'main'
    assert not git('diff', '--cached', '--name-only')
    assert sha(ROOT/'.git/index') == protect['index_sha256']
    for path, expected in protect['review_files_sha256'].items():
        assert sha(ROOT/path) == expected, path
    for item in protect['source_files'] + protect['build_files']:
        assert sha(ROOT/item['path']) == item['sha256'], item['path']
    initial = json.loads(read(ACCEPT/'before-state.json'))
    for path, expected in initial['existing_untracked_sha256'].items():
        assert sha(ROOT/path) == expected, path
    workspace = Path(protect['workspace'])
    assert sha(workspace/'instance/app.sqlite3') == protect['database_sha256']
    sys.path.insert(0, str(ROOT/'scripts'))
    from administration_demotion_manual import own_process, fingerprint
    assert own_process(workspace) is None
    for folder in ['backend/app', 'backend/migrations', 'frontend/dist']:
        assert fingerprint(ROOT, folder) == fingerprint(workspace, folder)
    decision_text = read(ROOT/'decision-log.md')
    assert max(map(int, re.findall(r'^## D-(\d+)\b', decision_text, re.M))) == 217
    spec_path = ROOT/DOCS[2]
    sprint_path = ROOT/DOCS[3]
    spec = read(spec_path)
    sprint = read(sprint_path)
    story_key = '3-2-降级管理员并立即收回管理权-保留成员能力'
    assert sprint.count('  '+story_key+': review') == 1
    assert spec.count("status: 'in-review'") == 1
    frozen = re.search(r'<frozen-after-approval\b.*?</frozen-after-approval>', spec, re.S).group()
    paths = {p for p in git('ls-files').splitlines() if (ROOT/p).is_file()}
    for folder in ['evidence/acceptance/3.2', 'evidence/reviews/3.2']:
        paths.update(p.relative_to(ROOT).as_posix() for p in (ROOT/folder).rglob('*') if p.is_file())
    before_hashes = {p: sha(ROOT/p) for p in sorted(paths)}
    db_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in
        (ROOT/'.analysis').glob('review-isolated-administration-demotion-manual-*/instance/app.sqlite3')}
    for path in DOCS:
        target = OUT/'before'/path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/path).read_bytes())
    dump(OUT/'before-audit.json', dict(observed_at=datetime.now(TZ).isoformat(), passed=True,
        head=BASELINE, branch='main', index_sha256=protect['index_sha256'], staged=[],
        protected_files=before_hashes, database_files=db_hashes,
        source_files_checked=302, build_files_checked=3, review_files_checked=607,
        excluded_existing_files_checked=17, manual_service_stopped=True))

    now = datetime.now(TZ)
    summary = (
        'A在逐AC最终验收汇总后明确“接受故事3.2”（D-218）。M01—M15及M13分段补查完成，'
        '原评审round-02已独立关闭R32-01，新增待修产品问题0项；首评需修改/open及全部失败、'
        '澄清、补查原件保留。原生/规格done，本故事13点，累计19条149点；第二轮接受9条81点，'
        '剩3.3一条13点，仍backlog且未开始。Git六项未执行、D22-01 medium/defer/open、'
        'O26-01 open/root-cause-unknown、R1—R3 in-progress及真实交接/归属周期/E1-R4余段/'
        '完整F7/最终全系统义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。'
        '当前甲ID2 active/member、auth_version1、demotion_seq2，登记5/version1未结束；'
        '长资料ID4在补查明确任命后取消降级，仍admin/demotion_seq0，唯一head ID1/version1保持。'
        '虚构副本已停服、数据库保留；仅文档状态收口，源码/构建/规则/迁移/锁/Git索引保持。'
        '不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不自动关闭史诗/冲刺/回顾。'
    )
    links = ('[接受决定](evidence/acceptance/3.2/acceptance-decision.json)、'
        '[接受收口](evidence/acceptance/3.2/closeout.md)、'
        '[逐AC原汇总](evidence/acceptance/3.2/manual-session-01/final-acceptance-summary.md)、'
        '[本人结果及差异](evidence/acceptance/3.2/manual-session-01/manual-results.md)、'
        '[原评审独立复验](evidence/reviews/3.2/round-02/report.md)')
    readme = read(ROOT/'README.md')
    save(ROOT/'README.md', '# 当前：故事3.2已明确接受并done，累计19条149点\n\n' + summary +
        '\n\n' + links + '。以下旧阶段段落及原交付材料保留历史，以本段和当前接受记录为准。\n\n' + readme)
    save(spec_path, spec.replace("status: 'in-review'", "status: 'done'", 1) +
        '\n\n## 正式接受收口（2026-12-04，D-218）\n\n' + summary +
        '\n\n[接受决定](../../evidence/acceptance/3.2/acceptance-decision.json)、'
        '[收口](../../evidence/acceptance/3.2/closeout.md)、'
        '[完整逐AC汇总](../../evidence/acceptance/3.2/manual-session-01/final-acceptance-summary.md)。'
        '冻结规格意图保持原字节；以上开发/修复阶段review、人工空及问题open为当时历史，不回写。\n')
    updated = sprint.replace('  '+story_key+': review', '  '+story_key+': done', 1)
    updated = re.sub(r'^last_updated: .*$', 'last_updated: "'+now.strftime('%m-%d-%Y %H:%M')+'"', updated, count=1, flags=re.M)
    save(sprint_path, updated + '\n# 2026-12-04 D-218：3.2本人15/15及M13补查、原评审关闭R32-01、最终汇总后明确接受，done。\n'
        '# 累计19条149点，第二轮9条81点；只剩3.3/13点backlog。史诗/回顾/冲刺未关闭。\n'
        '# Git六项/D22-01/O26-01/R1—R3和未来交接/全系统义务保持；实验A至2026-12-07 19:56:03 +08:00继续观察。\n')
    epic = ROOT/DOCS[1]
    save(epic, read(epic) + '\n\n## 当前接受状态（2026-12-04，D-218；接续前述历史）\n\n' + summary +
        '\n\nE1-R4任命和降级真实联动已完成适用验收；真实head交接及归属周期仍留3.3，'
        '本次接受不自动授权3.3。\n\n[接受收口](../../evidence/acceptance/3.2/closeout.md)、'
        '[接受决定](../../evidence/acceptance/3.2/acceptance-decision.json)。\n')
    save(ROOT/'decision-log.md', decision_text + '\n\n## D-218 2026-12-04 A明确接受故事3.2\n\n'
        '- **用户原话**：“接受故事3.2”；在15项本人操作及M13必要补查、逐AC最终验收汇总展示后明确接受，未另述理由。\n'
        '- **时刻**：接受后首次显式时钟工具观测`'+ACCEPTED_AT+'`，仅为接受记录代理；不是消息/点击精确时刻或工时。\n'
        '- **结果及边界**：' + summary + '\n- **证据**：' + links + '。等待接受/null及原失败记录不回填，本次决定另存。\n'
        '- **真实性**：本次仅文档状态收口及指纹/停服核对，不重跑同字节测试。开发995全套/64专项/去重999与最终999仅收集、'
        '首评实际999全量、第二轮同字节复用分别保留。复验前端583/构建、两模式Edge/重启及精确悬挂/改密证据沿原报告；'
        '普通人工点击不冒称时序竞争，缺测CSS尺寸/工时不补造；接受不等同全系统、教师门禁或外部价值。\n')
    progress = ROOT/DOCS[5]
    save(progress, read(progress) + '\n\n## 2026-12-04 故事3.2明确接受并done（D-218）\n\n' + summary +
        '\n\n第二轮10条94点已接受9条81点；累计19/20条149/162点，剩3.3/13点。'
        '首轮10条68点不重算，不据点数推工时/容量或自动开始交接。R1—R3按三项一批、版本/角色前置、'
        '独立复验和返回落实；M13确有澄清补查，不代评满意度/零重复或关闭改进行动。\n\n'
        '接受后首次显式时钟观测`'+ACCEPTED_AT+'`，非消息精确时刻。'
        '[接受决定](../../acceptance/3.2/acceptance-decision.json)、[收口](../../acceptance/3.2/closeout.md)、'
        '[逐AC原汇总](../../acceptance/3.2/manual-session-01/final-acceptance-summary.md)。'
        '原开发995/64/仅收集999、首评实际999全量及复验同字节复用不改写；本次不重跑产品套件。\n')

    decision = dict(story='3.2', title='降级管理员并立即收回管理权，保留成员能力', accepted=True,
        user_quote='接受故事3.2', user_exact_message_at=None, accepted_at=ACCEPTED_AT,
        accepted_at_basis='用户明确接受后首次显式工具时钟观测代理，非消息/点击精确时刻或工时',
        status_synced_at=now.isoformat(), decision='D-218', baseline=BASELINE, branch='main',
        story_points=13, native_status='done', spec_status='done', human_checks_passed=15,
        human_checks_total=15, formal_ac_count=17, human_rechecks=['M13分段确认任命及降级窗口取消补查'],
        independent_review='原首评需修改；原评审round-02通过，有保留项；R32-01独立closed，新增待修产品问题0',
        ac_evidence='evidence/acceptance/3.2/manual-session-01/final-acceptance-summary.md',
        manual_feedback='evidence/acceptance/3.2/manual-session-01/manual-results.md',
        review_report='evidence/reviews/3.2/round-02/report.md',
        counts=dict(accepted_stories=19, accepted_points=149, remaining_stories=1, remaining_points=13,
            sprint_2_accepted_stories=9, sprint_2_accepted_points=81),
        retained_items=['Git六项未执行；D22-01 medium/defer/open，检出/旧库启动/未来迁移门禁未放行',
            'O26-01 open/root-cause-unknown，重现继续按原要求取证', 'R1—R3 in-progress，效果不代评',
            '3.3真实交接/归属周期/E1-R4余段/完整F7/最终全系统FR/NFR和运行交付义务',
            '首评需修改/open、修前/中间失败、M13差异/不确定/补查历史保留'],
        experiment_A_observe_until='2026-12-07T19:56:03+08:00', experiment_A_settled=False,
        source_and_build_changed=False, original_evidence_rewritten=False, manual_service_stopped=True,
        final_registration_id=5, final_registration_version=1, final_head_id=1, final_head_version=1,
        product_tests_rerun=False, backend_full_999_executed_this_closeout=False,
        backend_full_999_basis='独立首评实际执行；修复和round-02同字节复用，本次未执行或收集',
        personal_database_used=False, personal_credentials_read=False, real_mail_attempts=0,
        autodl_operations=0, git_staged_committed_or_pushed=False, started_3_3=False,
        epic_statuses_changed=False, sprint_closed=False, teacher_acceptance_or_external_value_claimed=False)
    dump(ACCEPT/'acceptance-decision.json', decision)
    closeout = '''# 故事3.2正式接受收口

SUMMARY

接受后首次显式工具时钟观测为`TIME`，只作接受记录代理，不是消息/点击精确时刻或工时；同步时刻见[接受决定](acceptance-decision.json)。

## 验收依据与历史

[逐AC原汇总](manual-session-01/final-acceptance-summary.md)包含17项正式AC的全部适用映射；[15项本人操作及M13补查](manual-session-01/manual-results.md)已获实际反馈。正常降级确认/取消、唯一head保护、原会话收管理权、P01确认/关闭/键盘、免密码成员继续、原资料及登记保持、重启完成。原登记3由本人更新后主动结束，新登记5/version1未结束，不把这些主动业务变化归因降级。精确悬挂/晚响应/焦点和密码重置不误走免密码继续，引用原评审两模式技术证据，不用普通点击冒充。

[首评](../../reviews/3.2/round-01/report.md)仍为需修改，[原评审复验](../../reviews/3.2/round-02/report.md)独立关闭R32-01，新待修0。首评实际后端999项全量通过；修复/复验后端113份同字节复用。本次未执行/收集后端，也未重跑前端。原开发995全套+64专项（60重跑/4新增）去重999及最终999仅收集保持。复验实际前端583/构建、另8项模型、两模式各9组ack/各1原反例/各1真实改密悬挂、完整降级各16组及各自重启、原改密两模式/重启，按原报告分列，不跨类累加。

M13初次笼统反馈与未任命长目标状态差异、A说明取消及记不清、首次核对断言失败均保留；只分段补查M13，明确任命长资料ID4后打开降级窗口并取消，最终仍admin/demotion_seq0。没有推断首次经过或认定产品故障，其余14项未重做。原汇总/pending记录的等待接受/null是当时状态，当前接受另存，不回填旧件。

## 基线、完整差异与文档增量

真实HEAD/基线为`BASELINE`，分支main，标题`feat: appoint active members as administrators`。故事和修复仍是未提交工作区，不冒称上传或核验远端。最新完整源码差异、新增全文和修复增量/指纹沿[fix-001交付](../../reviews/3.2/fix-001/delivery/manifest.json)，四份patch原件不覆盖；原acceptance交付保留为修前历史。

本次仅修改README、规格/冲刺状态、史诗缓存、decision-log及第二轮进度六份文档。精确收口增量见[documents-increment.patch](closeout-01/documents-increment.patch)，当前接受文件指纹见[accepted-manifest.json](accepted-manifest.json)，[最终核对](closeout-01/final-audit.json)记录保护结果。只保存六份文档修前副本，无ZIP或重复源码封存。

302源码/3构建、607评审文件、全部原3.2人工/开发证据、项目规则/锁/迁移及17份既有排除项接受前后保持。Git索引仍`d4ac459df101a3643aa1b6964df42234109727f66fb314059a39c86779315564`，暂存为空。人工副本`.analysis/review-isolated-administration-demotion-manual-20261204T095058408953Z`已停服，同版源码/构建和数据库保持；旧副本保留。虚构库/秘密不复制到交付，不读个人库或凭据。

## 保留义务

- Git六项未执行；D22-01 medium/defer/open，固定0006_probe重号未修，真实检出/旧库启动/未来升级门禁未放行；指纹不替代实测。
- O26-01 open/root-cause-unknown，历史间歇核实异常未宣称解决；重现继续采集context网络/HTTP/解析、request_id和生命周期，不记录秘密或自动重放。
- 3.3真实唯一head交接/归属周期、E1-R4交接余段、完整F7、最终全系统FR/NFR及运行交付继续。3.2已接受的真实任命→降级/成员保留段不再算尚未开发；未来义务也不提前计通过。
- R1—R3仍in-progress，不代评效果；实验A观察至北京时间2026-12-07 19:56:03，不提前结算或补缺测工时。
- 史诗/回顾/冲刺未关闭，3.3保持backlog。本次无Git暂存提交推送、个人库/个人凭据、真实邮件或AutoDL操作；接受不等于教师门禁/现实外部价值。

后续新任务从根AGENTS.md完整加载规则主文，接续本接受记录与正式契约；本次不自动开始3.3。
'''
    save(ACCEPT/'closeout.md', closeout.replace('SUMMARY', summary).replace('TIME', ACCEPTED_AT).replace('BASELINE', BASELINE))
    diff = []
    for path in DOCS:
        old = read(OUT/'before'/path).splitlines(keepends=True)
        new = read(ROOT/path).splitlines(keepends=True)
        diff.extend(difflib.unified_diff(old, new, fromfile='a/'+path, tofile='b/'+path))
    save(OUT/'documents-increment.patch', ''.join(diff))

    changed = [p for p, digest in before_hashes.items() if sha(ROOT/p) != digest]
    assert set(changed) == set(DOCS), changed
    assert re.search(r'<frozen-after-approval\b.*?</frozen-after-approval>', read(spec_path), re.S).group() == frozen
    after_sprint = read(sprint_path)
    old_status = dict(re.findall(r'^  ([^\s:#]+): ([\w-]+)$', sprint, re.M))
    new_status = dict(re.findall(r'^  ([^\s:#]+): ([\w-]+)$', after_sprint, re.M))
    assert [k for k in old_status if old_status[k] != new_status[k]] == [story_key]
    assert len([k for k,v in new_status.items() if re.match(r'^\d-\d-', k) and v=='done']) == 19
    assert new_status['3-3-向现有有效管理员移交唯一主管理员职责']=='backlog'
    for item in protect['source_files'] + protect['build_files']:
        assert sha(ROOT/item['path']) == item['sha256'], item['path']
    for path, expected in protect['review_files_sha256'].items():
        assert sha(ROOT/path) == expected, path
    for path, expected in initial['existing_untracked_sha256'].items():
        assert sha(ROOT/path) == expected, path
    assert all(sha(ROOT/p) == d for p,d in db_hashes.items())
    assert own_process(workspace) is None
    assert sha(ROOT/'.git/index') == protect['index_sha256'] and not git('diff','--cached','--name-only')
    assert git('rev-parse','HEAD') == BASELINE and git('branch','--show-current') == 'main'
    audit = dict(observed_at=datetime.now(TZ).isoformat(), passed=True,
        expected_document_changes=DOCS, actual_document_changes=changed, protected_files_checked=len(before_hashes),
        unexpected_protected_changes=[], source_files_checked=302, build_files_checked=3, review_files_checked=607,
        exclusions_checked=17, source_and_build_unchanged=True, all_prior_evidence_unchanged=True,
        frozen_spec_unchanged=True, exactly_one_story_transition=True, story_status='done', spec_status='done',
        accepted_stories=19, accepted_points=149, sprint_2_accepted_stories=9, sprint_2_accepted_points=81,
        remaining_stories=1, remaining_points=13, story_3_3='backlog', human_checks=15, formal_ac_count=17,
        head=BASELINE, branch='main', index_sha256=protect['index_sha256'], staged_paths=[],
        manual_service_stopped=True, manual_database_unchanged=True, old_manual_databases_unchanged=True,
        product_tests_rerun=False, git_write_operations=False, started_3_3=False, experiment_A_settled=False)
    dump(OUT/'final-audit.json', audit)
    files = DOCS + [p.relative_to(ROOT).as_posix() for p in ACCEPT.rglob('*')
        if p.is_file() and (p.parent == OUT or p.name in ['acceptance-decision.json','closeout.md'])]
    dump(ACCEPT/'accepted-manifest.json', dict(observed_at=datetime.now(TZ).isoformat(), baseline=BASELINE,
        branch='main', decision='D-218', status='done', source_delivery_manifest='evidence/reviews/3.2/fix-001/delivery/manifest.json',
        source_delivery_manifest_sha256=sha(ROOT/'evidence/reviews/3.2/fix-001/delivery/manifest.json'),
        original_summary_sha256=pending['summary_sha256'], source_and_build_unchanged=True,
        index_sha256=protect['index_sha256'], files=[dict(path=p,size=(ROOT/p).stat().st_size,sha256=sha(ROOT/p)) for p in sorted(set(files))],
        document_before_copies=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for p in sorted((OUT/'before').rglob('*')) if p.is_file()],
        exclusions=initial['exclusions'], format='仅文档收口增量及接受证据，无递归ZIP/源码重复封存；本清单不包含自身'))
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
