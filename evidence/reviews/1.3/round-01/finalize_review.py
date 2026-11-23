"""Final read-only integrity checks; manifest covers this review only, excluding itself."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8')
def changed(items):
    return [i['path'] for i in items if digest(ROOT/i['path'])!=i['sha256'] or (ROOT/i['path']).stat().st_size!=i['bytes']]

sources=changed(baseline['source_fingerprints'])
assert not sources,sources
altered=changed(baseline['working_tree_changes'])
allowed={'_bmad-output/implementation-artifacts/spec-1-3-membership-application.md','evidence/issues.csv','evidence/metrics.csv','evidence/work-sessions.csv','evidence/worklog.csv'}
assert set(altered)==allowed,altered
input_altered=changed(baseline['input_fingerprints'])
assert set(input_altered)<={'_bmad-output/implementation-artifacts/spec-1-3-membership-application.md'},input_altered
assert git('rev-parse','HEAD').strip()==baseline['head']
assert git('branch','--show-current').strip()=='main'
assert not git('diff','--cached','--name-only').strip()
diffcheck=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True)
(OUT/'diff-check.log').write_bytes(diffcheck.stdout+diffcheck.stderr)
assert diffcheck.returncode==0,'See diff-check.log'
status=git('status','--porcelain=v1','--untracked-files=all')
(OUT/'git-status-after.txt').write_text(status,encoding='utf-8')
before_paths={i['path'] for i in baseline['working_tree_changes']}
after_paths=set(git('diff','--name-only','HEAD').splitlines())|set(git('ls-files','--others','--exclude-standard').splitlines())
outside_review=[p for p in after_paths-before_paths if not p.startswith('evidence/reviews/1.3/round-01/')]
assert not outside_review,outside_review
frontend={}
for package in ['vue','vue-router','vite','@vitejs/plugin-vue']:
    frontend[package]=json.loads((ROOT/'frontend/node_modules'/package/'package.json').read_text(encoding='utf-8'))['version']

# Read only passwords generated during this review; report counts, never values.
start=datetime.fromisoformat(baseline['observed_at']).timestamp()
private_candidates=list((ROOT/'.analysis').glob('membership-*.json'))+list((ROOT/'.analysis').glob('s13-round01-feedback-*/credentials.json'))
private_candidates=[p for p in private_candidates if p.stat().st_mtime>=start]
secrets=[]
for p in private_candidates:
    values=json.loads(p.read_text(encoding='utf-8'))
    if isinstance(values.get('password'),str):secrets.append(values['password'].encode('utf-8'))
    assert subprocess.run(['git','check-ignore','--quiet',str(p)],cwd=ROOT).returncode==0
matches=[]
for path in OUT.rglob('*'):
    if path.is_file() and any(secret in path.read_bytes() for secret in secrets):matches.append(path.relative_to(OUT).as_posix())
assert not matches,'A generated tool secret is present in evidence; do not print it'
broken_links=[]
for reference in re.findall(r'\]\(([^)]+)\)',(OUT/'report.md').read_text(encoding='utf-8')):
    # These are generated below, and checked again after creation.
    if reference in {'final-checks.json','files.json'}:continue
    if '://' not in reference and not (OUT/reference.split('#')[0]).exists():broken_links.append(reference)
assert not broken_links,broken_links
assert not list(OUT.rglob('*.zip')) and not list(OUT.rglob('*.patch'))
checks={'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'head':baseline['head'],'branch':'main','staged_files':[],'all_61_product_test_tool_source_fingerprints_unchanged':True,'source_fingerprint_count':len(baseline['source_fingerprints']),'review_record_changes_only':altered,'other_input_changes':input_altered,'new_changes_outside_review_directory':outside_review,'human_acceptance_files_unchanged':True,'sprint_status_unchanged':True,'rules_locks_old_migrations_unchanged':True,'delivery_01_originals_unchanged':True,'diff_check_exit_code':diffcheck.returncode,'actual_installed_frontend_versions':frontend,'tool_credentials_checked_in_memory_only':len(secrets),'tool_credential_evidence_matches':matches,'credential_files_ignored':True,'report_broken_links':broken_links,'archives_or_source_snapshot_patches_created':0,'status':'需修改；1个P2 open，0项修复','story_status':'review','spec_status':'in-review','remaining_scope':'A人工验收/接受、真实1.4/1.6、T-02、E1-R1—R4、完整NFR-1未执行，NFR-2不适用','manifest_policy':'files.json仅列本round-01，排除files.json自身；不复制历史资料'}
(OUT/'final-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='files.json']
(OUT/'files.json').write_text(json.dumps({'scope':'本轮新聊天评审产物，不是源码快照','self_hash_exclusion':'evidence/reviews/1.3/round-01/files.json','files':files,'total_bytes_excluding_self':sum(f['bytes'] for f in files)},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for reference in re.findall(r'\]\(([^)]+)\)',(OUT/'report.md').read_text(encoding='utf-8')):
    if '://' not in reference:assert (OUT/reference.split('#')[0]).exists(),reference
print(json.dumps({'source_fingerprints_unchanged':len(baseline['source_fingerprints']),'record_changes':len(altered),'new_outside_review':len(outside_review),'secret_matches':len(matches),'review_files':len(files),'review_bytes_excluding_manifest':sum(f['bytes'] for f in files),'diff_check':diffcheck.returncode,'result':checks['status']},ensure_ascii=False))
