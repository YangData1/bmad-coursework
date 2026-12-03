"""Independent review evidence only; never changes product or Git index."""
from pathlib import Path
import datetime, difflib, hashlib, json, os, re, shutil, subprocess, sys, tempfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args): return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8').strip()
def preflight():
    m=json.loads((ROOT/'evidence/acceptance/2.5/delivery/manifest.json').read_text(encoding='utf-8'))
    e=json.loads((ROOT/'evidence/acceptance/2.5/delivery/evidence-manifest.json').read_text(encoding='utf-8'))
    checks={k:{'count':len(m[k]),'mismatches':[i['path'] for i in m[k] if not (ROOT/i['path']).is_file() or sha(ROOT/i['path'])!=i['sha256']]} for k in ['source_files','build_files','changes','protected']}
    checks['evidence']={'count':len(e),'mismatches':[i['path'] for i in e if not (ROOT/i['path']).is_file() or sha(ROOT/i['path'])!=i['sha256']]}
    checks['patches']={p:sha(ROOT/'evidence/acceptance/2.5/delivery'/p)==v for p,v in m['patches'].items()}
    paths=git('diff','--name-only',m['baseline']).splitlines()+git('ls-files','--others','--exclude-standard').splitlines()
    expected={i['path'] for i in m['changes']}
    extra=[p for p in paths if p not in expected and not p.startswith(('evidence/acceptance/2.5/','evidence/reviews/2.4/round-01/empty-npm-config/cache/','evidence/reviews/2.5/round-01/'))]
    rebuilt={}
    for category in ['source','documents']:
        parts=[]
        for i in m['changes']:
            name=i['path']
            if name.startswith(('backend/','frontend/','scripts/')) != (category=='source'): continue
            old='' if i['new'] else subprocess.check_output(['git','show',m['baseline']+':'+name],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
            parts.append('diff --git a/'+name+' b/'+name+'\n')
            parts.extend(difflib.unified_diff(old.splitlines(True),(ROOT/name).read_text(encoding='utf-8').splitlines(True),fromfile='/dev/null' if i['new'] else 'a/'+name,tofile='b/'+name,n=3))
        rebuilt[category]=''.join(parts)==(ROOT/'evidence/acceptance/2.5/delivery'/(category+'.patch')).read_bytes().decode('utf-8')
    with tempfile.NamedTemporaryFile(prefix='independent-2-5-',suffix='.patch',delete=False) as f:
        f.write((ROOT/'evidence/acceptance/2.5/delivery/source.patch').read_bytes()); diff=f.name
    with tempfile.NamedTemporaryFile(prefix='independent-2-5-claims-',suffix='.txt',delete=False) as f:
        f.write((ROOT/'evidence/acceptance/2.5/independent-review-request.md').read_bytes()); claims=f.name
    approval=json.loads((ROOT/'evidence/acceptance/2.5/spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    idx=Path(git('rev-parse','--git-path','index'))
    if not idx.is_absolute(): idx=ROOT/idx
    result=dict(head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),index_sha256=sha(idx),index_unchanged=sha(idx)==m['git_index_sha256'],cached_diff=git('diff','--cached','--name-only'),checks=checks,reconstructed_patches_match=rebuilt,unexpected_paths=extra,frozen_block_matches=hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256'],diff_file=diff,claims_file=claims,review_mode='full',source_patch_lines=len(Path(diff).read_text(encoding='utf-8').splitlines()),original_manifest_sha256=sha(ROOT/'evidence/acceptance/2.5/delivery/manifest.json'))
    name='preflight.json' if not (OUT/'preflight.json').exists() else 'final-fingerprints.json'
    (OUT/name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/(name+'.status.txt')).write_text(git('status','--short','--untracked-files=all'),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
def run(label, command):
    if (OUT/(label+'.log')).exists(): raise RuntimeError('Use a fresh label')
    sys.path.insert(0,str(ROOT/'scripts'))
    from verify_bootstrap_runtime import clean_env
    env=clean_env()
    config=OUT/'empty-npm-config'; config.mkdir(exist_ok=True)
    for n in ['user.npmrc','global.npmrc']: (config/n).touch()
    env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(ROOT/'.analysis/review-2-5-npm-cache'))
    command[0]={'python':sys.executable,'npm':shutil.which('npm.cmd'),'node':shutil.which('node')}.get(command[0],command[0])
    started=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
    with (OUT/(label+'.log')).open('w',encoding='utf-8') as f:
        result=subprocess.run(command,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    record=dict(command=command,cwd=str(ROOT),started_at=started,finished_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),exit_code=result.returncode)
    (OUT/(label+'-command.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False)); print((OUT/(label+'.log')).read_text(encoding='utf-8')[-2200:])
    return result.returncode
if __name__=='__main__':
    if sys.argv[1]=='preflight': preflight()
    else: sys.exit(run(sys.argv[1],sys.argv[2:]))
