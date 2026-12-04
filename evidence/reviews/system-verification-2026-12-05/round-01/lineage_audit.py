"""Check original execution fingerprints and original acceptance decisions."""
from pathlib import Path
import hashlib
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
def data(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
result={}
accepted=data(ROOT/'evidence/acceptance/3.3/accepted-manifest.json')
original=data(ROOT/'evidence/reviews/3.3/round-01/backend-full-independent-command.json')
accepted_hashes={e['path']:e['sha256'] for e in accepted['source_files']+accepted['build_files']}
result['original_1099_command']=dict(returncode=original['returncode'],head=original['head'],fingerprints=len(original['fingerprints']),
    mismatch_with_acceptance=[p for p,h in original['fingerprints'].items() if p in accepted_hashes and h!=accepted_hashes[p]],
    current_changes=[p for p,h in original['fingerprints'].items() if sha(ROOT/p)!=h])
index=data(ROOT/'evidence/system-verification/2026-12-05-02/ac-index.json')
decisions=[]
for story in index['stories']:
    record=data(ROOT/f'evidence/acceptance/{story}/acceptance-decision.json')
    points=record.get('story_points',record.get('accepted_points'))
    quote=record.get('user_quote',record.get('user_statement',record.get('user_reply',record.get('user_message'))))
    decisions.append(dict(story=story,quote=quote,points=points,decision=record.get('decision'),accepted=record.get('accepted'),status=record.get('status',record.get('native_status'))))
result['decisions']=decisions
result['points_sum']=sum(r['points'] for r in decisions)
result['all_quotes_present']=all(r['quote'] for r in decisions)
result['ac_counts']={s:v['ac_rows'] for s,v in index['stories'].items()}
(OUT/'lineage-audit-02.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
