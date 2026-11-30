from pathlib import Path
import hashlib,json,sqlite3,sys
from contextlib import closing
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-03'
with closing(sqlite3.connect(ROOT/'runtime/baseline.sqlite3')) as db:
 db.row_factory=sqlite3.Row
 result={'servers':[dict(r) for r in db.execute('SELECT * FROM servers ORDER BY id')],'schema_migrations':[dict(r) for r in db.execute('SELECT * FROM schema_migrations ORDER BY version')],'tables':{}}
 for table in ['accounts','verified_profiles','administration_head']:
  rows=[tuple(r) for r in db.execute('SELECT * FROM '+table+' ORDER BY rowid')];result['tables'][table]={'count':len(rows),'sha256':hashlib.sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest()}
if sys.argv[1]=='before':
 (OUT/'restart-before.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print('restart-before saved')
else:
 previous=json.loads((OUT/'restart-before.json').read_text());report={'same_all_server_fields':result['servers']==previous['servers'],'schema_history_unchanged':result['schema_migrations']==previous['schema_migrations'],'accounts_profile_head_unchanged':result['tables']==previous['tables'],'before':'restart-before.json','after':result}
 (OUT/'restart-persistence.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if isinstance(v,bool)}));assert all(v for v in report.values() if isinstance(v,bool))
