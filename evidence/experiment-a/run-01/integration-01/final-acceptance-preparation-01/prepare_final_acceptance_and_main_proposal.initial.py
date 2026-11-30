"""记录最后三项本人反馈、汇总22项AC，并生成尚未应用的主线变更提案。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from contextlib import closing
import csv
import difflib
import hashlib
import io
import json
import shutil
import sqlite3
import subprocess

ROOT=Path(__file__).resolve().parent.parent
MAIN=Path('D:/UserData/Documents/ChatGPT/软件工程项目')
MANUAL=ROOT/'integration/manual-session-01'
PUBLIC=MAIN/'evidence/experiment-a/run-01/integration-01'
FEEDBACK=MANUAL/'evidence/manual-session-01'
FINAL=PUBLIC/'final-acceptance-preparation-01'
PROPOSAL=ROOT/'coordinator/main-application-proposal-01'
REVIEW=ROOT/'integration-copy-review/project'
COMMIT='7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'

def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def inside(root,name):
    root=root.resolve();p=(root/name).resolve()
    assert p.is_relative_to(root) and p!=root,name
    cursor=p
    while cursor!=root:
        assert not cursor.is_symlink() and not cursor.is_junction(),str(cursor)
        cursor=cursor.parent
    return p
def verify(root,item):
    b=inside(root,item['path']).read_bytes()
    assert sha(b)==item['sha256'],item['path']
    if 'bytes' in item:assert len(b)==item['bytes'],item['path']
    return b
def copy(src,dst):
    assert not dst.exists(),str(dst)
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    assert dst.read_bytes()==src.read_bytes()
def git(*args):
    result=subprocess.run(['git',*args],cwd=MAIN,capture_output=True,text=True,encoding='utf-8',check=True)
    return result.stdout.strip()

assert not FINAL.exists() and not PROPOSAL.exists(),'不覆盖已生成的汇总或提案'
FINAL.mkdir(parents=True);PROPOSAL.mkdir(parents=True)
recorded=now()
head=git('rev-parse','HEAD');assert head==COMMIT
index=git('diff','--cached','--name-only');assert index==''
status=git('status','--porcelain=v1','--untracked-files=normal')
products=load(MANUAL/'PRODUCT-MANIFEST.json')
baseline=load(REVIEW/'baseline/SOURCE-MANIFEST.json')
standards=load(MANUAL/'STANDARD-MANIFEST.json')
assert len(products)==134 and len(baseline)==111 and len(standards)==202
for item in products:
    assert verify(MANUAL,item)==verify(REVIEW,item)
    verify(ROOT/'integration/project/evidence/integration/copy-closeout-01/product-snapshot',item)
for item in standards:verify(MANUAL,item)
for item in baseline:verify(MAIN,item)
for item in baseline:verify(REVIEW/'baseline/code',item)

# 对刚才的真实本人反馈续写；实际操作时间和精确反馈到达时刻缺测留空。
results_path=FEEDBACK/'manual-results.json'
copy(results_path,FINAL/'before-last-three-manual-results.json')
results=load(results_path)
replies={'M-66R':'M-66R：符合实际情况','M-67':'M-67：符合实际情况','M-68':'M-68：符合实际情况'}
actuals={
 'M-66R':'A确认已按本批指引操作，新主管能力说明显示、旧句移除，Lab_主管/有效成员/主管理员保持，符合。仅head分支为本次本人观察，admin分支接续独立源码复核。',
 'M-67':'A确认已按本批指引只读核对重启后Lab_甲：ID2/资料版本7、原长平台账号及末尾含【结束】的长课题组、原邮箱保持，符合；未要求编辑或保存。',
 'M-68':'A确认已按本批指引在新密码登录乙窗口刷新，当前联系人查询/新邮箱、原4项已启用版本1清单及普通成员无新增管理入口保持，符合。'}
for item in results['checks']:
    if item['id'] in replies:
        assert item['result'] is None
        item.update(result='pass',actual=actuals[item['id']],operator_feedback=replies[item['id']],
                    recorded_at=recorded,feedback_observed_at=None,actual_operation_at=None)
results['human_pass_count']=sum(c['result']=='pass' for c in results['checks'])
assert results['human_pass_count']==68
assert len([c for c in results['checks'] if c['result']=='inconclusive_original_attempt'])==3
assert not [c for c in results['checks'] if c['result'] is None]
results['status']='manual_checks_complete_awaiting_explicit_story_acceptance_and_main_application'
results['current_product']['new_manual_checks_completed']=True
write(results_path,results)
write(FEEDBACK/'copy-update-restart-feedback.json',dict(recorded_at=recorded,actual_operation_at=None,
      source='操作者在协调聊天逐项明确回复',operator_reply='M-66R：符合实际情况\nM-67：符合实际情况\nM-68：符合实际情况',
      checks=[c for c in results['checks'] if c['id'] in replies],human_pass_count=68,
      human_acceptance=None,accepted_points=58,old_65_checks_stay_original_product_evidence=True))
copy(FEEDBACK/'copy-update-restart-feedback.json',FINAL/'copy-update-restart-feedback.json')
copy(results_path,FINAL/'manual-results.json')
copy(results_path,PUBLIC/'manual-session-01/session/after-final-manual-feedback-results.json')
copy(FEEDBACK/'copy-update-restart-feedback.json',PUBLIC/'manual-session-01/feedback/copy-update-restart-feedback.json')

# 当前新虚构库的公开字段只读终态，密码/哈希/配置/验证码/Cookie均不读取或归档。
dbpath=(MANUAL/'runtime/baseline.sqlite3').resolve()
with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True)) as db:
    db.row_factory=sqlite3.Row
    def rows(sql):return [dict(row) for row in db.execute(sql)]
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    public={
      'accounts_public':rows('SELECT id,login_name,email,auth_version,membership_status,management_role FROM accounts ORDER BY id'),
      'target_email_public_state':rows('SELECT id,email,email_version,auth_version FROM accounts WHERE id=3')[0],
      'profiles':rows('SELECT * FROM verified_profiles ORDER BY account_id'),
      'applications':rows('SELECT account_id,status,version,proposed_platform_account,proposed_research_group,submitted_at,reviewed_at FROM membership_applications ORDER BY account_id'),
      'head':rows('SELECT * FROM administration_head'),
      'servers':rows('SELECT * FROM servers ORDER BY id')}
assert public==load(ROOT/'coordinator/copy-review-seal-and-manual-update-01/after-restart-public-state.json')
write(FINAL/'final-read-only-public-state.json',dict(recorded_at=recorded,read_only=True,database='本轮新虚构runtime/baseline.sqlite3',
      public_state=public,equal_to_post_restart_snapshot=True,human_results_source='copy-update-restart-feedback.json'))
write(FINAL/'product-manifest.json',products)
write(FINAL/'standard-manifest.json',standards)

# AC人工与机制证据明确分列；历史后端与当前新运行不混算。
history=PUBLIC/'recheck-03-independent/project/review-output/round-03'
independent=load(history/'ac-evidence-map.json')
assert len(independent)==22
closure=load(history/'finding-resolution.json')
assert closure['independently_closed'] is True and closure['status_after']=='closed'
assert load(PUBLIC/'copy-review-round-01/findings.json')['product_findings']==[]
manual_map={
 'AC-1.7-01':['M-03','M-05','M-06','M-25','M-26','M-67'],
 'AC-1.7-02':['M-04','M-10R-A','M-10R-B','M-11R','M-49'],
 'AC-1.7-03':['M-05','M-10R-A','M-10R-B','M-11R','M-25','M-26'],
 'AC-1.7-04':['M-08','M-13','M-14','M-27','M-56','M-68'],
 'AC-1.7-05':['M-09','M-37','M-47'],
 'AC-1.7-06':[],
 'AC-1.7-07':['M-45','M-46','M-47','M-48','M-49','M-50','M-51','M-52','M-53','M-55','M-56','M-57','M-58','M-59','M-61','M-62','M-63','M-64','M-65','M-66R'],
 'AC-1.7-08':['M-10R-A','M-10R-B','M-11R','M-37','M-39'],
 'AC-1.7-09':['M-09','M-28','M-31','M-32','M-34','M-35','M-37','M-38'],
 'AC-1.7-10':['M-05','M-08','M-13','M-14','M-45','M-46','M-47','M-67'],
 'AC-2.1-01':['M-17','M-18','M-19'],
 'AC-2.1-02':['M-16','M-17','M-22','M-23','M-29'],
 'AC-2.1-03':['M-21','M-22','M-23','M-24'],
 'AC-2.1-04':['M-19','M-24','M-30','M-41','M-68'],
 'AC-2.1-05':['M-07','M-20','M-42','M-43','M-44','M-48','M-50'],
 'AC-2.1-06':[],
 'AC-2.1-07':['M-41','M-42','M-43','M-44','M-61','M-62','M-63','M-64','M-65'],
 'AC-2.1-08':[],
 'AC-2.1-09':[],
 'AC-2.1-10':['M-15','M-18','M-21','M-24','M-68'],
 'AC-2.1-11':['M-23','M-28','M-29','M-30','M-31','M-32','M-33','M-34','M-35','M-36'],
 'AC-2.1-12':['M-17','M-19','M-20','M-21','M-68']}
titles={
 'AC-1.7-01':'核对后更新原关联','AC-1.7-02':'未保存/取消/失败仍用旧关联','AC-1.7-03':'输入与独立唯一','AC-1.7-04':'新旧键及当前联系方式',
 'AC-1.7-05':'当前权限/对象/CSRF','AC-1.7-06':'独立连接竞争和旧版','AC-1.7-07':'身份资格及原记录保持','AC-1.7-08':'原子性/回滚/忙碌/未知',
 'AC-1.7-09':'隐私/旧页/键盘/长文本','AC-1.7-10':'前序真实应用路径与持久化',
 'AC-2.1-01':'管理新增闭环','AC-2.1-02':'名称/说明边界','AC-2.1-03':'精确判重且不覆盖','AC-2.1-04':'有效成员发现同一目标',
 'AC-2.1-05':'读写权限及CSRF','AC-2.1-06':'同名/不同名真实并发','AC-2.1-07':'排队/撤销/重置/旧页',
 'AC-2.1-08':'回滚/忙碌/连接释放','AC-2.1-09':'提交中及未知不重放','AC-2.1-10':'加载/空/失败/只读/深链',
 'AC-2.1-11':'视觉/完整名/键盘/转义','AC-2.1-12':'迁移/持久化/两模式'}
checks={c['id']:c for c in results['checks']}
rows_out=[]
for x in independent:
    ac=x['ac'];ids=manual_map[ac]
    assert all(checks[i]['result']=='pass' for i in ids),(ac,ids)
    rows_out.append(dict(ac=ac,title=titles[ac],current_scope_assessment='当期适用断言证据支持符合，等待操作者正式接受',
       human_checks=ids,human_coverage_note='仅对应其中界面/业务观察，非整项机制均人工执行' if ids else '未要求A人为制造并发/中段故障/未知提交；按独立机制证据验收，不编造人工通过',
       independent_boundary=x['evidence_boundary'],
       independent_evidence='recheck-03-independent/project/review-output/round-03/ac-evidence-map.json',
       backend_history_evidence='first-review-01/project/review-output/round-01/report.md',
       frontend_current_evidence='copy-review-round-01/report.md',
       future_obligations=['真实登记出现后补原归属/终态与当前显示','史诗3真实任免/交接联动','完整NFR及现实采用仍后续'] if ac in ['AC-1.7-07','AC-1.7-10','AC-2.1-05','AC-2.1-07','AC-2.1-12'] else []))
write(FINAL/'ac-evidence-final.json',rows_out)
table=['| AC | 当期验收内容 | 本人操作证据 | 独立/历史机制边界 |','| --- | --- | --- | --- |']
for row in rows_out:
    table.append('| '+row['ac']+' | '+row['title']+' | '+('、'.join(row['human_checks']) or '独立机制证据；不虚填人工')+' | '+row['independent_boundary'].replace('|','／')+' |')
report='''# 1.7与2.1最终人工验收汇总（待分别明确接受）

当前：人工检查完成，尚未正式接受/未done；累计58点。主项目产品未应用，Git索引为空，无提交或推送。主线应用必须另有明确授权。

## 本次判断对象及代码状态

1.7“核对并更新成员的平台账号或课题组关联”5点、2.1“新增服务器并让有效成员在清单中找到”5点。当前外部最终产品134项：原整合F01修复已由新未参与修复聊天round03独立关闭，其后仅AccountView.vue两段能力文字同步，另经新copy-round-01独立通过。两次历史结论及全部原始首评保持。

基线为7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5。当前人工134项与独立文案复核产品及修正快照逐项同字节，202标准保持。65项人工通过对应文字修改前产品（其余133项与当前相同），新增M-66R/M-67/M-68为独立复核后新指纹补查；不能改称68项都在新指纹上全量重做。旧M-66文案观察单独保留。

## 已完成的人工与独立证据

A按批实际确认68项通过：关联修改/取消/空值/唯一冲突/新旧键/长文本，服务器新增/精确判重/说明可空/另一成员读取，三尺寸及键盘，受控离线和恢复，真实应用撤销→原账号重申→审核，换邮箱/正确当前联系，真实应用找回重置/两个旧登录清内容/新密码成功和旧密码拒绝，以及本次新文案和同库重启保持。全部数据明确虚构，邮件MockSMTP，不涉及现实人选、个人库或真实SMTP。人为故障已恢复。

原M-10—M-12首次终态版本5与预期3不同，A记不清额外保存，原次仍为原因未明、不计通过；后续M-10R-A/B、M-11R及受控单次保存M-25/26另有通过证据，不回填原次。资料中【待核对】为课题组测试文字，乙真实应用申请已approved。个人分钟/等待/准确聊天ID及实际操作时刻缺测留空。

原整合首评独立后端541通过，指定1项deselect并ignore Git暂存模块，不称全量；本次没有重跑后端。原F01独立round03专项34包含于292前端，另有两模式实际Edge/重启/晚响应；本次文案copy-round-01独立292前端及构建通过，0新产品发现。不同阶段及单位不相加。并发、CSRF、事务回滚/忙碌、响应丢失等按各自独立机制和同字节历史证据验收，不能因A手工完成普通点击就冒称这些机制由本人复演。

M-66R新文字/主管身份、M-67甲ID2版本7完整关联及原邮箱、M-68乙当前查询/新邮箱/原4项已启用版本1清单及普通权限，均由A逐项回复“符合实际情况”。最终虚构库公开字段与重启后快照相同；该只读核对是辅助，不代替本人反馈。admin分支仅有独立源码/构建证据，实际本人窗口为head分支。

## 逐项AC

下表列全1.7十项和2.1十二项。结论为当前适用范围证据支持符合、待A决定；未来实体断言仍保留。人工列仅列真实步骤，对应整项AC的机制部分仍看独立列。精确机器映射见ac-evidence-final.json。

'''+ '\n'.join(table)+'''

## 原首评与修复

X/1.7原首评通过、0需改；Y/2.1原首评需修改，原F01/F02关闭后新增F03并最终独立关闭，原各轮结论保留。整合首评F01/PC08需修改；round02技术通过但参与修复、独立性有保留，不能作独立关闭；round03才独立关闭。后续文案独立通过不覆盖这些历史，不回填X/Y PC指标或新增done后返工。当前未见未关闭需修改产品发现。

## DOD和剩余义务

| 条件 | 当前判断 |
| --- | --- |
| DOD-01 | 两故事当期适用断言有独立机制、界面及本人证据；后续实体/全系统断言分别追踪，不提前通过 |
| DOD-02 | 所有本期需修改产品问题已独立关闭；各原首评和工具错误保留 |
| DOD-03 | 外部产品、记录、逐AC及主线应用提案齐备；主线实际运行说明/正式状态在授权采用后同步 |
| DOD-04 | 本人操作完成，正式接受决定尚空；逐批符合不能替代整条接受 |
| DOD-05 | 原生两故事review、58点；主线应用/必要回归和明确接受未齐前，不标done或加点 |
| DOD-06 | 证据及未来义务已明确，接受/主线采用/观察结果继续接续 |

真实登记引入后补1.7 AC-07、2.2 AC-12、2.3 AC-06/E1-R2的归属及终态；清单修正/停用/启用和真实角色任免/降级/交接由后续故事承接。当前NFR-1仅覆盖已出现入口，NFR-2登记30轮和全FR-7/FR-11仍未完成；现实联系/跨组采用/资源事实未验证，不用虚构测试冒称。既有1.8/1.9的真实QQ历史不在本轮重做，新增两故事不新增发信能力。

主线采用仍需另授权：只应用核定40项产品增量，不覆盖实验/决策/度量记录、规则或旧证据，不带运行数据库、配置、凭据/浏览器或依赖。应用后先核验全部134产品、旧迁移/锁/规则及必要回归，失败保留且不done，全部DOD成立再按明确接受同步各5点。即使达到68点，也不自动宣布冲刺结束或开始2.2。

每故事按已批准正式接受后7日安排登记观察，未接受前起止为空；done时刻另记，若接受和done之间有等待，该段不冒充done后返工。新增需求另列，观察尚未完成不能写永久0返工。
'''
(FINAL/'final-acceptance-summary.md').write_text(report,encoding='utf-8')
write(FINAL/'acceptance-state.json',dict(recorded_at=recorded,human_checks_passed=68,original_attempts_inconclusive=3,
      original_copy_observation_preserved=True,story_acceptance={'1.7':None,'2.1':None},accepted_points=58,
      story_status={'1.7':'review','2.1':'review'},main_product_applied=False,
      observation_started_at={'1.7':None,'2.1':None},personal_minutes=None,waiting_minutes=None))

# 准确主线清单：三个版本逐项比较，只提出，不更改主项目产品。
base_map={x['path']:x for x in baseline}
new_map={x['path']:x for x in products}
assert base_map.keys()<=new_map.keys(),'本方案不含产品删除'
changes=[];diff_parts=[]
for name,item in new_map.items():
    previous=base_map.get(name)
    old_bytes=verify(MAIN,previous) if previous else b''
    if previous is None:assert not inside(MAIN,name).exists(),'新增目标已存在，必须另核冲突：'+name
    new_bytes=verify(MANUAL,item)
    if old_bytes==new_bytes:continue
    changes.append(dict(path=name,operation='modify' if previous else 'add',baseline_sha256=previous['sha256'] if previous else None,
      current_main_sha256=sha(old_bytes) if previous else None,proposed_sha256=item['sha256'],proposed_bytes=len(new_bytes),conflict=False))
    for_text=lambda b:b.decode('utf-8-sig').replace('\r\n','\n').splitlines(keepends=True)
    diff_parts.append(''.join(difflib.unified_diff(for_text(old_bytes),for_text(new_bytes),fromfile='a/'+name if previous else '/dev/null',tofile='b/'+name)))
assert len(changes)==40 and sum(x['operation']=='modify' for x in changes)==17 and sum(x['operation']=='add' for x in changes)==23
write(PROPOSAL/'product-manifest.json',products)
write(PROPOSAL/'baseline-manifest.json',baseline)
write(PROPOSAL/'apply-files.json',changes)
with (PROPOSAL/'apply-files.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(changes[0]));writer.writeheader();writer.writerows(changes)
(PROPOSAL/'product-cumulative.review-LF.diff').write_bytes(''.join(diff_parts).encode('utf-8'))
readme_before=(MAIN/'README.md').read_bytes()
readme_prefix='''# 实验A候选功能主线接续：1.7与2.1

主线已采用外部整合后经独立复核和A本人检查的134项产品版本：1.7维护原成员关联，2.1新增清单并供有效成员读取。与共同基线7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5相比新增23项、修改17项；原规则及依赖锁不变。两故事正式接受、done和点数以实际接受记录及原生sprint-status.yaml为准，主线应用本身不自动作接受或加点。

验收依据见[evidence/experiment-a/run-01/integration-01/final-acceptance-preparation-01/final-acceptance-summary.md](evidence/experiment-a/run-01/integration-01/final-acceptance-preparation-01/final-acceptance-summary.md)，逐AC、原首评/修复/独立关闭与本人记录均保留。新主线采用验证另写main-application-01，不把旧报告的数字当新执行。

迁移0006/0007仅新增服务器清单及其初始状态；复制源码不升级个人库。个人数据库仍须另有明确目标、停服、备份和授权，不能直接运行init-db。本轮实际运行仅新虚构库/MockSMTP，无真实邮件或AutoDL操作。

主线回归沿pytest公共隔离前置运行，并保留 --ignore=backend/tests/test_git_checkout.py 和 --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints；实际结果按新日志报告，不称全量。前端沿锁文件运行npm test和npm run build，使用空npm配置/独立缓存，不静默升级依赖。

未来登记归属/终态、清单后续维护、真实角色联动及完整FR/NFR仍由相应故事接续。各故事接受后7日观察尚须如实记录，不因本轮采用结束冲刺、开始下一故事或授权Git暂存提交推送。

以下各段保留其历史时点。旧“冻结/尚未实现/58点”等表述应结合上述证据和最新原生状态理解。

'''
proposed=readme_prefix.encode('utf-8')+readme_before
(PROPOSAL/'README.before.md').write_bytes(readme_before)
(PROPOSAL/'README.proposed.md').write_bytes(proposed)
readme_diff=''.join(difflib.unified_diff(readme_before.decode('utf-8-sig').replace('\r\n','\n').splitlines(keepends=True),proposed.decode('utf-8-sig').replace('\r\n','\n').splitlines(keepends=True),fromfile='a/README.md',tofile='b/README.md'))
(PROPOSAL/'README.review-LF.diff').write_bytes(readme_diff.encode('utf-8'))
proposal='''# 主线应用提案01（尚未授权、尚未实施）

## 准确范围

目标D:\\UserData\\Documents\\ChatGPT\\软件工程项目。HEAD仍为7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5，Git索引为空；当前111项基线源码全部原字节匹配，新23路径均不存在，无另起的主线产品冲突。现有未提交实验/度量/决策记录完整保留，不拷贝旧标准副本覆盖它们。

最终源为D:\\CourseLabs\\ExperimentA\\run-01\\integration\\project\\evidence\\integration\\copy-closeout-01\\product-snapshot，134项与独立文案复核及本人使用的版本一致。仅应用apply-files.csv/json列出的40项增量：修改17、新增23，不删除文件。全部134项完整指纹见product-manifest.json；文本累计稿仅供审阅，实际复制以原字节为准。

另拟在README顶部追加README.proposed.md所示完整接续，原全文原字节接在后面。AGENTS/project-context及已批准标准不改；正式接受后的故事/原生状态、接受记录、decision-log、度量接续属于后续真实结果登记，不回填旧封存或提前done。本授权不包括Git暂存/提交/推送、个人库、SMTP、AutoDL或下一故事。

## 应用及冲突处理

先重新核对HEAD、索引、111基线及40目标是否仍与本提案一致；不符时停下展示具体路径/三方差异，不覆盖用户新改动。精确备份17个旧文件及README到新的外部主线应用备份目录，再按白名单逐项复制。新增0006/0007原字节；旧0001—0005与锁不变，不重新编号或改写已应用迁移。全部134项及规则/锁/旧迁移应用后再核验。保留主项目实验材料、既有文档和索引。

原X/Y共同修改的__init__.py和styles.css已在外部整合保留双方能力，整合决策和回归有独立证据；本次主线相对基线无新冲突，不把两个重叠文件伪报为两个冲突。本次只采用已评审字节，不产生新业务实现。

## 应用后的必要验证（尚未执行）

主线源码在公共隔离前置下执行后端约定回归（保留Git测试ignore和历史迁移deselect），前端292项当前集合及构建；实际数量按新日志，不预填通过。个人配置/库/凭据/SMTP继承变量清理及防护，依赖按锁，空npm配置和新缓存；不调用主项目个人业务服务或直接init-db。

若需真实HTTP/运行核对，只从应用后的主线134项白名单在新的外部虚构验证目录装配，创建新虚构账号及合法head/MockSMTP，不复用人工数据库或凭据；核对资料维护→成员查找、清单新增→另一成员读取和重启保持，原数据保持、入口权限及新文案按已有独立证据接续。先核对端口，不结束未知进程，不再为同字节复制重复完整浏览器/并发大矩阵。新验证实际来源为主线导出，不能冒称在个人库运行。

任何失败保留并报告，不标done；如需产品修复，另留差异及必要独立复核，不能悄改已接受版本。验证通过且两故事已有明确接受、全部DOD满足后再同步done与各5点，累计才可从58到68。每故事正式接受/主线应用/done时刻分别登记；观察按原批准接受后7日，不把done前等待算done后返工。原X/Y和整合首评历史保持。不宣布冲刺结束或开始2.2。

## 操作者决定（分开回答）

1. 是否正式接受外部最终版本故事1.7？
2. 是否正式接受外部最终版本故事2.1？
3. 是否授权按本提案应用40项产品增量和所示README接续，并完成上述虚构环境验证；继续不Git暂存提交推送、不操作个人库？

前两项接受不自动授权第三项。仅第三项授权也不能替代故事接受。当前全部决定仍空。
'''
(PROPOSAL/'proposal.md').write_text(proposal,encoding='utf-8')
write(PROPOSAL/'readiness.json',dict(prepared_at=recorded,main_head=head,index_empty=True,current_git_status=status,
      baseline_files_verified=111,product_files_verified=134,standards_verified=202,modify=17,add=23,delete=0,
      conflicts=[],main_application_authorized=False,main_product_applied=False,
      readme_before_sha256=sha(readme_before),readme_proposed_sha256=sha(proposed),
      story_acceptance={'1.7':None,'2.1':None},accepted_points=58))
for p in PROPOSAL.iterdir():copy(p,FINAL/'main-application-proposal'/p.name)

# 进度入口接续，旧快照不覆盖。
progress=PUBLIC/'manual-session-01/PROGRESS.md'
copy(progress,FINAL/'before-final-feedback-PROGRESS.md')
progress.write_text('''# 本人检查完成，待正式接受及主线应用

A已逐项确认M-66R/M-67/M-68符合实际情况；总计68项人工通过，原M-10—M-12不明差异及另次受控复查分别保留，原M-66旧文案现场观察不回填。

当前134项产品与独立文案复核及人工环境一致，202标准保持。前65项对应修改前指纹，其余133文件相同；最后三项为新指纹补查。最终虚构库公开状态与重启后相等，仅只读核对，没有新改密/发码/业务写入。

完整22项AC/独立机制与人工分列、历史原结论及未来义务见../final-acceptance-preparation-01/final-acceptance-summary.md，最终反馈见feedback/copy-update-restart-feedback.json。主线提案已准备40项增量（修改17/新增23）和README完整拟文，尚未应用；主项目HEAD仍共同基线，索引为空。

等待A分别明确接受1.7/2.1及另行主线应用授权。当前review、58点，接受/观察起止均空，不因检查完成标done或加点。无Git暂存提交推送，不开始其他故事、不宣布冲刺结束。
''',encoding='utf-8')
names=[p.relative_to(FINAL).as_posix() for p in FINAL.rglob('*') if p.is_file()]
write(FINAL/'summary-manifest.json',dict(recorded_at=now(),files=[dict(path=n,bytes=inside(FINAL,n).stat().st_size,sha256=sha(inside(FINAL,n).read_bytes())) for n in sorted(names)],
      private_runtime_copied=False,explicit_story_acceptance_pending=True,main_application_pending=True))
print(json.dumps(dict(human_checks_passed=68,acs=22,main_head=head,main_product_changes_proposed=40,modify=17,add=23,
      main_product_applied=False,accepted_points=58,story_acceptance=None,summary=str(FINAL/'final-acceptance-summary.md'),proposal=str(FINAL/'main-application-proposal/proposal.md')),ensure_ascii=False,indent=2))
