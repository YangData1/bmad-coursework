"""Final integrity, scope and secret checks for round-02; no product writes."""
from datetime import datetime, timezone, timedelta
import csv, hashlib, json, re, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]; OUT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8')
def fp(path):return dict(path=path.relative_to(ROOT).as_posix(),bytes=path.stat().st_size,sha256=sha(path))
def main():
    base=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
    inputs=json.loads((OUT/'input-verification.json').read_text(encoding='utf-8'))
    old=json.loads((OUT.parent/'round-01/baseline.json').read_text(encoding='utf-8'))
    full_sources={r['path']:r for r in old['source_fingerprints']}
    full_sources.update({r['path']:r for r in base['relevant_source_fingerprints']})
    source_drift=[p for p,r in full_sources.items() if sha(ROOT/p)!=r['sha256']]
    assert not source_drift,source_drift
    assert all(sha(ROOT/p)==h for p,h in inputs['protected_fingerprints'].items())
    mutated=[r['path'] for r in inputs['immutable_input_fingerprints'] if sha(ROOT/r['path'])!=r['sha256']]
    allowed={'_bmad-output/implementation-artifacts/spec-1-3-membership-application.md','evidence/issues.csv','evidence/metrics.csv','evidence/work-sessions.csv','evidence/worklog.csv','evidence/reviews/1.3/review-history-summary.md'}
    assert set(mutated)==allowed,mutated
    immutable_rules=[r for r in inputs['inputs'] if r['path'] not in allowed]
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in immutable_rules)
    original_files=json.loads((OUT.parent/'round-01/files.json').read_text(encoding='utf-8'))['files']
    assert all(sha(ROOT/r['path'])==r['sha256'] for r in original_files)
    original_manifest=next(r for r in inputs['immutable_input_fingerprints'] if r['path']=='evidence/reviews/1.3/round-01/files.json')
    assert sha(ROOT/original_manifest['path'])==original_manifest['sha256']
    assert git('rev-parse','HEAD').strip()==base['head'] and git('branch','--show-current').strip()=='main'
    assert not git('diff','--cached','--name-only').strip()
    changed=set(git('diff','--name-only','HEAD').splitlines())|set(git('ls-files','--others','--exclude-standard').splitlines())
    unexpected=[p for p in changed-set(base['current_changed_files']) if not p.startswith('evidence/reviews/1.3/round-02/')]
    assert not unexpected,unexpected
    checks=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True)
    (OUT/'diff-check.log').write_bytes(checks.stdout+checks.stderr)
    assert checks.returncode==0
    (OUT/'git-status-after.txt').write_text(git('status','--porcelain=v1','--untracked-files=all'),encoding='utf-8')
    with (ROOT/'evidence/metrics.csv').open(encoding='utf-8',newline='') as f:metric=next(r for r in csv.DictReader(f) if r['story_id']=='1.3')
    assert metric['first_review_result']=='需修改' and metric['session_count']=='2' and metric['pc_violation_count']=='1' and metric['adr_conflict_count']=='0'
    assert all(metric[k]=='' for k in ['accepted_at','active_minutes','external_wait_minutes','message_count','post_done_rework'])
    with (ROOT/'evidence/issues.csv').open(encoding='utf-8',newline='') as f:events=[r for r in csv.DictReader(f) if r['event_id']=='S13-REVIEW-001']
    assert len(events)==1 and events[0]['resolved_at']
    # Only inspect this review's generated local credentials; never print their values.
    start=datetime.fromisoformat(base['observed_at']).timestamp()
    local=ROOT/'.analysis'
    candidates=list(local.glob('membership-*.json'))+list(local.glob('membership-feedback-*/credentials.json'))+list(local.glob('s13-round01-feedback-*/credentials.json'))
    candidates=[p for p in candidates if p.stat().st_mtime>=start]
    passwords=[]
    for p in candidates:
        assert subprocess.run(['git','check-ignore','--quiet',str(p)],cwd=ROOT).returncode==0
        password=json.loads(p.read_text(encoding='utf-8')).get('password')
        if password:passwords.append(password.encode('utf-8'))
    leaks=[p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file() and any(password in p.read_bytes() for password in passwords)]
    assert not leaks,'tool secret in new evidence; do not print'
    assert not list(OUT.rglob('*.zip')) and not list(OUT.rglob('*.patch'))
    frontend={p:json.loads((ROOT/'frontend/node_modules'/p/'package.json').read_text(encoding='utf-8'))['version'] for p in ['vue','vue-router','vite','@vitejs/plugin-vue']}
    result={'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'head':base['head'],'branch':'main','source_fingerprints_unchanged_count':len(full_sources),'source_drift':source_drift,'protected_files_unchanged':len(inputs['protected_fingerprints']),'all_round_01_files_and_manifest_unchanged':len(original_files)+1,'review_record_changes':mutated,'unexpected_new_paths':unexpected,'index_empty':True,'human_acceptance_unchanged':True,'sprint_status_unchanged':True,'rule_contract_lock_migration_unchanged':True,'tool_credentials_checked_without_export':len(passwords),'tool_credentials_ignored':True,'secret_matches_in_round_02':leaks,'diff_check_exit':checks.returncode,'frontend_versions':frontend,'outcome':'独立复验通过，关闭S13-REVIEW-001；无新产品发现','first_review_result':metric['first_review_result'],'verified_story_session_count':2,'pc_event_pair_count':1,'adr_conflict_count':0,'accepted_at':None,'personal_minutes':None,'story_status':'review','spec_status':'in-review','snapshot_archives_created':0,'on_complete':'skill workflow.on_complete为空，沿用已核对配置'}
    (OUT/'final-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    files=[fp(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='files.json']
    (OUT/'files.json').write_text(json.dumps({'scope':'仅round-02复验产物','self_hash_exclusion':'evidence/reviews/1.3/round-02/files.json','files':files,'total_bytes_excluding_self':sum(r['bytes'] for r in files)},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for link in re.findall(r'\]\(([^)]+)\)',(OUT/'report.md').read_text(encoding='utf-8')):
        if '://' not in link:assert (OUT/link.split('#')[0]).exists(),link
    print(json.dumps({'outcome':result['outcome'],'source_unchanged':len(full_sources),'original_round_unchanged':len(original_files)+1,'document_record_changes':len(mutated),'secret_matches':len(leaks),'files':len(files),'bytes':sum(r['bytes'] for r in files)},ensure_ascii=False))
if __name__=='__main__':main()
