"""按A明确接受同步2.5文档状态；只读验证产品/既有证据，不执行Git写操作。"""
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
BASE = ROOT / 'evidence/acceptance/2.5'
ACCEPTED = '2026-12-03T11:26:09+08:00'
sys.path.insert(0, str(ROOT / 'scripts'))
from update_registration_manual import workspace, own_process
from verify_usage_registration_runtime import state


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                          text=True, encoding='utf-8', check=True).stdout.rstrip('\r\n')


def save(path, data):
    assert not path.exists(), str(path)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def add_text(path, text, prepend=False):
    target = ROOT / path
    old = target.read_bytes()
    data = text.encode('utf-8')
    target.write_bytes(data + old if prepend else old + data)


def replace_once(path, old, new):
    target = ROOT / path
    data = target.read_bytes()
    old, new = old.encode('utf-8'), new.encode('utf-8')
    assert data.count(old) == 1, (path, old)
    target.write_bytes(data.replace(old, new, 1))


def frozen(data):
    return re.search(rb'<frozen-after-approval[\s\S]*?</frozen-after-approval>', data).group(0)


assert not (BASE / 'acceptance-decision.json').exists()
manifest = read('evidence/acceptance/2.5/repair-01/delivery/manifest.json')
session = read('evidence/acceptance/2.5/manual-session-01/session-manifest.json')
review = read('evidence/reviews/2.5/round-02/review-manifest.json')
resolution = read('evidence/reviews/2.5/round-02/finding-resolution.json')
assert any(r['id'] == 'R25-01' and r['status'] == 'closed' for r in resolution['resolutions'])
assert resolution['new_product_findings'] == []
assert git('rev-parse', 'HEAD') == manifest['head']
assert git('branch', '--show-current') == 'main'
assert sha(ROOT / '.git/index') == manifest['git_index_sha256']
assert not git('diff', '--cached', '--name-only')
for group in ['source_files', 'build_files', 'protected', 'source_changes', 'repair_increment']:
    for item in manifest[group]:
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
for item in session['files'] + review:
    assert sha(ROOT / item['path']) == item['sha256'], item['path']
for name, fingerprint in manifest['patches'].items():
    assert sha(BASE / 'repair-01/delivery' / name) == fingerprint
isolated = workspace(True)
assert own_process(isolated) is None
business = state(isolated)
assert business == read('evidence/acceptance/2.5/manual-session-01/batch-05-feedback.json')['machine_before_restart']
spec = '_bmad-output/implementation-artifacts/spec-2-5-update-own-plan.md'
sprint = '_bmad-output/implementation-artifacts/sprint-status.yaml'
epic = '_bmad-output/implementation-artifacts/epic-2-context.md'
deferred = '_bmad-output/implementation-artifacts/deferred-work.md'
progress = 'evidence/sprints/sprint-2/progress.md'
changed_documents = [spec, sprint, epic, deferred, progress, 'README.md', 'decision-log.md', 'evidence/metrics.csv', 'evidence/issues.csv']
before = {path: sha(ROOT / path) for path in changed_documents}
spec_before = (ROOT / spec).read_bytes()
sprint_before = (ROOT / sprint).read_bytes()
log = (ROOT / 'decision-log.md').read_text(encoding='utf-8')
assert max(map(int, re.findall(r'^## D-(\d+)\b', log, re.M))) == 204
assert 'status: in-review' in spec_before.decode('utf-8')
assert '2-5-更新本人计划并按规则说明延期: review' in sprint_before.decode('utf-8')
save(HERE / 'preflight.json', dict(observed_at=now(), accepted_at_proxy=ACCEPTED,
     head=manifest['head'], branch='main', source_build_protected_equal=True,
     original_manual_files_unchanged=len(session['files']), review_files_unchanged=len(review),
     git_index_sha256=sha(ROOT / '.git/index'), cached_diff_empty=True,
     process=None, business_unchanged=True, documents_before=before))

common = ('A在最终验收汇总后明确接受故事2.5（D-205）。M01—M15当前适用人工检查反馈齐备，'
          '原评审round-02独立通过并关闭R25-01，无新增待修产品问题；首轮“需修改”及全部失败/修复/复测历史保留。'
          '原生/规格done，本故事8点，累计14条102点；第二轮接受4条34点，剩6条60点。'
          'Git原六项未执行、D22-01 medium/defer/open、未来服务器修正/停用启用/管理关闭及角色/E1-R4/全系统义务继续。'
          'R1—R3继续in-progress，实验A观察至2026-12-07T19:56:03+08:00，未结算。'
          '本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持；虚构服务已停止。'
          '不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.6，不宣布第二轮或史诗结束。')
replace_once(spec, 'status: in-review', 'status: done')
add_text(spec, '\n\n## 正式接受接续（2026-12-03，D-205）\n\n' + common + '\n\n'
         '[接受决定](../../evidence/acceptance/2.5/acceptance-decision.json)、'
         '[接受收口](../../evidence/acceptance/2.5/closeout.md)、'
         '[已接受源码/构建指纹](../../evidence/acceptance/2.5/accepted-manifest.json)。'
         '此前review/接受空及首评未勾选项保留历史时点，冻结块不改；本次不重跑同字节产品套件。\n')
replace_once(sprint, '  2-5-更新本人计划并按规则说明延期: review', '  2-5-更新本人计划并按规则说明延期: done')
old_stamp = re.search(r'^last_updated: "[^"]+"', sprint_before.decode('utf-8'), re.M).group(0)
replace_once(sprint, old_stamp, 'last_updated: "' + datetime.now(timezone(timedelta(hours=8))).strftime('%m-%d-%Y %H:%M') + '"')
add_text(sprint, '\n# 2026-12-03 D-205：A明确接受2.5，原生/规格done，累计14条102点；第二轮4条34点、剩6条60点。\n'
         '# R25-01由原评审round-02关闭；Git六项未执行/D22-01 open、R1—R3及未来联动保留。\n'
         '# 实验A仍观察至2026-12-07T19:56:03+08:00，未结算；不暂存提交推送，不开始2.6，史诗/回顾字段保持。\n'
         '# 证据：evidence/acceptance/2.5/acceptance-decision.json及closeout.md；此前review注释保留历史。\n')
replace_once(epic,
             '当前2.1—2.4已接受，2.5经D-204批准规格并实施自检后停review，待独立评审/人工接受；累计13条94点，剩7条68点。',
             '当前2.1—2.5已接受；2.5经独立复验、本人检查及D-205明确接受后done，累计14条102点，剩6条60点。2.6未开始。')
add_text(epic, '\n\n## 2.5正式接受接续（D-205，2026-12-03）\n\n' + common + '\n\n'
         '2.4 AC08更新/结束两序已由2.5实际业务路径及独立技术证据补齐，旧R不伤新N。'
         '精确悬挂/竞争/晚响应不是A普通点击验证；见[接受收口](../../evidence/acceptance/2.5/closeout.md)。\n')
add_text(deferred, '\n\n## 2.5接受后的债务接续（D-205，2026-12-03）\n\n'
         '故事2.5已明确接受并done；R25-01由原评审round-02独立关闭。'
         '**Git六项仍未执行，D22-01仍medium/defer/open，固定0006_probe重号未修**；不因接受或指纹一致关闭。'
         '未来服务器修正/停用启用/管理关闭、角色/E1-R4及全系统义务继续对应故事；本次不开发2.6。'
         '[接受收口](../../evidence/acceptance/2.5/closeout.md)。\n')
add_text(progress, '\n\n## 2026-12-03 故事2.5正式接受与轻量核对（D-205）\n\n' + common + '\n\n'
         '接受后首次显式时钟观测`' + ACCEPTED + '`，不是消息准确时刻或个人工时。'
         '[接受收口](../../acceptance/2.5/closeout.md)、[最终逐AC汇总原件](../../acceptance/2.5/manual-session-01/final-acceptance-summary.md)。'
         'M05额外两次合法同值保存导致版本增加按实际保留；M12补答及M13技术/人工界限清楚。'
         '本轮4/10条34/94点仅是已批准第二轮范围中的接受量，不折算工时、速度或剩余容量保证；'
         '剩余2.6/2.7/2.8/3.1/3.2/3.3共6条60点均未启动。'
         'S2-D5及第二轮收尾复核继续，不伪造会议、改进效果或工时数据。\n')
add_text('README.md', '# 当前：故事2.5已接受并同步done，累计14条102点\n\n' + common + '\n\n'
         '[正式接受与保留事项](evidence/acceptance/2.5/closeout.md)、'
         '[接受决定](evidence/acceptance/2.5/acceptance-decision.json)、'
         '[逐AC最终汇总原件](evidence/acceptance/2.5/manual-session-01/final-acceptance-summary.md)、'
         '[已接受源码/构建指纹](evidence/acceptance/2.5/accepted-manifest.json)、'
         '[第二轮进度](evidence/sprints/sprint-2/progress.md)。'
         '以下review/待接受记录均为历史时点，以本接受接续为当前状态；不覆盖旧汇总和评审原件。\n\n', prepend=True)
add_text('decision-log.md', '\n\n## D-205 2026-12-03 A明确接受故事2.5\n\n'
         '- **用户原话**：`明确接受故事2.5”`。消息末尾引号按原文保留，接受意图明确；未另述理由。\n'
         '- **时刻**：接受后首次显式工具时钟观测`' + ACCEPTED + '`；不是准确消息时刻、个人工时或点击时间。\n'
         '- **结果及边界**：' + common + '\n'
         '- **证据**：[接受决定](evidence/acceptance/2.5/acceptance-decision.json)、'
         '[收口](evidence/acceptance/2.5/closeout.md)、'
         '[最终逐AC汇总原件](evidence/acceptance/2.5/manual-session-01/final-acceptance-summary.md)。'
         'M01—M15按实际反馈记录，精确竞争/悬挂/晚响应引用原独立技术证据。'
         '人工接受不等于教师验收或现实外部价值；历史来源限制与未执行项保持。\n')

def append_csv(path, row):
    target = ROOT / path
    fields = next(csv.reader(io.StringIO(target.read_text(encoding='utf-8-sig'))))
    output = io.StringIO(newline='')
    csv.DictWriter(output, fieldnames=fields, lineterminator='\n').writerow(row)
    old = target.read_bytes()
    target.write_bytes(old + (b'' if old.endswith(b'\n') else b'\n') + output.getvalue().encode('utf-8'))

assert not any(row['story_id'] == '2.5' for row in csv.DictReader(io.StringIO((ROOT / 'evidence/metrics.csv').read_text(encoding='utf-8-sig'))))
append_csv('evidence/metrics.csv', dict(story_id='2.5', condition='非实验',
           started_at='2026-12-03T01:06:28.043157+08:00', accepted_at=ACCEPTED,
           first_review_result='需修改',
           evidence_paths='evidence/acceptance/2.5/acceptance-decision.json;evidence/acceptance/2.5/closeout.md;evidence/acceptance/2.5/manual-session-01/PROGRESS.md;evidence/reviews/2.5/round-01/report.md;evidence/reviews/2.5/round-02/report.md',
           notes=common + ' 时间为工具观测代理；准确聊天ID/消息数/工时等待/PC及ADR完整汇总缺测空，不以单个发现推定全量。首轮需修改不回填为通过，done前修复不计done后返工，实验A不结算。'))
assert not any(row['event_id'] == 'R25-01' for row in csv.DictReader(io.StringIO((ROOT / 'evidence/issues.csv').read_text(encoding='utf-8-sig'))))
append_csv('evidence/issues.csv', dict(event_id='R25-01', story_id='2.5',
           issue_type='首轮medium/P2旧忙碌跨目标阻塞',
           description='旧PATCH或原IDGET悬挂期间切服务器，旧busy继续阻塞新目标更新/结束/创建/核对',
           review_id='2.5-round-01', evidence_path='evidence/reviews/2.5/round-01/report.md;evidence/reviews/2.5/round-01/findings.json',
           resolution='原评审round-02独立复验通过并关闭，无新增待修；本次只补登记，不代关',
           retest_evidence='evidence/reviews/2.5/round-02/report.md;evidence/reviews/2.5/round-02/finding-resolution.json',
           notes='同一事件，不重复计缺陷或done后返工。准确发现/关闭时刻未提供则空；正式PC/ADR去重汇总未完成不补0。首轮需修改、修前失败、修复及重测全保留；历史来源限制按round-02报告，不推定首轮统计归属。'))

assert frozen((ROOT / spec).read_bytes()) == frozen(spec_before)
sprint_after = (ROOT / sprint).read_text(encoding='utf-8')
story_rows = re.findall(r'^  (\d-\d-[^:]+): (\S+)', sprint_after, re.M)
assert len(story_rows) == 20
assert sum(value == 'done' for _, value in story_rows) == 14
assert sum(value == 'backlog' for _, value in story_rows) == 6
assert '  2-6-修正原服务器名称或识别说明并保留登记关联: backlog' in sprint_after
assert (ROOT / sprint).read_bytes().split(b'action_items:', 1)[1].startswith(sprint_before.split(b'action_items:', 1)[1])
done_time = now()
decision = dict(story_id='2.5', title='更新本人计划并按规则说明延期', story_points=8,
                status='done', decision_id='D-205', user_quote='明确接受故事2.5”',
                accepted_at=ACCEPTED, accepted_at_is_first_clock_observation_after_acceptance=True,
                accepted_exact_message_at=None, done_recorded_at=done_time,
                time_scope='accepted_at为接受后首次显式工具时钟代理，done为文档同步后观测；非消息精确时刻/工时',
                baseline_commit=manifest['head'], head=manifest['head'], branch='main',
                product_state='已复验并人工接受的未提交故事2.5工作区，源码构建同字节',
                manual_feedback='evidence/acceptance/2.5/manual-session-01/PROGRESS.md',
                acceptance_summary='evidence/acceptance/2.5/manual-session-01/final-acceptance-summary.md',
                independent_review='evidence/reviews/2.5/round-02/report.md',
                independent_review_result='R25-01已由原评审独立关闭，0新增待修；首轮需修改保持',
                accepted_story_count=14, accepted_points=102, sprint_2_accepted_stories=4,
                sprint_2_accepted_points=34, remaining_stories=6, remaining_points=60,
                retained_debt=dict(git_original_six_executed=False, D22_01='medium/defer/open', fixed_0006_probe_collision_resolved=False),
                experiment_a=dict(observation_until='2026-12-07T19:56:03+08:00', settled=False),
                R1_R2_R3_status='in-progress，第二轮回顾复核，不新增效果评价',
                next_story_started=False, git_stage_commit_push_executed=False,
                personal_database_used=False, personal_credentials_read=False, real_mail_sent_this_phase=0,
                autodl_operations=0, active_minutes=None, external_wait_minutes=None,
                teacher_acceptance=None, external_value_confirmed=None)
save(BASE / 'acceptance-decision.json', decision)
closeout = ('# 故事2.5已接受收口\n\n'
            'A阅读[最终逐AC验收汇总原件](manual-session-01/final-acceptance-summary.md)后明确回复（原文）：\n\n'
            '> 明确接受故事2.5”\n\n' + common + '\n\n'
            '接受后首次显式时钟观测`' + ACCEPTED + '`，同步done工具观测`' + done_time + '`；'
            '不是消息准确时刻或个人工时。末尾引号保持原文，不影响明确接受。\n\n'
            '[接受决定](acceptance-decision.json)、[已接受源码及构建指纹](accepted-manifest.json)、'
            '[逐批本人记录](manual-session-01/PROGRESS.md)、[最终只读核对](manual-session-01/final-readonly-audit.json)、'
            '[原评审复验](../../reviews/2.5/round-02/report.md)、[本次文档核对](closeout-01/final-audit.json)。\n\n'
            '原人工汇总/进度及其session-manifest保持接受前字节，不把历史“等待接受”改成提前接受。'
            'M05两次额外合法同值保存引起版本增加按实际保留；M12取消/确认/共享移除和B显示新2已补答；'
            'M13普通切换不冒称悬挂，M14重启及M15停止符合。精确竞争/悬挂/晚响应和权限/CSRF/回滚/身份维护引用独立技术证据。\n\n'
            '本次只复核同字节源码/构建/原证据/终态及文档状态，不重跑产品测试套件。原评审实际4模型、437前端、131相关后端、'
            '两模式24悬挂/40晚响应及主流程/重启通过；前序创建/共享/结束专项沿repair同字节证据。'
            '完整1693行[source.patch](repair-01/delivery/source.patch)和410行[修复增量](repair-01/delivery/source-increment.patch)'
            '及[指纹](repair-01/delivery/manifest.json)保持，不复制旧故事或生成ZIP。\n\n'
            '首轮磁盘材料与评审聊天旧可见记录的来源差异按round-02报告保留；不推定归属、不重写首轮，关闭依据为本轮独立执行。'
            'R25-01在issues/metrics补登记沿同一事件；不编造准确发现/关闭时刻、PC/ADR全量、不同聊天数或工时。\n\n'
            'Git六项含临时暂存而未执行，固定0006_probe重号/D22-01仍open；指纹一致不能替代真实检出。'
            '原2.4 npm缓存保留并排除。2.4 AC08真实更新/结束两序已由2.5补齐；'
            '服务器修正、停用/启用与更新两序、管理关闭及角色链条/全系统NFR/完整恢复继续对应后续故事。'
            '系统不控制AutoDL，预计不代表实际释放。教师验收/现实外部价值未声称。\n\n'
            '第二轮原十条94点中已接受四条34点，剩2.6/2.7/2.8/3.1/3.2/3.3六条60点均未开工；'
            '点数不换算工时/速度或容量保证，S2-D5与收尾复核继续。实验A截至2026-12-07 19:56:03北京时间继续观察，不提前结算。\n')
assert not (BASE / 'closeout.md').exists()
(BASE / 'closeout.md').write_text(closeout, encoding='utf-8')

for group in ['source_files', 'build_files', 'protected']:
    for item in manifest[group]:
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
for item in session['files'] + review:
    assert sha(ROOT / item['path']) == item['sha256'], item['path']
assert sha(ROOT / '.git/index') == manifest['git_index_sha256']
assert not git('diff', '--cached', '--name-only')
assert own_process(isolated) is None and state(isolated) == business
accepted_manifest = {key: manifest[key] for key in ['baseline', 'head', 'branch', 'source_files', 'build_files', 'protected', 'patches']}
accepted_manifest.update(observed_at=now(), story_status='done', acceptance_decision='D-205',
                         source_delivery='evidence/acceptance/2.5/repair-01/delivery/manifest.json',
                         index_sha256=manifest['git_index_sha256'],
                         scope='已接受产品源码/依赖/构建/保护原字节；差异仍引用repair交付，文档状态增量单列，不复制源码或旧证据',
                         manual_manifest_path='evidence/acceptance/2.5/manual-session-01/session-manifest.json',
                         manual_manifest_sha256=sha(BASE / 'manual-session-01/session-manifest.json'))
save(BASE / 'accepted-manifest.json', accepted_manifest)
document_paths = changed_documents + ['evidence/acceptance/2.5/acceptance-decision.json', 'evidence/acceptance/2.5/closeout.md', 'evidence/acceptance/2.5/accepted-manifest.json']
for relative in [spec, 'README.md', 'decision-log.md', epic, deferred, progress, 'evidence/acceptance/2.5/closeout.md']:
    target = ROOT / relative
    text = target.read_text(encoding='utf-8')
    section = text if relative == 'evidence/acceptance/2.5/closeout.md' else text.split('D-205')[-1]
    for link in re.findall(r'\]\(([^)]+)\)', section):
        if '://' not in link and '#' not in link:
            resolved = target.parent / link
            if resolved == HERE / 'final-audit.json':
                continue
            assert resolved.exists(), (relative, link)
audit = dict(observed_at=now(), decision='D-205', story_status='done', accepted_story_count=14,
             accepted_points=102, remaining_stories=6, remaining_points=60,
             source_count=len(manifest['source_files']), build_count=len(manifest['build_files']),
             protected_count=len(manifest['protected']), manual_fingerprints_unchanged=len(session['files']),
             review_fingerprints_unchanged=len(review), frozen_block_unchanged=True,
             git_index_unchanged=True, cached_diff_empty=True, process=None, business_unchanged=True,
             native_sync='按已加载bmad-build/sync-sprint-status.md直接同步目标键/last_updated，保持注释结构；父史诗、回顾、行动不改',
             all_other_story_states_unchanged=True, other_epic_retrospective_action_states_unchanged=True,
             product_tests_rerun=False, experiment_a_settled=False, next_story_started=False,
             git_stage_commit_push=False, original_cache_excluded='evidence/reviews/2.4/round-01/empty-npm-config/cache/',
             documents=[dict(path=path, before_sha256=before.get(path), size=(ROOT / path).stat().st_size,
                             sha256=sha(ROOT / path)) for path in document_paths])
save(HERE / 'final-audit.json', audit)
print(json.dumps(dict(decision='D-205', status='done', done_recorded_at=done_time,
                     accepted_story_count=14, accepted_points=102, remaining_stories=6,
                     remaining_points=60, source_build_protected_unchanged=True,
                     original_manual_review_unchanged=True, process=None,
                     git_index_unchanged=True, cached_diff_empty=True), ensure_ascii=False, indent=2))
