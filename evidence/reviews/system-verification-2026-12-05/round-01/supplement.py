"""Additional read-only lineage, NFR and O26 raw-record cross-checks."""
from pathlib import Path
import collections
import hashlib
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
B=ROOT/'evidence/system-verification/2026-12-05-02'
def read(p): return p.read_text(encoding='utf-8-sig')
def data(p): return json.loads(read(p))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
out={}
base=ROOT/'evidence/system-verification/2026-12-05-01/o26-capture-03'
for mode in ['demo','development']:
    trace=data(base/mode/'edge/trace.json')['events']
    result=data(base/mode/'edge/results.json')
    responses=[e for e in trace if e['event']=='context-response']
    out[mode]=dict(trace_events=len(trace),observations=len(result['observations']),
        observation_kinds=dict(collections.Counter(e['kind'] for e in result['observations'])),
        controlled=result['controlled'],context_responses=len(responses),
        statuses=dict(collections.Counter(str(e.get('status')) for e in responses)),
        without_request_id=[e for e in responses if not e.get('request_id')],
        synthetic_response_ids=[e['request_id'] for e in responses if e.get('injected')],
        real_responses_valid=all(e['status']==200 and e.get('request_id') and e.get('cache')=='no-store' for e in responses if not e.get('injected')),
        patches=result['patch_requests'],natural_root_cause_reproduced=result['natural_root_cause_reproduced'],
        source_hashes_match=all(sha(ROOT/p)==h for p,h in next(m for m in data(base/'results.json')['modes'] if m['mode']==mode)['source'].items()))
nfr=data(B/'nfr-evidence.json')
rounds=nfr['nfr2_rounds'];raw=[]
for line in read(ROOT/nfr['source']).splitlines():
    if 'NFR2 ' in line:raw.append(json.loads(line.split('NFR2 ',1)[1]))
projected=[dict(category=r['category'],round=r['round'],passed=r['passed'],responses=[v['status'] for v in r['responses']],third_connection=r['third_connection'],independent_connections=len({t['connection'] for t in r['trace']})) for r in raw]
out['nfr2']=dict(raw_log_rounds=len(raw),raw_matches_verification=rounds==projected,
    all_overlap=all(max(v['started_ns'] for v in r['responses'])<min(v['finished_ns'] for v in r['responses']) for r in raw),
    all_distinct_connections=all(len({t['connection'] for t in r['trace']})==2 and r['third_connection'] not in {t['connection'] for t in r['trace']} for r in raw))
log=read(ROOT/'evidence/reviews/3.3/round-01/frontend-independent.log')
out['frontend']=dict(tests_619='tests 619' in log,pass_619='pass 619' in log,fail_zero='fail 0' in log,skipped_zero='skipped 0' in log)
out['commands']=data(OUT/'audit-results.json')['checks']['commands']
out['restore']=data(OUT/'audit-results.json')['checks']['restore']
save('supplement-results-02.json',out)
print(json.dumps(out,ensure_ascii=False,indent=2))
