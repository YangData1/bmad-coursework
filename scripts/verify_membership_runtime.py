"""1.3隔离运行与人工前置；临时库/MockSMTP，fixture不是真实审核或撤销。"""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time

from verify_runtime import ROOT, free_port, http, run, server, wait_url

ACCOUNTS = [('Apply_新',None,'none'), ('Apply_拒','rejected','none'),
            ('Apply_撤','approved','revoked'), ('Apply_有效','approved','active'),
            ('Apply_待','pending','none'), ('Apply_他','rejected','none'),
            ('Apply_开发',None,'none'),
            ('Fixture_核对人','approved','active')]


def worker(port, credentials):
    # test在读取个人配置前即隔离；后续仅限制为当前bootstrap权限，不切换发送通道。
    sys.path.insert(0,str(ROOT/'backend'))
    from app import create_app
    from app.data.database import opened, transaction
    from waitress import serve
    app=create_app({'APP_MODE':'test'})
    app.config['APP_MODE']='bootstrap'
    password=secrets.token_urlsafe(24)
    credentials=Path(credentials).resolve()
    local=(ROOT/'.analysis').resolve()
    if not credentials.is_relative_to(local):
        raise RuntimeError('隔离登录资料只能写入被Git忽略的.analysis目录。')
    credentials.parent.mkdir(parents=True,exist_ok=True)
    # 随机工具口令仅供本机，不进入聊天、证据、参数或Git；停止工具后失效。
    credentials.write_text(json.dumps({'password':password,'accounts':[name for name,_,_ in ACCOUNTS]},ensure_ascii=False,indent=2),encoding='utf-8')
    def post(client,path,payload):
        token=client.get('/api/auth/csrf').json['data']['csrf_token']
        return client.post('/api/'+path,json=payload,headers={'X-CSRFToken':token})
    ids=[]
    for i,(name,status,membership) in enumerate(ACCOUNTS):
        client=app.test_client()
        flow=post(client,'auth/register/start',dict(login_name=name,email=f'fixture-{i}@example.org',password=password)).json['data']
        code=re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)
        payload={k:flow[k] for k in ('flow_id','flow_token','generation','submission_version','email')}
        assert post(client,'auth/register/complete',payload|{'code':code}).json['code']=='REGISTERED'
        logged=post(client,'auth/login',dict(identifier=name,password=password))
        assert logged.status_code==200
        ids.append(logged.json['data']['account']['account_id'])
        if status=='pending':
            assert post(client,'me/membership-application',dict(platform_account='PendingPlatform',research_group='虚构待审组',expected_version=None)).status_code==200
    # 尚未引入的审核/撤销状态，仅在临时库准备；没有产品测试API、网页自批或T-02。
    reviewer=ids[-1]
    fixture_time=time.time_ns()//1_000_000-2000
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        for i,((name,status,membership),account_id) in enumerate(zip(ACCOUNTS,ids)):
            db.execute('UPDATE accounts SET membership_status=?,management_role=?,revocation_seq=? WHERE id=?',
                       (membership,'admin' if account_id==reviewer else 'member',1 if membership=='revoked' else 0,account_id))
            if status in {'approved','rejected'}:
                platform=f'FixturePlatform-{i}'
                group='虚构课题组-'+str(i)
                reason=('请依据现实对应关系补正。\n'+'长原因可完整查看；'*65+'<script>fixture_text_only</script>') if name=='Apply_拒' else 'PRIVATE_OTHER_REASON_仅本人'
                db.execute('INSERT INTO membership_applications VALUES(?,?,?,?,?,3,?,?,?)',
                           (account_id,platform,group,status,reason if status=='rejected' else None,reviewer,fixture_time,fixture_time+1000))
                if status=='approved':
                    db.execute('INSERT INTO verified_profiles VALUES(?,?,?,?,1,?,?)',(account_id,platform,platform,group,reviewer,fixture_time+1000))
    print('故事1.3隔离测试已准备：虚构账号、临时库、MockSMTP；结果fixture不是真实审核/撤销。随机登录资料仅在.analysis本机文件。',flush=True)
    try:
        serve(app,host='127.0.0.1',port=port)
    finally:
        app.extensions['test_directory'].cleanup()


def verify(destination):
    if destination.exists(): raise RuntimeError('输出已存在，请使用新轮次保留失败。')
    destination.mkdir(parents=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING']='utf-8'
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm');node=shutil.which('node')
    run([npm,'--prefix','frontend','run','build'],ROOT,env,destination,'build')
    port,vite_port=free_port(),free_port()
    credentials=ROOT/'.analysis'/('membership-'+secrets.token_hex(6)+'.json')
    with server([sys.executable,str(Path(__file__).resolve()),'--worker','--port',str(port),'--credentials-file',str(credentials)],ROOT,env,destination/'waitress.log'):
        base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
        for page in ['/login','/account','/membership']: assert http(base+page)[0]==200
        assert http(base+'/api/me/membership-application')[0]==401
        env['MEMBERSHIP_TEST_PASSWORD']=json.loads(credentials.read_text(encoding='utf-8'))['password']
        run([node,'scripts/verify_membership_edge.mjs',base,str(destination/'waitress-edge')],ROOT,env,destination,'waitress-edge')
        env['BACKEND_PORT']=str(port)
        with server([npm,'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,destination/'vite.log'):
            vite=f'http://127.0.0.1:{vite_port}';wait_url(vite)
            run([node,'scripts/verify_membership_edge.mjs',vite,str(destination/'vite-edge'),'--smoke'],ROOT,env,destination,'vite-edge')
    result=dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                code_state='故事1.3未提交；准确指纹见review manifest',python=sys.version,
                locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},
                checks=['真实注册/登录/本人提交/刷新/重登','合法fixture结果展示/补正/重申/隐私','Waitress及Vite真实Edge/键盘/窗口/异常'],
                real_mail_attempts=0,personal_database_used=False,independent_review=False,human_acceptance=None,
                fixture_limit='已获批/拒绝/撤销状态只是合法隔离前置；未执行真实审核、撤销或F1获批闭环')
    (destination/'runtime-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output');parser.add_argument('--worker',action='store_true');parser.add_argument('--port',type=int,default=8013)
    parser.add_argument('--credentials-file',default=str(ROOT/'.analysis/membership-test-login.json'))
    args=parser.parse_args()
    if args.worker:worker(args.port,args.credentials_file)
    elif args.output:verify(Path(args.output).resolve())
    else:parser.error('指定--output新轮次，或--worker启动隔离人工前置。')
