"""按已展示清单备份并应用已接受字节；导出新虚构回归副本，不接个人库或Git写入。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import shutil
import subprocess

ROOT=Path(__file__).resolve().parent.parent
MAIN=Path('D:/UserData/Documents/ChatGPT/软件工程项目')
PLAN=ROOT/'coordinator/main-application-proposal-01'
SOURCE=ROOT/'integration/project/evidence/integration/copy-closeout-01/product-snapshot'
AREA=ROOT/'main-application-01'
VALID=AREA/'validation/project'
PUBLIC=MAIN/'evidence/experiment-a/run-01/integration-01/main-application-01'
COMMIT='7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
ACCEPTED_OBSERVED='2026-11-30T19:56:03+08:00'
QUOTE='''1. 接受故事1.7。
2. 接受故事2.1。
3. 授权按已展示的方案应用主项目：应用前备份，应用后核验并完成虚构环境回归，保留全部实验历史。不操作个人数据库，不暂存、提交或推送Git。

完成后请报告应用与回归结果；满足完成条件后同步故事和冲刺状态，并准备准确Git提交清单及上传说明，等待我自行执行。不开始下一故事，不自动宣布冲刺结束。'''

def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def safe(root,name):
    root=root.resolve();p=(root/name).resolve();assert p.is_relative_to(root) and p!=root,name
    c=p
    while c!=root:
        assert not c.is_symlink() and not c.is_junction(),str(c)
        c=c.parent
    return p
def check(root,item):
    b=safe(root,item['path']).read_bytes();assert sha(b)==item['sha256'],item['path']
    if 'bytes' in item:assert len(b)==item['bytes'],item['path']
    return b
def copy(src,dst):
    assert not dst.exists(),str(dst)
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    assert src.read_bytes()==dst.read_bytes()
def entry(root,name):
    b=safe(root,name).read_bytes();return dict(path=name,bytes=len(b),sha256=sha(b))
def git(*args):
    return subprocess.run(['git',*args],cwd=MAIN,capture_output=True,text=True,encoding='utf-8',check=True).stdout.strip()

assert not AREA.exists() and not PUBLIC.exists(),'本次主线应用目录已存在，不能重放覆盖'
AREA.mkdir();PUBLIC.mkdir(parents=True)
accept=dict(recorded_at=now(),user_quote=QUOTE,first_clock_observed_after_acceptance=ACCEPTED_OBSERVED,
            user_message_exact_at=None,accepted_stories=['1.7','2.1'],source='当前协调聊天操作者逐项明确决定',
            authorized_product_paths=43,content_paths=40,newline_only_paths=3,readme_proposal='README.proposed.md',
            backup_required=True,fictional_regression_required=True,git_stage_commit_push_authorized=False,
            personal_database_authorized=False,next_story_authorized=False,sprint_end_declared=False,
            observation={'days':7,'starts_at_observation_proxy':ACCEPTED_OBSERVED,
                         'ends_at_observation_proxy':'2026-12-07T19:56:03+08:00','done_time_separately_recorded':True,
                         'pre_done_interval_is_post_done_rework':False},
            story_status_before={'1.7':'review','2.1':'review'},accepted_points_before_dod=58,
            session_id=None,active_minutes=None,waiting_minutes=None)
write(AREA/'authorization.json',accept);write(PUBLIC/'authorization.json',accept)
assert git('rev-parse','HEAD')==COMMIT and git('diff','--cached','--name-only')==''
products=load(PLAN/'product-manifest.json');current=load(PLAN/'current-main-baseline-manifest.json')
changes=load(PLAN/'apply-files.json');ready=load(PLAN/'readiness.json')
assert len(products)==134 and len(current)==111 and len(changes)==43
for x in current:check(MAIN,x)
for x in products:check(SOURCE,x)
for x in changes:
    p=safe(MAIN,x['path'])
    if x['operation']=='add':assert not p.exists(),x['path']
    else:assert sha(p.read_bytes())==x['current_main_sha256'],x['path']
assert sha((MAIN/'README.md').read_bytes())==ready['readme_before_sha256']
assert sha((PLAN/'README.proposed.md').read_bytes())==ready['readme_proposed_sha256']
protected_names=['AGENTS.md','_bmad-output/project-context.md','pyproject.toml','uv.lock','frontend/package.json','frontend/package-lock.json']
protected_names += [x['path'] for x in products if x['path'].startswith('backend/migrations/000') and int(Path(x['path']).name[:4])<=5]
protected=[entry(MAIN,n) for n in protected_names]
write(AREA/'protected-before.json',protected)
status_before=git('status','--porcelain=v1','--untracked-files=normal')
write(AREA/'git-before.json',dict(head=COMMIT,index_empty=True,status=status_before))
backup_names=[x['path'] for x in changes if x['operation']=='modify']+['README.md']
backup_names += ['decision-log.md','_bmad-output/implementation-artifacts/sprint-status.yaml',
                 '_bmad-output/implementation-artifacts/sprint-plan.md','_bmad-output/implementation-artifacts/preparation-tasks.md',
                 'evidence/metrics.csv','evidence/work-sessions.csv','evidence/issues.csv']
for name in backup_names:copy(safe(MAIN,name),safe(AREA/'backup/main',name))
backup_manifest=[entry(AREA/'backup/main',name) for name in backup_names]
write(AREA/'backup-manifest.json',dict(backed_up_at=now(),files=backup_manifest,
       only_project_source_and_public_records=True,database_or_private_config_copied=False))
for x in changes:
    source=safe(SOURCE,x['path']);assert sha(source.read_bytes())==x['proposed_sha256']
    dest=safe(MAIN,x['path']);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes())
(MAIN/'README.md').write_bytes((PLAN/'README.proposed.md').read_bytes())
for x in products:check(MAIN,x)
for x in protected:check(MAIN,x)
assert git('rev-parse','HEAD')==COMMIT and git('diff','--cached','--name-only')==''
applied=dict(applied_at=now(),product_paths_written=43,existing_files_written=20,new_files=23,content_changes=40,
             newline_only_changes=3,deletions=0,products_verified=134,protected_files_verified=len(protected),
             main_head=COMMIT,index_empty=True,backup_manifest='backup-manifest.json',
             conflicts_found=[],readme_proposed_sha256=ready['readme_proposed_sha256'],
             regression_status='pending',human_acceptance=True,story_status='review',accepted_points=58,
             source_snapshot=str(SOURCE),personal_database_used=False,git_write=False)
write(AREA/'application-result.json',applied);write(PUBLIC/'application-result.json',applied)
for name in ['backup-manifest.json','protected-before.json','git-before.json']:copy(AREA/name,PUBLIC/name)
for x in products:copy(safe(MAIN,x['path']),safe(VALID,x['path']))
for name in ['AGENTS.md','_bmad-output/project-context.md','README.md']:copy(MAIN/name,VALID/name)
copy(ROOT/'integration/manual-session-01/tools/lab_runtime.py',VALID/'tools/lab_runtime.py')
write(VALID/'PRODUCT-MANIFEST.json',products)
for x in products:check(VALID,x)
write(PUBLIC/'validation-source.json',dict(created_at=now(),source='已应用主项目逐项导出',project=str(VALID),product_count=134,
      main_and_validation_and_reviewed_snapshot_exact_match=True,private_runtime_copied=False,
      dependencies_copied=False,git_history_copied=False,personal_data_or_config_copied=False))
print(json.dumps(applied,ensure_ascii=False,indent=2))
