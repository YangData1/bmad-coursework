"""本批系统验证记录器：只在明确的新虚构根运行副本与维护操作。"""
from datetime import datetime, timezone, timedelta
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
SCRATCH=ROOT.parent/'_codex-isolated-validation/system-20261205-02'
HEAD='bb6ef6a6c1e20128467847f933f063ac08599a96'
PATCH=ROOT/'evidence/system-verification/2026-12-05-01/d22-source.patch'
PATCH_HASH='6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6'
SOURCE_FILES=['backend/tests/test_git_checkout.py','backend/tests/test_git_checkout_isolation.py']
APP_ENV={'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE'}
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args])
def safe(p):
    p=Path(p).resolve()
    if not p.is_relative_to(SCRATCH.resolve()) or p==SCRATCH.resolve():raise RuntimeError('目录不属于本批独立虚构根')
    return p
def clean_env():
    env={k:v for k,v in os.environ.items() if k not in APP_ENV and not k.startswith(('SMTP_','GIT_','UV_','PYTHON','NPM_CONFIG_','npm_config_')) and k not in {'VIRTUAL_ENV','NODE_OPTIONS','NODE_PATH'}}
    env.update(PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',
        GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=str(SCRATCH/'empty-config'),GIT_ATTR_NOSYSTEM='1',
        UV_NO_CONFIG='1',UV_CACHE_DIR=str(SCRATCH/'uv-cache'),
        NPM_CONFIG_USERCONFIG=str(SCRATCH/'empty-user-npmrc'),NPM_CONFIG_GLOBALCONFIG=str(SCRATCH/'empty-global-npmrc'),
        NPM_CONFIG_CACHE=str(SCRATCH/'npm-cache'))
    return env
def run(label,command,cwd,env=None,input_text=None,expected=0):
    meta=OUT/(label+'-command.json'); log=OUT/(label+'.log')
    if meta.exists() or log.exists():raise RuntimeError('轮次已存在，拒绝覆盖')
    record=dict(started_at=now(),command=[str(x) for x in command],cwd=str(cwd),expected=expected)
    save(meta,record)
    with log.open('wb') as output:
        result=subprocess.run([str(x) for x in command],cwd=cwd,env=env or clean_env(),
            input=input_text.encode('utf-8') if input_text is not None else None,stdout=output,stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    record.update(finished_at=now(),returncode=result.returncode);save(meta,record)
    if result.returncode!=expected:raise RuntimeError(label+'失败；保留日志，不能继续按通过处理')
    return record

def init():
    if SCRATCH.exists() or (OUT/'baseline.json').exists():raise RuntimeError('本批目录已存在，拒绝重建')
    if git('rev-parse','HEAD').decode().strip()!=HEAD or digest(PATCH)!=PATCH_HASH:raise RuntimeError('基线/评审补丁不匹配')
    delivery=json.loads((ROOT/'evidence/system-verification/2026-12-05-01/d22-delivery.json').read_text(encoding='utf-8'))
    for entry in delivery['files']:
        if digest(ROOT/entry['path'])!=entry['sha256']:raise RuntimeError('独立评审源码漂移')
    SCRATCH.mkdir(parents=True)
    for name in ['empty-config','empty-user-npmrc','empty-global-npmrc']:(SCRATCH/name).write_bytes(b'')
    previous=json.loads((ROOT/'evidence/system-verification/2026-12-05-01/baseline.json').read_text(encoding='utf-8'))
    protected={p:digest(ROOT/p) for p in previous['files']}
    protected.update({e['path']:digest(ROOT/e['path']) for e in delivery['files']})
    index=Path(previous['index']);before=OUT/'before';before.mkdir()
    for name in ['evidence/system-verification/2026-12-05-01/verification-ledger.md','_bmad-output/implementation-artifacts/spec-d22-01-git-validation.md','evidence/issues.csv']:
        target=before/Path(name).name;target.write_bytes((ROOT/name).read_bytes())
    save(OUT/'baseline.json',dict(observed_at=now(),head=HEAD,branch=git('branch','--show-current').decode().strip(),
        patch_sha256=PATCH_HASH,scratch=str(SCRATCH.resolve()),index=str(index),index_sha256=digest(index),
        status=git('status','--porcelain=v1').decode('utf-8'),protected=protected,
        reviewed_report_sha256=digest(ROOT/'evidence/reviews/D22-01/round-01/report.md')))
    save(OUT/'candidate-version.json',dict(base_commit=HEAD,reviewed_patch=str(PATCH.relative_to(ROOT)),patch_sha256=PATCH_HASH,
        source_files=delivery['files'],version_description='真实检出HEAD后重放已评审两文件补丁；候选工作区有预期差异，没有新提交号',
        source_manifest='candidate-source-manifest.json',independent_review='evidence/reviews/D22-01/round-01/report.md'))
    print(json.dumps(dict(scratch=str(SCRATCH),head=HEAD,protected=len(protected)),ensure_ascii=True))

def close_d22():
    ledger=ROOT/'evidence/system-verification/2026-12-05-01/verification-ledger.md'
    text=ledger.read_text(encoding='utf-8')
    old='| D22-01 / Git六项 | 修前5通过1失败；修后六项通过；新隔离5项及相关12项通过 | 新聊天独立评审待确认，D22-01仍open |'
    new='| D22-01 / Git六项 | closed/verified；独立round-01实际原六项6/6、普通入口23/23通过，新增待修0 | 关闭依据：evidence/reviews/D22-01/round-01/report.md；完整干净检出/最新head恢复仍另验 |'
    if old not in text:raise RuntimeError('当前台账格式变化，先核对')
    ledger.write_text(text.replace(old,new)+'\n2026-12-05接续：D22-01由新聊天独立确认closed/verified，用户授权同步；原历史未执行、修前失败及待审报告保留原时点。后续当前台账见2026-12-05-02。O26-01仍open/root-cause-unknown。\n',encoding='utf-8',newline='\n')
    spec=ROOT/'_bmad-output/implementation-artifacts/spec-d22-01-git-validation.md'
    text=spec.read_text(encoding='utf-8').replace("status: 'in-review'","status: 'done'",1)
    spec.write_text(text+'\n- 2026-12-05用户带回新空白聊天独立报告：evidence/reviews/D22-01/round-01/report.md，closed/verified，新增待修0；据明确指令同步本维护规格done。原待审和修前历史保持，20条业务故事/史诗/冲刺不改；O26-01仍open。\n',encoding='utf-8',newline='\n')
    path=ROOT/'evidence/issues.csv';raw=path.read_bytes();rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    fields=list(rows[0])
    if any(r['event_id']=='D22-01' for r in rows):raise RuntimeError('D22已有登记，先核对而非重复计数')
    newrow={k:'' for k in fields};newrow.update(event_id='D22-01',story_id='2.2',issue_type='既有medium/defer测试设施债务',
        description='固定0006探针重号及Git启动子进程隔离；仅虚构反例，无个人材料访问',review_id='D22-01-round-01',
        evidence_path='evidence/reviews/2.2/round-01/report.md;evidence/system-verification/2026-12-05-01/d22-report.md',
        resolution='独立评审closed/verified；原六项6/6及普通入口23/23通过，新增待修0',
        retest_evidence='evidence/reviews/D22-01/round-01/report.md;evidence/reviews/D22-01/round-01/ordinary-final.xml',
        notes='按用户带回的独立决定同步，不是本聊天代关；关闭准确时刻未提供不补造；修前失败及历史未执行保持；O26-01仍open/root-cause-unknown')
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\r\n');writer.writerow(newrow)
    if not raw.endswith((b'\n',b'\r')):raise RuntimeError('CSV尾部无换行，先核对')
    path.write_bytes(raw+stream.getvalue().encode('utf-8'))
    save(OUT/'issue-status.json',dict(observed_at=now(),D22_01=dict(status='closed/verified',basis='evidence/reviews/D22-01/round-01/report.md',
        report_sha256=digest(ROOT/'evidence/reviews/D22-01/round-01/report.md'),git_original_six='6/6实际独立执行通过',new_patch_findings=0),
        O26_01=dict(status='open/root-cause-unknown',risk_acceptance=None),historical_reports_rewritten=False))
    print('D22 independently closed; O26 remains open.')

def snapshot_source():
    dest=safe(SCRATCH/'restore-source');dest.mkdir()
    accepted=json.loads((ROOT/'evidence/acceptance/3.3/accepted-manifest.json').read_text(encoding='utf-8'))
    names={e['path'] for key in ['source_files','build_files'] for e in accepted[key]}|set(SOURCE_FILES)
    rows=[]
    for name in sorted(names):
        source=ROOT/name;target=dest/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        assert digest(source)==digest(target)
        rows.append(dict(path=name,sha256=digest(source),size=source.stat().st_size))
    save(OUT/'candidate-source-manifest.json',dict(base=HEAD,patch=PATCH_HASH,files=rows))
    print('Current candidate snapshot:',str(dest),len(rows))

def audit():
    b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
    changed=[p for p,h in b['protected'].items() if digest(ROOT/p)!=h]
    result=dict(observed_at=now(),head_unchanged=git('rev-parse','HEAD').decode().strip()==HEAD,index_unchanged=digest(b['index'])==b['index_sha256'],
        staged_paths=git('diff','--cached','--name-only').decode('utf-8'),changed_protected_files=changed,status=git('status','--porcelain=v1').decode('utf-8'))
    save(OUT/'protection-current.json',result);print(json.dumps(result,ensure_ascii=True))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser();p.add_argument('action',choices=['init','close-d22','snapshot','audit']);a=p.parse_args()
    {'init':init,'close-d22':close_d22,'snapshot':snapshot_source,'audit':audit}[a.action]()
