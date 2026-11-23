"""Additional actual-request / independent-connection checks. Applicant branches only."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import sys
from threading import Event
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
from app import create_app
from app.data.database import opened, transaction
from app.services import membership
from test_membership import prepare, post, BODY

results=[]
def wait_change(change, expected):
    app=create_app({'APP_MODE':'test'})
    try:
        client=app.test_client()
        account,reviewer=prepare(app,client,status='rejected')
        token=client.get('/api/auth/csrf').json['data']['csrf_token']
        attempted=Event()
        original=membership.get_db
        connections=[]
        def get_db():
            db=original()
            connections.append(id(db))
            db.set_trace_callback(lambda sql: attempted.set() if sql=='BEGIN IMMEDIATE' else None)
            return db
        def request():
            response=client.post('/api/me/membership-application',json=BODY|{'expected_version':3},headers={'X-CSRFToken':token})
            return {'status':response.status_code,'body':response.json}
        with ThreadPoolExecutor(max_workers=1) as pool, patch.object(membership,'get_db',get_db):
            with opened(app.config['DATABASE_PATH']) as writer,transaction(writer):
                writer_id=id(writer)
                before=dict(writer.execute('SELECT * FROM membership_applications WHERE account_id=?',(account['id'],)).fetchone())
                future=pool.submit(request)
                assert attempted.wait(10)
                try: future.result(timeout=.05)
                except TimeoutError: blocked=True
                else: raise AssertionError('Request did not overlap held write lock')
                if change=='application_version':
                    writer.execute("UPDATE membership_applications SET version=4,reason='独立评审新版本原因' WHERE account_id=?",(account['id'],))
                else:
                    writer.execute("UPDATE accounts SET membership_status='active',management_role='admin' WHERE id=?",(account['id'],))
                    writer.execute("UPDATE membership_applications SET status='approved',reason=NULL,version=4 WHERE account_id=?",(account['id'],))
                    writer.execute("INSERT INTO verified_profiles VALUES(?,'Old_X','Old_X','核对后的虚构课题组',1,?,2000)",(account['id'],reviewer['id']))
                fixture_row=dict(writer.execute('SELECT * FROM membership_applications WHERE account_id=?',(account['id'],)).fetchone())
            response=future.result(timeout=10)
        with opened(app.config['DATABASE_PATH']) as third:
            after=dict(third.execute('SELECT * FROM membership_applications WHERE account_id=?',(account['id'],)).fetchone())
            account_after=dict(third.execute('SELECT id,membership_status,management_role,auth_version FROM accounts WHERE id=?',(account['id'],)).fetchone())
        assert response['body']['code']==expected
        assert after==fixture_row
        assert writer_id not in connections
        results.append({'case':change,'expected':expected,'request':{'path':'/api/me/membership-application','method':'POST','expected_version':3},'response':response,'request_waiting_proven':blocked,'writer_connection':writer_id,'request_connections':connections,'before':before,'fixture_after':fixture_row,'third_connection_after':after,'account_after':account_after,'fixture_only':True,'passed':True})
    finally:app.extensions['test_directory'].cleanup()

wait_change('application_version','APPLICATION_VERSION_CONFLICT')
wait_change('active_admin_valid_profile','MEMBERSHIP_ACTIVE')
(OUT/'backend-probes.json').write_text(json.dumps({'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'checks':results,'real_smtp_attempts':0,'personal_database_used':False,'fixture_limit':'仅合法申请人状态前置；不是1.4审核或T-02'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps([{'case':r['case'],'status':r['response']['status'],'code':r['response']['body']['code'],'third_connection_preserved':True} for r in results],ensure_ascii=False))
