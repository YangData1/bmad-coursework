from pathlib import Path
from datetime import datetime
import json
OUT=Path(__file__).resolve().parent
def millis(x):return None if x is None else round(datetime.fromisoformat(x).timestamp()*1000)
def public(row):return {k:millis(v) if k in ['expected_end_at','created_at','updated_at','ended_at'] else v for k,v in row.items()}
def main():
 result=json.loads((OUT/'pending-edge/results.json').read_text(encoding='utf-8'));summary=[]
 for mode in result['modes']:
  edge=mode['result'];assert edge['passed'] and len(edge['checks'])==12
  assert mode['before']['head']==mode['after']['head']
  db={r['id']:r for r in mode['after']['registrations']};checks=[]
  def exact(row):assert db[row['id']]==public(row)
  def subsequently_ended(row):
   saved=public(row);actual=db[row['id']]
   for key,value in saved.items():
    if key not in ['version','updated_at','ended_at','end_kind','end_reason','ended_by']:assert actual[key]==value,(key,actual,saved)
   assert actual['version']==saved['version']+1 and actual['ended_at']==actual['updated_at']
   assert actual['end_kind']=='self' and actual['end_reason']=='本人结束' and actual['ended_by']==saved['account_id']
  for check in edge['checks']:
   assert check['passed']
   if check['path']=='new-target-operation':
    exact(check['retiredTarget']);subsequently_ended(check['original']);subsequently_ended(check['saved'])
   else:exact(check['terminal']);subsequently_ended(check['newBefore'])
   checks.append({k:check[k] for k in ['phase','outcome','path','passed']})
  summary.append(dict(mode=mode['mode'],scenarios=len(checks),checks=checks,rows=len(db),third_connection_all_fields=True,edge=edge['version']['product']))
 (OUT/'pending-third-connection-audit.json').write_text(json.dumps(dict(passed=True,modes=summary,note='After snapshots include explicit API self-end cleanup. Plan/ownership/creation fields kept; cleanup increments version once and sets matching end/update time. No additional business execution inferred.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,modes=[dict(mode=m['mode'],scenarios=m['scenarios'],rows=m['rows']) for m in summary])))
if __name__=='__main__':main()
