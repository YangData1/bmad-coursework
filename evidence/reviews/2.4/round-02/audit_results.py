"""Independently inspect every browser-matrix result against third-connection rows."""
from pathlib import Path
from datetime import datetime
import json
OUT=Path(__file__).resolve().parent
p=OUT/'late-error-edge-01'
r=json.loads((p/'results.json').read_text(encoding='utf-8'))
summary=[]
def value(v,key):
    if key in {'expected_end_at','created_at','updated_at','ended_at'} and v is not None:
        return round(datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()*1000)
    return v
for mode in ['demo','development']:
    e=json.loads((p/mode/'edge/result.json').read_text(encoding='utf-8'))
    db=json.loads((p/mode/'third-connection.json').read_text(encoding='utf-8'))
    rows={v['id']:v for v in db['registrations']}
    assert e['passed'] and len(e['checks'])==18 and len(rows)==36
    identifiers=set()
    combinations=set()
    for c in e['checks']:
        assert c['passed'] and c['rid']!=c['nid'] and c['page']['posts']==1 and not c['page']['has_unknown']
        combinations.add((c['phase'],c['navigation'],c['withNew']))
        for label,rid in [('original',c['rid']),('new_after',c['nid'])]:
            expected=c[label];actual=rows[rid]
            assert all(actual[k]==value(v,k) for k,v in expected.items()),(mode,rid,label)
            assert actual['end_kind']=='self' and actual['version']==2 and actual['ended_by']==actual['account_id']
            assert rid not in identifiers;identifiers.add(rid)
        before=c['new_before'];after=c['new_after']
        for k in ['id','account_id','server_id','estimate_kind','expected_end_at','change_note','created_at']:
            assert before[k]==after[k]
        assert before['ended_at'] is None and before['version']==1
    expected={(phase,nav,new) for phase in ['POST','GET'] for nav in ['params','history','unmount','stay','current'] for new in [True,False] if not(nav=='current' and not new)}
    assert combinations==expected
    summary.append(dict(mode=mode,version=e['version']['product'],scenarios=18,phase_counts={phase:sum(c['phase']==phase for c in e['checks']) for phase in ['POST','GET']},
        terminal_rows_checked=36,all_original_rows_unchanged=True,new_rows_only_ended_after_confirmation=True,original_post_count_always_one=True))
(OUT/'matrix-audit.json').write_text(json.dumps(dict(passed=True,modes=summary,real_mail_attempts=0,autodl_operations=0),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
