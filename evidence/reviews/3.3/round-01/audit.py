"""Independent review evidence only; no product, index, or acceptance mutations."""
from pathlib import Path
import datetime, difflib, hashlib, json, subprocess, sys, tempfile, os, shutil

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
BASE = 'f67f00e97d501a09cc03d481ede99f36df998a75'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads((ROOT/path).read_text(encoding='utf-8'))
def git(*args): return subprocess.check_output(['git','-c','core.quotepath=false',*args], cwd=ROOT, stderr=subprocess.PIPE)
def save(name, obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def fingerprints():
    m=read('evidence/acceptance/3.3/delivery/manifest.json')
    initial=read('evidence/acceptance/3.3/before-state.json')
    ev=read('evidence/acceptance/3.3/delivery/evidence-manifest.json')
    results={}
    for key in ['source_files','build_files','changes']:
        entries=m[key]
        results[key]={'count':len(entries),'mismatches':[e['path'] for e in entries if not (ROOT/e['path']).is_file() or sha(ROOT/e['path'])!=e['sha256']]}
    for key, entries in [('protected_files',m['protected_files']),('excluded_existing_untracked',initial['existing_untracked_sha256'])]:
        results[key]={'count':len(entries),'mismatches':[p for p,h in entries.items() if sha(ROOT/p)!=h]}
    results['evidence_files']={'count':len(ev),'mismatches':[e['path'] for e in ev if not (ROOT/e['path']).is_file() or sha(ROOT/e['path'])!=e['sha256']]}
    results['patches']={p:sha(ROOT/'evidence/acceptance/3.3/delivery'/p)==h for p,h in m['patches'].items()}
    changed=set(git('diff','--name-only',BASE).decode().splitlines())
    new=set(git('ls-files','--others','--exclude-standard').decode().splitlines())
    sources=sorted(p for p in changed|new if p.startswith(('backend/','frontend/','scripts/')))
    docs=sorted(p for p in changed|new if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    def patch(paths):
        out=[]
        for p in paths:
            old=git('show',BASE+':'+p).decode('utf-8').replace('\r\n','\n').replace('\r','\n') if p in changed else ''
            current=(ROOT/p).read_bytes().decode('utf-8').replace('\r\n','\n').replace('\r','\n')
            out.append('diff --git a/'+p+' b/'+p+'\n')
            out.extend(difflib.unified_diff(old.splitlines(keepends=True),current.splitlines(keepends=True),fromfile='a/'+p if p in changed else '/dev/null',tofile='b/'+p,n=3))
        return ''.join(out)
    sp,dp=patch(sources),patch(docs)
    (OUT/'source.patch').write_text(sp,encoding='utf-8',newline='\n')
    (OUT/'documents.patch').write_text(dp,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='independent-3-3-',suffix='.patch',delete=False) as f:
        f.write((sp+dp).encode()); results['diff_file']=f.name
    results['reconstructed_patch_matches']={p:sha(OUT/p)==sha(ROOT/'evidence/acceptance/3.3/delivery'/p) for p in ['source.patch','documents.patch']}
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute(): index=ROOT/index
    results.update(head=git('rev-parse','HEAD').decode().strip(),branch=git('branch','--show-current').decode().strip(),index_sha256=sha(index),index_matches=sha(index)==initial['index_sha256'],staged=git('diff','--cached','--name-only').decode().splitlines(),changed_sources=sources,changed_documents=docs,source_patch_lines=len(sp.splitlines()),document_patch_lines=len(dp.splitlines()),observed_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat())
    save('fingerprint-audit.json',results)
    print(json.dumps({k:v for k,v in results.items() if k not in ['changed_sources','changed_documents']},ensure_ascii=False,indent=2))
def run(label,cmd):
    m=read('evidence/acceptance/3.3/delivery/manifest.json')
    assert not (OUT/(label+'.log')).exists() and not (OUT/(label+'-command.json')).exists(), 'use a new label; preserve history'
    stamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
    before={e['path']:sha(ROOT/e['path']) for e in m['source_files']}
    env={k:v for k,v in os.environ.items() if not k.startswith(('SMTP_','NPM_CONFIG_')) and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH'}}
    config=ROOT/'.analysis/review-3-3-empty-npm-config';config.mkdir(exist_ok=True)
    for name in ['user.npmrc','global.npmrc']:(config/name).write_bytes(b'')
    env.update(PYTHONIOENCODING='utf-8',NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(config/'cache'))
    if cmd[0]=='npm':cmd[0]=shutil.which('npm.cmd')
    with (OUT/(label+'.log')).open('w',encoding='utf-8') as stream:
        result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
    save(label+'-command.json',dict(started_at=stamp,ended_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),command=cmd,cwd=str(ROOT),returncode=result.returncode,head=git('rev-parse','HEAD').decode().strip(),fingerprints=before,source_changes_during_execution=[p for p,h in before.items() if sha(ROOT/p)!=h]))
    print(label,'exit',result.returncode)
    print('\n'.join((OUT/(label+'.log')).read_text(encoding='utf-8').splitlines()[-12:]))
    return result.returncode
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv)==1: fingerprints()
    else: sys.exit(run(sys.argv[1],sys.argv[2:]))
