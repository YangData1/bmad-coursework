"""故事1.2接受后准确Git清单/原字节指纹；只读Git，不递归生成新巨型封存。"""

from datetime import datetime, timezone, timedelta
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ACCEPTANCE = 'evidence/acceptance/1.2/'
OUTPUTS = {ACCEPTANCE+n for n in ['commit-paths.txt','accepted-delivery-manifest.json','accepted-delivery-checks.json']}
SELF = {ACCEPTANCE+'accepted-delivery-manifest.json', ACCEPTANCE+'accepted-delivery-checks.json'}
EXACT = {'.gitignore','README.md','decision-log.md','evidence/issues.csv','evidence/metrics.csv','evidence/worklog.csv','evidence/work-sessions.csv'}
PREFIXES = ('backend/','frontend/','scripts/','_bmad-output/implementation-artifacts/','evidence/acceptance/1.2/','evidence/reviews/1.2/')


def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def sha(path):
    result=hashlib.sha256()
    with path.open('rb') as stream:
        for raw in iter(lambda: stream.read(1024*1024),b''):
            result.update(raw)
    return result.hexdigest()


def read_json(name): return json.loads((ROOT/name).read_text(encoding='utf-8'))
def write_json(name,data): (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def allowed(name): return name in EXACT or name.startswith(PREFIXES)


def pending():
    changed=set(git('diff','--name-only','-z','HEAD').decode().split('\0'))-{''}
    new=set(git('ls-files','--others','--exclude-standard','-z').decode().split('\0'))-{''}
    return changed|new,new


def main():
    assert not any((ROOT/n).exists() for n in OUTPUTS), '已有本次封存输出，拒绝覆盖。'
    decision=read_json(ACCEPTANCE+'acceptance-decision.json')
    baseline=decision['baseline_commit']
    assert git('rev-parse','HEAD').decode().strip()==baseline
    assert not git('diff','--cached','--name-only')
    assert sha(ROOT/decision['reviewed_summary'])==decision['reviewed_summary_sha256']
    protected={n:sha(ROOT/n)==h for n,h in decision['protected'].items()}
    assert all(protected.values())
    history={n:sha(ROOT/n)==h for n,h in decision['historical_preservation'].items()}
    assert all(history.values()), [n for n,match in history.items() if not match]
    reviewed=read_json('evidence/reviews/1.2/fix-001/delivery-02/manifest.json')
    product={n:sha(ROOT/n)==h for n,h in reviewed['files'].items() if n.startswith(('backend/','frontend/','scripts/'))}
    assert all(product.values())
    status=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    stories=re.findall(r'^  (\d+-\d+-[^:\n]+): (\S+)$',status,re.M)
    assert len(stories)==20 and sum(s=='done' for _,s in stories)==2 and sum(s=='backlog' for _,s in stories)==18
    assert '1-2-使用邮箱或系统登录名登录同一账号-并能退出: done' in status
    assert 'epic-1: in-progress' in status
    spec=(ROOT/'_bmad-output/implementation-artifacts/spec-1-2-login-logout.md').read_text(encoding='utf-8')
    assert 'status: done' in spec and decision['accepted_at'] in spec
    with (ROOT/'evidence/metrics.csv').open(encoding='utf-8',newline='') as f:
        metric=next(r for r in csv.DictReader(f) if r['story_id']=='1.2')
    assert metric['accepted_at']==decision['accepted_at'] and metric['first_review_result']=='需修改'
    assert metric['session_count']=='2' and metric['pc_violation_count']=='2' and metric['adr_conflict_count']=='0'
    assert all(metric[n]=='' for n in ['message_count','active_minutes','external_wait_minutes','post_done_rework','rework_observed_until'])
    resolutions=read_json('evidence/reviews/1.2/round-02/finding-resolution.json')
    assert len(resolutions['resolutions'])==2 and all(r['status']=='closed' for r in resolutions['resolutions'])
    paths,new=pending()
    excluded={n:sha(ROOT/n) for n in paths if not allowed(n)}
    original_excluded=read_json('evidence/reviews/1.2/developer-input-01/manifest.json')['excluded_unrelated']
    assert excluded==original_excluded
    selected=sorted({n for n in paths if allowed(n)}|OUTPUTS)
    large=read_json(ACCEPTANCE+'large-artifacts.json')
    for item in large['artifacts']:
        assert sha(ROOT/item['original_path'])==item['original_sha256']
        assert item['original_path'] not in selected
        assert git('check-ignore',item['original_path']).decode().strip()==item['original_path']
        assert all(c['path'] in selected and sha(ROOT/c['path'])==c['sha256'] for c in item['chunks'])
    assert all((ROOT/n).is_file() for n in selected if n not in OUTPUTS)
    assert not any(n.startswith(('instance/','.analysis/','.venv/')) or Path(n).suffix in {'.sqlite3','.db','.bak'} for n in selected)
    assert all((ROOT/n).stat().st_size<100*1024*1024 for n in selected if n not in OUTPUTS)
    docs=['README.md',ACCEPTANCE+'closeout.md',ACCEPTANCE+'git-delivery.md',ACCEPTANCE+'manual-acceptance.md',
          ACCEPTANCE+'final-acceptance-summary.md','evidence/reviews/1.2/handoff.md','evidence/reviews/1.2/review-history-summary.md',
          '_bmad-output/implementation-artifacts/sprint-plan.md','_bmad-output/implementation-artifacts/preparation-tasks.md']
    missing=[]
    for name in docs:
        for link in re.findall(r'\]\(([^)]+)\)',(ROOT/name).read_text(encoding='utf-8')):
            if link.startswith(('http:','https:','#')): continue
            target=((ROOT/name).parent/link.split('#')[0]).resolve()
            if target not in {ROOT/n for n in OUTPUTS} and not target.exists(): missing.append((name,link))
    assert not missing, missing
    whitespace=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=ROOT,capture_output=True)
    assert whitespace.returncode==0, whitespace.stdout+whitespace.stderr
    (ROOT/(ACCEPTANCE+'commit-paths.txt')).write_text('\n'.join(selected)+'\n',encoding='utf-8')
    files={n:dict(sha256=sha(ROOT/n),size=(ROOT/n).stat().st_size,new_untracked=n in new or n in OUTPUTS)
           for n in selected if n not in SELF}
    recorded=datetime.now(timezone(timedelta(hours=8))).isoformat()
    manifest=dict(recorded_at=recorded,baseline_commit=baseline,current_head=baseline,
        state='故事1.2已明确接受done；实现/修复/收口未暂存、提交或推送',accepted_at=decision['accepted_at'],
        file_count=len(selected),files=files,excluded_unrelated=excluded,
        local_large_originals_preserved={a['original_path']:dict(size=a['original_size'],sha256=a['original_sha256']) for a in large['artifacts']},
        all_other_untracked_inputs_included=True,
        self_exclusion=sorted(SELF),self_exclusion_reason='manifest与最终checks不循环自哈希；二者仍在准确提交清单中。原大文件本机保留，Git用索引/分片无损交付。')
    write_json(ACCEPTANCE+'accepted-delivery-manifest.json',manifest)
    write_json(ACCEPTANCE+'accepted-delivery-checks.json',dict(recorded_at=recorded,
        baseline_commit=baseline,current_head=baseline,accepted_at=decision['accepted_at'],story_status='done',accepted_points=5,
        cumulative_accepted_story_points=18,other_story_backlog_count=18,epic_1='in-progress',frozen=['1.7','2.1'],
        first_review_result='需修改',round02_resolution='原P2/P3已关闭，范围内无新问题',
        distinct_story_sessions=2,cumulative_pc_event_pairs=2,cumulative_adr_conflicts=0,
        reviewed_source_inputs_unchanged=product,protected_unchanged=protected,historical_files_verified_unchanged=len(history),
        original_human_feedback_and_presented_summary_unchanged=True,git_path_list_count=len(selected),
        new_untracked_input_count=sum(v['new_untracked'] for v in files.values()),
        all_git_changes_selected_except_declared_unrelated=True,excluded_unrelated_unchanged=excluded,
        old_large_files_unchanged=True,large_artifact_chunks=sum(len(a['chunks']) for a in large['artifacts']),
        large_artifacts_independent_restore_verified=True,restore_evidence=[ACCEPTANCE+'large-artifacts-verify.log',ACCEPTANCE+'large-artifacts-restore.log'],
        largest_listed_payload_bytes=max(v['size'] for v in files.values()),all_files_below_github_100_mib=True,
        no_personal_config_database_or_cache_paths=True,links_missing=missing,git_diff_check_exit=whitespace.returncode,
        staged_files=[],new_product_tests_run=0,prior_verified_backend=179,prior_verified_frontend=45,
        current_product_matches_review=True,real_smtp_attempts=0,personal_active_minutes=None,personal_wait_minutes=None,
        post_done_product_rework_observation=None,
        accepted_delivery_manifest_sha256=sha(ROOT/(ACCEPTANCE+'accepted-delivery-manifest.json')),
        presented_summary_sha256=decision['reviewed_summary_sha256'],
        next_story_started=False,note='仅接受收口/无损交付；未重复已通过产品测试，未读取个人库/配置或发真实邮件，不执行Git写入。'))
    actual,_=pending()
    assert {n for n in actual if allowed(n)}==set(selected)
    assert all((ROOT/n).is_file() for n in selected)
    assert all(sha(ROOT/n)==entry['sha256'] for n,entry in files.items())
    assert not git('diff','--cached','--name-only')
    print(json.dumps(dict(status='done',accepted_at=decision['accepted_at'],commit_files=len(selected),
        old_history_files_preserved=len(history),large_artifact_chunks=sum(len(a['chunks']) for a in large['artifacts']),
        largest_file_bytes=max(v['size'] for v in files.values()),staged_files=0),ensure_ascii=False))


if __name__=='__main__': main()
