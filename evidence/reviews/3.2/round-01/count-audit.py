"""Check development run/collection arithmetic without calling it a final full run."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[4]
DEV=ROOT/'evidence/acceptance/3.2'
OUT=Path(__file__).resolve().parent
def read(name): return (DEV/name).read_text(encoding='utf-8')
def record(name): return json.loads(read(name+'-command.json'))
full=record('backend-all-01'); final=record('backend-final-03'); collected=record('backend-collect-final')
nodes=[line for line in read('backend-collect-final.log').splitlines() if line.startswith('backend/tests/') and '::' in line]
subset=[n for n in nodes if Path(n.split('::')[0]).name.startswith('test_administration_demotion')]
added=[n for n in subset if '::test_waiting_demote_rechecks_current_actor_and_target[' in n or n.endswith('::test_waiting_old_appointment_rejects_real_appointment_demotion_cycle')]
assert len(nodes)==999 and len(set(nodes))==999 and len(subset)==64 and len(added)==4
assert '995 passed' in read('backend-all-01.log') and '64 passed' in read('backend-final-03.log') and '999 tests collected' in read('backend-collect-final.log')
assert full['returncode']==final['returncode']==collected['returncode']==0
assert '--collect-only' not in full['command'] and '--collect-only' not in final['command'] and '--collect-only' in collected['command']
fp0,fp1=full['source_fingerprints'],final['source_fingerprints']
backend_changed=[n for n,h in fp1.items() if n.startswith('backend/') and fp0.get(n)!=h]
assert sorted(backend_changed)==sorted(['backend/tests/test_administration_demotion.py','backend/tests/test_administration_demotion_concurrency.py','backend/tests/test_administration_demotion_continuity.py'])
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in fp1.items() if n.startswith('backend/'))
rounds=[json.loads(line.split('NFR2 ',1)[1]) for line in read('backend-all-01.log').splitlines() if 'NFR2 ' in line]
assert Counter(r['category'] for r in rounds)==Counter(A=10,B=10,C=10)
assert all(r['passed'] and r['file_database'] and len({x['connection'] for x in r['trace']})==2 for r in rounds)
summary={'development_full_run':{'passed':995,'log':'backend-all-01.log','command':full['command']},
 'development_final_subset':{'passed':64,'previous_subset_count':60,'added_count':4,'added_nodeids':added,'command':final['command']},
 'final_collection_only':{'count':999,'executed':False,'command':collected['command']},
 'union':{'count':995+4,'arithmetic':'995 + (64 - 60) = 999','is_a_single_final_full_execution':False},
 'changed_backend_files_between_runs':backend_changed,'product_backend_unchanged_between_runs':True,
 'final_backend_fingerprints_match':True,'collected_by_file':dict(Counter(n.split('::')[0] for n in nodes)),
 'nfr2_development_actual_rounds':dict(Counter(r['category'] for r in rounds)),
 'evidence_limit':'Original full run uses terse pytest output; final collection identifies final nodeids. The union is corroborated by counts, source fingerprints and the four added waiting cases; it is not a separately observed final 999-case execution.'}
(OUT/'count-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='collected_by_file'},ensure_ascii=False,indent=2))
