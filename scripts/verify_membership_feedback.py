"""S13-REVIEW-001：隔离前置推进与实际Edge同页反馈回归；不是正式审核/撤销。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

from verify_runtime import ROOT, free_port, run, server, wait_url


def worker(port, local):
    import waitress
    from verify_membership_runtime import worker as isolated_worker
    original = waitress.serve

    def expose_local_metadata(app, **kwargs):
        # 仅本地忽略目录，既无HTTP控制入口，也不提供真实数据库参数。
        from app.infrastructure.mail import MockSMTP
        assert app.extensions.get('test_directory') is not None
        assert isinstance(app.extensions['mail'], MockSMTP)
        (local/'metadata.json').write_text(json.dumps({'database': str(app.config['DATABASE_PATH'])}), encoding='utf-8')
        return original(app, **kwargs)

    waitress.serve = expose_local_metadata
    isolated_worker(port, local/'credentials.json')


def fixture(database, action, login_name):
    from app.data.database import opened, transaction
    with opened(database) as db, transaction(db):
        account = dict(db.execute('SELECT id,membership_status,management_role FROM accounts WHERE login_name=?', (login_name,)).fetchone())
        reviewer = db.execute("SELECT id FROM accounts WHERE login_name='Fixture_核对人'").fetchone()[0]
        before = dict(db.execute('SELECT * FROM membership_applications WHERE account_id=?', (account['id'],)).fetchone())
        now = time.time_ns()//1_000_000
        if action == 'approve':
            assert before['status'] == 'pending' and account['membership_status'] != 'active'
            db.execute("UPDATE membership_applications SET status='approved',reason=NULL,version=version+1,reviewer_id=?,reviewed_at=? WHERE account_id=?", (reviewer,now,account['id']))
            db.execute("UPDATE accounts SET membership_status='active',management_role='member' WHERE id=?", (account['id'],))
            db.execute('INSERT INTO verified_profiles VALUES(?,?,?,?,1,?,?) ON CONFLICT(account_id) DO UPDATE SET platform_account=excluded.platform_account,platform_key=excluded.platform_key,research_group=excluded.research_group,version=verified_profiles.version+1,verified_by=excluded.verified_by,verified_at=excluded.verified_at',
                       (account['id'],before['proposed_platform_account'],before['proposed_platform_account'],before['proposed_research_group'],reviewer,now))
        elif action == 'reject':
            assert before['status'] == 'pending' and account['membership_status'] != 'active'
            db.execute("UPDATE membership_applications SET status='rejected',reason='隔离前置：请补正课题组对应关系',version=version+1,reviewer_id=?,reviewed_at=? WHERE account_id=?", (reviewer,now,account['id']))
        elif action == 'revoke':
            assert account['membership_status'] == 'active' and account['management_role'] == 'member'
            db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?", (account['id'],))
        else:
            raise ValueError('未知隔离前置')
    with opened(database) as third:
        after = dict(third.execute('SELECT * FROM membership_applications WHERE account_id=?', (account['id'],)).fetchone())
        current = dict(third.execute('SELECT id,membership_status,management_role FROM accounts WHERE id=?', (account['id'],)).fetchone())
        assert third.execute('PRAGMA foreign_key_check').fetchone() is None
    return dict(action=action,login_name=login_name,before=before,after=after,account_before=account,account_after=current,
                independent_connection=True,third_connection_verified=True,fixture_only=True)


def execute(base, destination, local, env):
    helper_source = ROOT/'scripts/verify_membership_edge.mjs'
    body_source = ROOT/'scripts/verify_membership_feedback.mjs'
    script = local/'probe.mjs'
    script.write_text(helper_source.read_text(encoding='utf-8').split('const checks=[],measurements=[]')[0] + body_source.read_text(encoding='utf-8'), encoding='utf-8')
    node_env = dict(env, MEMBERSHIP_TEST_PASSWORD=json.loads((local/'credentials.json').read_text(encoding='utf-8'))['password'], MEMBERSHIP_FEEDBACK_SIGNAL=str(local/'step'))
    database = Path(json.loads((local/'metadata.json').read_text(encoding='utf-8'))['database']).resolve()
    assert database.name == 'test.sqlite3' and database.parent.parent == Path(tempfile.gettempdir()).resolve()
    actions = [('approve','Apply_新'),('revoke','Apply_新'),('reject','Apply_新'),('approve','Apply_新'),('reject','Apply_开发')]
    with (destination/'edge.log').open('w',encoding='utf-8') as log:
        process = subprocess.Popen([shutil.which('node'),str(script),base,str(destination)],cwd=ROOT,env=node_env,stdout=log,stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        records = []
        try:
            for index,(action,login_name) in enumerate(actions,1):
                signal = local/f'step-{index}'
                deadline = time.monotonic()+25
                while not Path(str(signal)+'.ready').exists():
                    if process.poll() is not None:
                        code=process.wait()
                        raise RuntimeError(f'Edge在第{index}步之前退出{code}；查看独立失败结果。')
                    if time.monotonic()>deadline: raise RuntimeError('Edge未到达隔离前置检查点。')
                    time.sleep(.04)
                record=fixture(database,action,login_name);records.append(record)
                (destination/'database-results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                Path(str(signal)+'.done').write_text('done',encoding='utf-8')
            if process.wait(timeout=30): raise RuntimeError('Edge反馈回归未通过，查看failure.json。')
        finally:
            if process.poll() is None: process.kill();process.wait(timeout=10)


def verify(destination, paths):
    destination.mkdir(parents=True,exist_ok=False)
    env={k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING']='utf-8'
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    run([npm,'--prefix','frontend','run','build'],ROOT,env,destination,'build')
    for source in paths:
        out=destination/source;out.mkdir()
        local=ROOT/'.analysis'/('membership-feedback-'+secrets.token_hex(6));local.mkdir(parents=True)
        port,vite_port=free_port(),free_port()
        command=[sys.executable,str(Path(__file__).resolve()),'--worker','--port',str(port),'--local',str(local)]
        with server(command,ROOT,env,out/'worker.log'):
            base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
            if source=='waitress': execute(base,out,local,env)
            else:
                vite_env=dict(env,BACKEND_PORT=str(port))
                with server([npm,'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,vite_env,out/'vite.log'):
                    base=f'http://127.0.0.1:{vite_port}';wait_url(base)
                    execute(base,out,local,env)
    result=dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                paths=paths,source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['frontend/src/membership.js','frontend/tests/membership.test.js','scripts/verify_membership_feedback.py','scripts/verify_membership_feedback.mjs','scripts/verify_membership_edge.mjs']},
                real_mail_attempts=0,personal_database_used=False,fixture_only=True,independent_review=False,human_acceptance=None,
                boundary='前置仅推进临时库合法状态，不是1.4审核/1.6撤销/T-02，不计真实业务闭环。')
    (destination/'runtime-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'backend'))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output');parser.add_argument('--paths',nargs='+',choices=['waitress','vite'],default=['waitress','vite'])
    parser.add_argument('--worker',action='store_true');parser.add_argument('--port',type=int);parser.add_argument('--local')
    args=parser.parse_args()
    if args.worker: worker(args.port,Path(args.local))
    elif args.output: verify(Path(args.output).resolve(),args.paths)
    else: parser.error('指定--output新的证据目录。')
