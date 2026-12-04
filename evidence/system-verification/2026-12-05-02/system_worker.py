"""仅新虚构副本：真实API前置、完整库备份恢复与关系核对。"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import smtplib
import sqlite3
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
SCRATCH=(ROOT.parent/'_codex-isolated-validation/system-20261205-02').resolve()
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bounded(p):
    p=Path(p).resolve()
    if not p.is_relative_to(SCRATCH):raise RuntimeError('不属于本轮新虚构根')
    return p
def guard(event,args):
    if event in {'socket.connect','smtplib.connect'}:raise AssertionError('FICTIONAL_WORKER_NO_LIVE_NETWORK')
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).resolve()
        if p.is_relative_to(ROOT/'instance') or p.is_relative_to(ROOT/'backend/instance') or (p.parent==ROOT and p.name.startswith('.env') and p.name!='.env.example'):
            raise AssertionError('PERSONAL_MATERIAL_FORBIDDEN')
sys.addaudithook(guard)
def no_smtp(*args,**kwargs):raise AssertionError('FICTIONAL_WORKER_NO_REAL_SMTP')
smtplib.SMTP=smtplib.SMTP_SSL=no_smtp

class Session:
    def __init__(self,app):self.client=app.test_client();self.app=app;self.calls=[]
    def get(self,path,status=200):return self.request('GET',path,None,status)
    def post(self,path,body,status=200):return self.request('POST',path,body,status)
    def request(self,method,path,body,status):
        headers={}
        if method!='GET':headers['X-CSRFToken']=self.client.get('/api/auth/csrf').json['data']['csrf_token']
        r=self.client.open('/api/'+path,method=method,json=body,headers=headers)
        self.calls.append(dict(method=method,path=path,status=r.status_code,code=r.json.get('code'),request_id=r.headers.get('X-Request-ID')))
        if r.status_code!=status:raise AssertionError(f'{method} {path}: {r.status_code}/{r.json.get("code")} != {status}')
        return r.json.get('data')
    def login(self,name,password):return self.post('auth/login',dict(identifier=name,password=password))
def binding(flow,code):return {k:flow[k] for k in ['flow_id','flow_token','generation','submission_version','email']}|dict(code=code)
def otp(app):return re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)

def make_app(source,mode='development',database=None):
    sys.path.insert(0,str(source/'backend'))
    from app import create_app
    from app.config import PROJECT_ROOT
    from app.infrastructure.mail import MockSMTP
    if PROJECT_ROOT.resolve()!=source:raise RuntimeError('导入了错误代码根')
    app=create_app(dict(APP_MODE=mode,**({'DATABASE_PATH':str(bounded(database))} if database else {})))
    if app.config['SMTP_CONFIGURED']:raise RuntimeError('虚构配置不应启用SMTP')
    app.extensions['mail']=MockSMTP()
    return app

def register(source,output):
    app=make_app(source,'bootstrap')
    database=source/'instance/app.sqlite3'
    with closing(sqlite3.connect(database)) as db:
        assert db.execute('SELECT count(*) FROM accounts').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM administration_head').fetchone()[0]==0
    names=['System_Head','System_B','System_C','System_Member','System_Pending','System_None']
    password=secrets.token_urlsafe(24);accounts=[];calls=[]
    for i,name in enumerate(names):
        session=Session(app)
        flow=session.post('auth/register/start',dict(login_name=name,email=f'system-fictional-{i}@example.org',password=password))
        session.post('auth/register/complete',binding(flow,otp(app)))
        account=session.login(name,password)['account'];accounts.append(account)
        if i<5:session.post('me/membership-application',dict(platform_account=f'SystemPlatform{i}',research_group=f'SystemGroup{i}',expected_version=None))
        calls+=session.calls
    save(source/'instance/private-system.json',dict(password=password,accounts=accounts,names=names))
    save(output,dict(registered=6,real_api_calls=calls,mock_mail=len(app.extensions['mail'].deliveries),real_mail_attempts=0,initial_accounts_and_head_zero=True))

def lifecycle(source,output):
    app=make_app(source)
    private=json.loads((source/'instance/private-system.json').read_text(encoding='utf-8'))
    sessions=[Session(app) for _ in private['names']]
    for s,name in zip(sessions,private['names']):s.login(name,private['password'])
    h,b,c,m,p,n=sessions;ids=[a['account_id'] for a in private['accounts']]
    for i in [1,2,3]:h.post(f'management/members/applications/{ids[i]}/review',dict(decision='approved',expected_version=1,reason=''))
    servers=[h.post('management/servers',dict(name=name,description='本轮明确虚构，不连接AutoDL'),201)['server'] for name in ['SystemRestoreS','SystemRestoreT']]
    sid,tid=[s['id'] for s in servers];records=[]
    def create(s,target):return s.post(f'servers/{target}/registrations',dict(estimate_kind='unknown',expected_end_at=None),201)['registration']
    for session in [h,b]:
        r=create(session,sid);session.post(f'registrations/{r["id"]}/end',{});records.append(r['id'])
        records.append(create(session,sid)['id'])
    create(c,tid);h.post(f'management/members/{ids[2]}/revoke',{})
    h.post(f'management/servers/{sid}/disable',dict(expected_version=1));h.post(f'management/servers/{sid}/enable',dict(expected_version=2))
    create(h,sid);create(b,sid);create(m,tid)
    def role(actor,target,role):
        snap=actor.get(f'management/administrators/{target}')
        t=snap['target']
        return dict(expected_head_version=snap['head']['version'],expected_revocation_seq=t['revocation_seq'],
            expected_demotion_seq=t['demotion_seq'],expected_membership_status='active',expected_management_role=role)
    h.post(f'management/administrators/{ids[1]}/appoint',role(h,ids[1],'member'))
    for actor,target in [(h,ids[1]),(b,ids[0]),(h,ids[1])]:actor.post('management/head/transfer',dict(account_id=target,**role(actor,target,'admin')))
    b.post(f'management/administrators/{ids[3]}/appoint',role(b,ids[3],'member'))
    b.post(f'management/administrators/{ids[3]}/demote',role(b,ids[3],'admin'))
    b.post(f'management/administrators/{ids[0]}/demote',role(b,ids[0],'admin'))
    b.post(f'management/members/{ids[0]}/revoke',{})
    original=h.get('me/membership-application')['application']
    for decision in ['rejected','approved']:
        submitted=h.post('me/membership-application',dict(platform_account='SystemPlatform0',research_group='SystemGroup0',expected_version=original['version']))['application']
        b.post(f'management/members/applications/{ids[0]}/review',dict(decision=decision,expected_version=submitted['version'],reason='Fictional correction' if decision=='rejected' else ''))
        original=h.get('me/membership-application')['application']
    # 身份维护也走真实Mock业务，保证所有邮件/一次重置表有实际数据供完整恢复比较。
    flow=m.post('me/email-change/start',dict(email='system-fictional-updated@example.org'))
    m.post('me/email-change/complete',binding(flow,otp(app)))
    reset=Session(app);flow=reset.post('auth/password-reset/start',dict(email='system-fictional-updated@example.org'))
    capability=reset.post('auth/password-reset/verify',binding(flow,otp(app)))
    private['member_password']=secrets.token_urlsafe(24)
    reset.post('auth/password-reset/complete',dict(reset_grant=capability['reset_grant'],password=private['member_password']))
    save(source/'instance/private-system.json',private)
    head=b.get('auth/context');assert head['account']['role']=='head' and head['account']['account_id']==ids[1]
    assert h.get('auth/context')['account']['role']=='member'
    calls=[call for s in sessions+[reset] for call in s.calls]
    save(output,dict(real_api_calls=calls,head_account_id=ids[1],head_version=4,original_head_id=ids[0],
        server_id=sid,other_server_id=tid,all_real_business_paths=True,real_mail_attempts=0))

def fingerprint(database):
    with closing(sqlite3.connect(bounded(database).as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
        schema=[tuple(r) for r in db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name')]
        tables={}
        for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            name=row[0];values=[tuple(r) for r in db.execute('SELECT * FROM "'+name+'" ORDER BY 1')]
            tables[name]=dict(rows=len(values),sha256=hashlib.sha256(json.dumps(values,ensure_ascii=True,separators=(',',':')).encode()).hexdigest())
        accounts=[dict(r) for r in db.execute('SELECT id,membership_status,management_role,auth_version,revocation_seq,demotion_seq FROM accounts ORDER BY id')]
        head=[dict(r) for r in db.execute('SELECT * FROM administration_head')]
        kinds=[tuple(r) for r in db.execute('SELECT end_kind,count(*) FROM registrations GROUP BY end_kind ORDER BY end_kind')]
        assert head==[dict(slot=1,account_id=2,version=4)]
        assert accounts[0]['membership_status']=='active' and accounts[0]['management_role']=='member' and accounts[0]['revocation_seq']==1 and accounts[0]['demotion_seq']==1
        return dict(schema_sha256=hashlib.sha256(json.dumps(schema,ensure_ascii=True).encode()).hexdigest(),tables=tables,head=head,accounts=accounts,
            registration_kinds=kinds,user_version=db.execute('PRAGMA user_version').fetchone()[0],integrity='ok',foreign_key_violations=0,
            open_unique_index=next(r[3] for r in schema if r[1]=='uq_registration_open_account_server'))

def restore(source,output):
    live=source/'instance/app.sqlite3';backup=SCRATCH/(source.name+'-full-backup.sqlite3');restored=SCRATCH/(source.name+'-restored.sqlite3')
    if backup.exists() or restored.exists():raise RuntimeError('备份/恢复目标已存在，不覆盖')
    before=fingerprint(live);byte_before=sha(live)
    with closing(sqlite3.connect(live.as_uri()+'?mode=ro',uri=True)) as origin,closing(sqlite3.connect(backup)) as dest:origin.backup(dest)
    with closing(sqlite3.connect(backup.as_uri()+'?mode=ro',uri=True)) as origin,closing(sqlite3.connect(restored)) as dest:origin.backup(dest)
    assert fingerprint(backup)==before==fingerprint(restored)==fingerprint(live) and sha(live)==byte_before
    with closing(sqlite3.connect(restored)) as db:
        db.execute('PRAGMA foreign_keys=ON')
        probes=["UPDATE accounts SET management_role='member' WHERE id=2", "INSERT INTO administration_head(slot,account_id,version) VALUES(2,2,1)",
            "INSERT INTO registrations(account_id,server_id,estimate_kind,expected_end_at,change_note,version,created_at,updated_at) SELECT account_id,server_id,estimate_kind,expected_end_at,change_note,version,created_at,updated_at FROM registrations WHERE ended_at IS NULL LIMIT 1"]
        rejected=[]
        for sql in probes:
            db.execute('BEGIN')
            try:db.execute(sql)
            except sqlite3.IntegrityError:rejected.append(True)
            else:raise AssertionError('恢复库约束未拒绝')
            finally:db.rollback()
    assert fingerprint(restored)==before and sha(live)==byte_before
    save(output,dict(source=str(live),backup=str(backup),restored=str(restored),method='SQLite Connection.backup, source never overwritten',
        full_before=before,full_backup=fingerprint(backup),full_restored=fingerprint(restored),original_file_sha256=byte_before,
        original_file_unchanged=True,all_tables_and_schema_equal=True,unique_head_and_open_index_probes=rejected,connections_closed_before_restart=True))

def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser();p.add_argument('action',choices=['register','lifecycle','restore','fingerprint']);p.add_argument('source');p.add_argument('output');a=p.parse_args()
    source=bounded(a.source).resolve();output=Path(a.output)
    if a.action=='fingerprint':save(output,fingerprint(source))
    else:globals()[a.action](source,output)
    print(a.action+' completed; no personal material or real mail.')
if __name__=='__main__':main()
