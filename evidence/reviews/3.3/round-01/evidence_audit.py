"""Read-only audit of developer evidence; distinguishes execution from collection."""
from audit import ROOT, OUT, read, sha, save
import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')

directory=ROOT/'evidence/acceptance/3.3'
summary=read('evidence/acceptance/3.3/verification-summary.json')
def shape(v):
    if isinstance(v,dict): return {k:shape(x) if isinstance(x,dict) else ('list:'+str(len(x)) if isinstance(x,list) else x) for k,x in v.items()}
    return type(v).__name__
print('Developer verification structure:',json.dumps(shape(summary),ensure_ascii=False))
commands=[]
for name in ['backend-regression-01','backend-collect-only-01','frontend-final-03','build-final-03','runtime-final-05','back-shared-final-02','role-focus-regression-01','notice-ack-regression-01','demotion-regression-final-02','password-regression-01']:
    data=read('evidence/acceptance/3.3/'+name+'-command.json')
    fp=data['source_fingerprints']
    groups={}
    for prefix in ['backend/','frontend/','scripts/']:
        entries={p:h for p,h in fp.items() if p.startswith(prefix)}
        groups[prefix]={'count':len(entries),'mismatches':[p for p,h in entries.items() if sha(ROOT/p)!=h]}
    log=(directory/(name+'.log')).read_text(encoding='utf-8')
    commands.append(dict(label=name,command=data['command'],returncode=data['returncode'],groups=groups,summary_lines=[line for line in log.splitlines() if re.search(r'^\d+ passed|^\d+ tests collected|# tests|# pass|# fail|built in|^TEST_ISOLATION|^ℹ (tests|pass|fail)',line)][-8:]))
results=[]
for name in ['runtime-final-05','back-shared-final-02','role-focus-regression-01','notice-ack-regression-01','demotion-regression-final-02','password-regression-01']:
    data=read('evidence/acceptance/3.3/'+name+'/results.json')
    modes=[]
    for mode in data.get('modes',[]):
        edge=mode.get('edge',mode)
        checks=edge.get('checks',[])
        detail={}
        if name=='password-regression-01':
            detail=read('evidence/acceptance/3.3/'+name+'/'+mode['mode']+'/edge/results.json')
        modes.append(dict(mode=mode.get('mode'),passed=edge.get('passed',mode.get('passed')),check_count=len(checks),checks=checks,restart_persistent=mode.get('restart_persistent'),version=edge.get('version'),details=detail))
    results.append(dict(label=name,top_keys=list(data),modes=modes))
save('developer-evidence-audit.json',dict(commands=commands,browser=results,summary_shape=shape(summary)))
for c in commands:print(json.dumps({k:v for k,v in c.items() if k!='command'},ensure_ascii=False))
for r in results:print(r['label'],[(m['mode'],m['passed'],m['check_count']) for m in r['modes']])
