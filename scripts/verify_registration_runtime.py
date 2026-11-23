"""故事1.1隔离进程/Edge开发自检：强制MockSMTP，无真实发信。"""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys

from verify_runtime import ROOT, free_port, http, run, server, wait_url


def worker(database, port, clock):
    sys.path.insert(0, str(ROOT/'backend'))
    from app import create_app
    from app.data.migrations import upgrade
    from app.infrastructure.mail import MockSMTP
    from app.services import registration
    from waitress import serve
    config=dict(APP_MODE='bootstrap',DATABASE_PATH=database,SECRET_KEY=secrets.token_hex(32),OTP_HMAC_KEY=secrets.token_hex(32),SMTP_HOST='',SMTP_PORT=465,SMTP_TLS_MODE='',SMTP_USERNAME='',SMTP_FROM='',SMTP_APP_PASSWORD='')
    upgrade(database)
    app=create_app(config)
    # 只在此独立验证进程注入模拟收件和时钟，正式应用没有测试API。
    app.extensions['mail']=MockSMTP()
    registration.secrets.randbelow=lambda n:1234
    registration.now_ms=lambda:int(Path(clock).read_text(encoding='utf-8'))
    serve(app,host='127.0.0.1',port=port)


def verify(destination):
    if destination.exists():
        raise RuntimeError('输出目录已存在，请使用新路径，保留原始失败证据。')
    destination.mkdir(parents=True)
    scratch=ROOT/'.analysis'/f'registration-{__import__("time").time_ns()}'
    scratch.mkdir(parents=True)
    database=scratch/'registration.sqlite3';clock=scratch/'clock.txt'
    clock.write_text('1800000000000',encoding='utf-8')
    env={k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING']='utf-8'
    node=shutil.which('node');npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    run([npm,'--prefix','frontend','run','build'],ROOT,env,destination,'build')
    port=free_port();vite_port=free_port();env['BACKEND_PORT']=str(port)
    worker_cmd=[sys.executable,str(Path(__file__).resolve()),'--worker','--database',str(database),'--port',str(port),'--clock',str(clock)]
    base=f'http://127.0.0.1:{port}'
    with server(worker_cmd,ROOT,env,destination/'waitress.log'):
        wait_url(base+'/api/system/status')
        for path in ('/register','/login'):
            assert http(base+path)[0]==200
        for path in ('/api/missing','/assets/missing.js','/unknown'):
            assert http(base+path)[0]==404
        run([node,'scripts/verify_registration_edge.mjs',base,str(destination),str(clock)],ROOT,env,destination,'edge')
        with server([npm,'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,destination/'vite.log'):
            vite=f'http://127.0.0.1:{vite_port}'
            wait_url(vite)
            expected_schema=len(list((ROOT/'backend/migrations').glob('*.sql')))
            assert json.loads(http(vite+'/api/system/status')[1])['data']['schema_version']==expected_schema
            assert http(vite+'/register')[0]==200
    def state():
        db=sqlite3.connect(database)
        try:
            return {'accounts':db.execute('SELECT id,login_key,email_key,membership_status,management_role,password_hash FROM accounts ORDER BY id').fetchall(),'challenges':db.execute('SELECT flow_id,generation,consumed_at,failed_attempts FROM email_challenges ORDER BY id').fetchall(),'flows':db.execute('SELECT id,account_id,closed_at FROM email_flows ORDER BY id').fetchall()}
        finally: db.close()
    before=state()
    assert len(before['accounts'])==2
    assert all(a[3:5]==('none','member') and a[5].startswith('scrypt:') for a in before['accounts'])
    assert all(c[2] is not None for c in before['challenges'])
    with server(worker_cmd,ROOT,env,destination/'restart.log'):
        wait_url(base+'/api/system/status')
        assert state()==before
    report={'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'baseline_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip(),'state':'故事1.1未提交工作区，指纹见评审manifest','python':sys.version,'sqlite':sqlite3.sqlite_version,'mail':'强制MockSMTP及固定虚构测试码；没有真实QQ网络调用','checks':['Waitress构建同源/深链接/JSON404','Edge实际两步/键盘/错误/丢失响应后核对','Vite代理和注册深链接','重启后稳定账号ID/键/哈希/none-member/消费关闭结果不变'],'third_connection':{'account_ids':[a[0] for a in before['accounts']],'account_count':2,'consumed_count':len(before['challenges']),'closed_count':len(before['flows'])},'locks':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ('uv.lock','frontend/package-lock.json')}}
    (destination/'runtime-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output');parser.add_argument('--worker',action='store_true')
    parser.add_argument('--database');parser.add_argument('--clock');parser.add_argument('--port',type=int)
    args=parser.parse_args()
    if args.worker: worker(args.database,args.port,args.clock)
    else: verify(Path(args.output).resolve())
