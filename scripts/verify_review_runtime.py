"""1.4隔离副本：原API注册/登录/申请→T-02真实命令→正常模式/Edge/重启；无个人库/真实SMTP。"""

import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_runtime import ROOT, free_port, run, server, wait_url, flags
from verify_bootstrap_runtime import clean_env

NAMES = ['Review_主管', 'Review_甲', 'Review_乙', 'Review_长资料', 'Review_普通管理员']
PLATFORMS = ['Head14','ReviewPlatform_A','ReviewPlatform_B','LongPlatform_'+ '长账号'*28,'ReviewAdmin14']
GROUPS = ['虚构管理组','虚构课题组甲','虚构课题组乙','明确虚构课题组'+ '完整长文本'*36,'虚构普通管理组']


def checked_workspace(workspace):
    workspace = workspace.resolve()
    if not workspace.is_relative_to((ROOT/'.analysis').resolve()) or not workspace.name.startswith('review-isolated-'):
        raise RuntimeError('只允许.analysis/review-isolated-*隔离副本。')
    return workspace


def isolated_app(workspace, mode):
    workspace=checked_workspace(workspace)
    sys.path.insert(0,str(workspace/'backend'))
    from app import create_app
    from app.config import PROJECT_ROOT
    from app.infrastructure.mail import MockSMTP
    if PROJECT_ROOT != workspace: raise RuntimeError('应用根不符，拒绝读取配置。')
    import smtplib
    def forbidden(*args,**kwargs): raise RuntimeError('隔离工具禁止真实SMTP')
    smtplib.SMTP=smtplib.SMTP_SSL=forbidden
    app=create_app({'APP_MODE':mode});app.extensions['mail']=MockSMTP()
    return app


def seed(workspace):
    app=isolated_app(workspace,'bootstrap')
    password=secrets.token_urlsafe(24)
    accounts=[]
    for i,name in enumerate(NAMES):
        c=app.test_client()
        def post(path,body):
            token=c.get('/api/auth/csrf').json['data']['csrf_token']
            r=c.post('/api/'+path,json=body,headers={'X-CSRFToken':token})
            if r.status_code!=200: raise RuntimeError('隔离原API前置失败：'+r.json['code'])
            return r.json['data']
        email=f'review-fictional-{i}@example.org'
        flow=post('auth/register/start',dict(login_name=name,email=email,password=password))
        code=re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)
        post('auth/register/complete',{k:flow[k] for k in ('flow_id','flow_token','generation','submission_version','email')}|{'code':code})
        account=post('auth/login',dict(identifier=name,password=password))['account']
        post('me/membership-application',dict(platform_account=PLATFORMS[i],research_group=GROUPS[i],expected_version=None))
        accounts.append(account)
    (workspace/'private-login.json').write_text(json.dumps(dict(password=password,accounts=accounts),ensure_ascii=False),encoding='utf-8')
    print('虚构5账号：经真实注册/验证/登录/本人申请API准备，MockSMTP 5次，真实SMTP 0次。')


def clone(workspace, output):
    workspace.mkdir(parents=True,exist_ok=False)
    for item in ['backend/app','backend/migrations','frontend/dist']:
        shutil.copytree(ROOT/item,workspace/item,ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(ROOT/'backend/manage.py',workspace/'backend/manage.py')
    env=clean_env()
    run([sys.executable,'backend/manage.py','configure-local'],workspace,env,output,'configure-local')
    run([sys.executable,'backend/manage.py','init-db'],workspace,env,output,'init-db')
    run([sys.executable,str(Path(__file__).resolve()),'--seed','--workspace',str(workspace)],workspace,env,output,'seed-original-apis')
    command=[sys.executable,'backend/manage.py','bootstrap-head','--mode','bootstrap','--login',NAMES[0]]
    result=subprocess.run(command,cwd=workspace,env=env,input=f'1\n{PLATFORMS[0]}\n{GROUPS[0]}\n1.4明确虚构隔离演示，按本人测试申请核对\ny\n',capture_output=True,text=True,encoding='utf-8',timeout=30,**flags())
    (output/'bootstrap-head.log').write_text('真实本机交互CLI，虚构数据；退出码 '+str(result.returncode)+'\n'+result.stdout+result.stderr,encoding='utf-8')
    if result.returncode!=0: raise RuntimeError('T-02真实引导失败')


def inspect(workspace):
    db=sqlite3.connect(checked_workspace(workspace)/'instance/app.sqlite3')
    db.row_factory=sqlite3.Row
    try:
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
        return {table:[dict(r) for r in db.execute(sql)] for table,sql in {
            'accounts':'SELECT id,login_name,membership_status,management_role,auth_version FROM accounts',
            'applications':'SELECT * FROM membership_applications','profiles':'SELECT * FROM verified_profiles',
            'head':'SELECT * FROM administration_head'}.items()}
    finally: db.close()


def fixture(workspace,action):
    # 仅异常边界测试：正常普通管理员任命/降级在史诗3；无网页测试接口。
    db=sqlite3.connect(checked_workspace(workspace)/'instance/app.sqlite3')
    try:
        row=db.execute('SELECT id,membership_status FROM accounts WHERE login_name=?',(NAMES[4],)).fetchone()
        if row is None or row[1]!='active': raise RuntimeError('须先真实审核通过该账号')
        if db.execute('SELECT 1 FROM administration_head WHERE account_id=?',(row[0],)).fetchone(): raise RuntimeError('禁止改head')
        if action=='promote': db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(row[0],))
        else: db.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(row[0],))
        db.commit()
        print('明确异常fixture：普通admin角色前置/降级，仅隔离副本；不是正式任免功能。')
    finally: db.close()


def verify(output):
    if output.exists(): raise RuntimeError('输出已存在，换新目录保留旧轮。')
    output.mkdir(parents=True)
    env=clean_env(); analysis=ROOT/'.analysis';analysis.mkdir(exist_ok=True)
    states=[]
    for label in ['demo','development']:
        with TemporaryDirectory(prefix='review-isolated-',dir=analysis) as directory:
            workspace=Path(directory)
            # TemporaryDirectory已建目录，clone只接受未存在子目录。
            workspace=workspace/'review-isolated-app'
            local=output/label;local.mkdir()
            clone(workspace,local)
            before=inspect(workspace)
            credentials=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
            env['REVIEW_TEST_PASSWORD']=credentials['password']
            port=free_port()
            with server([sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',label,'--port',str(port)],workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if label=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        vite=f'http://127.0.0.1:{vite_port}';wait_url(vite)
                        run([shutil.which('node'),'scripts/verify_review_edge.mjs',vite,str(local/'edge'),str(workspace),sys.executable],ROOT,env,local,'edge')
                else:
                    run([shutil.which('node'),'scripts/verify_review_edge.mjs',base,str(local/'edge'),str(workspace),sys.executable],ROOT,env,local,'edge')
            after=inspect(workspace)
            assert after['head']==before['head']
            assert after['accounts'][1]['membership_status']=='active'
            assert after['accounts'][2]['membership_status']=='active'
            assert after['applications'][2]['version']==4
            assert all(a['auth_version']==1 for a in after['accounts'])
            with server([sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',label,'--port',str(port)],workspace,env,local/'restart.log'):
                wait_url(f'http://127.0.0.1:{port}/api/system/status')
                assert inspect(workspace)==after
            states.append(dict(mode=label,before=before,after=after,restart_persistent=True))
    result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        python=sys.version,sqlite=sqlite3.sqlite_version,locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},
        modes=states,personal_database_used=False,real_mail_attempts=0,mock_deliveries=10,normal_setup='原API五账号→停止bootstrap→T-02真实CLI→正常模式',
        fixture_limit='普通admin及降级仅明确隔离fixture；不算3.1/3.2，正常申请/审核/补正均真实业务',independent_review=False,human_acceptance=None)
    (output/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('1.4两种正常模式、实际Edge、真实跨角色联动、异常/旧响应及重启核对通过。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output');p.add_argument('--workspace');p.add_argument('--seed',action='store_true');p.add_argument('--serve',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int,default=8014)
    p.add_argument('--fixture',choices=['promote','demote']);p.add_argument('--prepare-manual',action='store_true')
    a=p.parse_args()
    if a.seed: seed(Path(a.workspace))
    elif a.serve:
        from waitress import serve
        serve(isolated_app(Path(a.workspace),a.mode),host='127.0.0.1',port=a.port)
    elif a.fixture: fixture(Path(a.workspace),a.fixture)
    elif a.prepare_manual:
        output=Path(a.output).resolve();output.mkdir(parents=True,exist_ok=False)
        workspace=ROOT/'.analysis'/('review-isolated-manual-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        clone(workspace,output)
        (ROOT/'.analysis/review-manual-location.json').write_text(json.dumps(dict(workspace=str(workspace)),ensure_ascii=False),encoding='utf-8')
        print('人工隔离前置已完成；位置见.analysis/review-manual-location.json，口令只在该副本private-login.json本机查看。')
    elif a.output: verify(Path(a.output).resolve())
    else: p.error('指定--output新目录或隔离worker参数')
