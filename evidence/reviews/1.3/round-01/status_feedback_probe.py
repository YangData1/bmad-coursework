"""Independent applicant-only status refresh probe, using a legal isolated fixture."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'backend'))
from verify_runtime import free_port, server, wait_url

def worker(port, local):
    import waitress
    from verify_membership_runtime import worker as original_worker
    original_serve = waitress.serve
    def serve_with_metadata(app, **kwargs):
        (local/'metadata.json').write_text(json.dumps({'database':str(app.config['DATABASE_PATH'])}),encoding='utf-8')
        return original_serve(app, **kwargs)
    waitress.serve = serve_with_metadata
    original_worker(port,local/'credentials.json')

def probe():
    from app.data.database import opened, transaction
    destination=OUT/'status-feedback-runtime'
    destination.mkdir(exist_ok=False)
    local=ROOT/'.analysis'/('s13-round01-feedback-'+secrets.token_hex(6))
    local.mkdir(parents=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING']='utf-8'
    port=free_port()
    helper_source=ROOT/'scripts/verify_membership_edge.mjs'
    helper=helper_source.read_text(encoding='utf-8').split('const checks=[],measurements=[]')[0]
    body=OUT/'status-feedback-probe.mjs'
    script=local/'probe.mjs'
    script.write_text(helper+body.read_text(encoding='utf-8'),encoding='utf-8')
    (destination/'provenance.json').write_text(json.dumps({'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'helper_source':helper_source.relative_to(ROOT).as_posix(),'helper_sha256':hashlib.sha256(helper_source.read_bytes()).hexdigest(),'body_sha256':hashlib.sha256(body.read_bytes()).hexdigest(),'generated_helper_policy':'仅.analysis，随机口令仅worker本机文件和进程内存；不导出'},ensure_ascii=False,indent=2),encoding='utf-8')
    with server([sys.executable,str(Path(__file__).resolve()),'--worker',str(port),str(local)],ROOT,env,destination/'worker.log'):
        wait_url(f'http://127.0.0.1:{port}/api/system/status')
        database=json.loads((local/'metadata.json').read_text(encoding='utf-8'))['database']
        env['MEMBERSHIP_TEST_PASSWORD']=json.loads((local/'credentials.json').read_text(encoding='utf-8'))['password']
        signal=local/'fixture'
        env['S13_REVIEW_SIGNAL']=str(signal)
        with (destination/'edge.log').open('w',encoding='utf-8') as log:
            process=subprocess.Popen([shutil.which('node'),str(script),f'http://127.0.0.1:{port}',str(destination)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            try:
                deadline=time.monotonic()+25
                while not Path(str(signal)+'.ready').exists():
                    if process.poll() is not None or time.monotonic()>deadline: raise RuntimeError('Edge did not reach pending fixture checkpoint; see edge.log')
                    time.sleep(.05)
                # Legal fixture replaces future reviewer action only. This is NOT a product endpoint.
                with opened(database) as db,transaction(db):
                    account=db.execute("SELECT id FROM accounts WHERE login_name='Apply_新'").fetchone()[0]
                    reviewer=db.execute("SELECT id FROM accounts WHERE login_name='Fixture_核对人'").fetchone()[0]
                    before=dict(db.execute('SELECT * FROM membership_applications WHERE account_id=?',(account,)).fetchone())
                    now=time.time_ns()//1_000_000
                    db.execute("UPDATE membership_applications SET status='approved',version=version+1,reviewer_id=?,reviewed_at=? WHERE account_id=?",(reviewer,now,account))
                    db.execute("UPDATE accounts SET membership_status='active' WHERE id=?",(account,))
                    db.execute('INSERT INTO verified_profiles VALUES(?,?,?,?,1,?,?)',(account,before['proposed_platform_account'],before['proposed_platform_account'],before['proposed_research_group'],reviewer,now))
                with opened(database) as third:
                    after=dict(third.execute('SELECT * FROM membership_applications WHERE account_id=?',(account,)).fetchone())
                    actual=dict(third.execute('SELECT id,membership_status,management_role FROM accounts WHERE id=?',(account,)).fetchone())
                (destination/'database-result.json').write_text(json.dumps({'before':before,'after':after,'account':actual,'independent_connection':True,'third_connection_verified':True,'fixture_only':True},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                Path(str(signal)+'.done').write_text('done',encoding='utf-8')
                code=process.wait(timeout=30)
                if code: raise RuntimeError('Edge probe failed; preserve edge.log')
                result=json.loads((destination/'result.json').read_text(encoding='utf-8'))
                print(json.dumps({'probe_exit':code,'stale_notice_reproduced':result['findings'][0]['stale_success_notice'],'actual_membership':actual['membership_status']},ensure_ascii=False))
            finally:
                if process.poll() is None: process.kill();process.wait()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(int(sys.argv[2]),Path(sys.argv[3]))
    else:probe()
