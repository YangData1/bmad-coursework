"""修复新增字段的外部时间契约核对；反例另列，不改产品。"""
from pathlib import Path
import sys,json
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import review_runtime as harness
from app.data.database import opened
lab=harness.lab
private=json.loads((lab.RUNTIME/'private-login.json').read_text(encoding='utf-8'))
app=harness.application()
head=lab.login(app,private['accounts'][0]['login_name'],private['accounts'][0].get('password',private['password']))
member=lab.login(app,private['accounts'][2]['login_name'],private['password'])
payload={'name':'独立时间契约核验 '+lab.now(),'description':'只核对已批准的接口时间表示'}
token=head.get('/api/auth/csrf').json['data']['csrf_token']
created=head.post('/api/management/servers',json=payload,headers={'X-CSRFToken':token})
assert created.status_code==201
server=created.json['data']['server']; listed=member.get('/api/servers')
readback=next(x for x in listed.json['data']['servers'] if x['id']==server['id'])
with opened(lab.checked_database('baseline.sqlite3')) as db:
    row=dict(db.execute('SELECT * FROM servers WHERE id=?',(server['id'],)).fetchone())
expected=datetime.fromtimestamp(row['updated_at']/1000,timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
report={'at':lab.now(),'finding_id':'Y21-F03','event_id':'Y21-E03','source':'technical-contract.md §1 第7行：时刻库存UTC毫秒，接口转换为带Z的ISO8601；PC-12输出Z约束',
 'request':{'method':'POST','path':'/api/management/servers','body':payload},'create_response':{'status':created.status_code,'body':created.json},
 'read_response':{'status':listed.status_code,'selected_server':readback},'database':row,
 'expected_api_updated_at':expected,'actual_json_type':type(server['updated_at']).__name__,
 'expectation_satisfied':isinstance(server['updated_at'],str) and server['updated_at']==expected,
 'storage_contract_satisfied':isinstance(row['updated_at'],int),
 'introduced_in_fix': 'first-delivery创建/读取响应没有updated_at；本次修改backend/app/data/servers.py首次将库存毫秒直接暴露到接口',
 'impact':'按正式接口契约解析ISO8601的调用者不能消费该字段；前端直接new Date(number)可显示北京时间，不代表统一API时间契约已满足。',
 'blocked_events':lab.BLOCKED}
(lab.RUNTIME/'timestamp-contract.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'counterexample_confirmed':not report['expectation_satisfied'],'storage_contract_satisfied':report['storage_contract_satisfied'],'actual_json_type':report['actual_json_type']}))
