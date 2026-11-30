"""独立评审辅助器；仅使用本project虚构库/MockSMTP，不修改产品。"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if '--pre' in sys.argv:
    sys.path.insert(0, str(ROOT / 'submission-fix-02/delivery-fix-02/source-before/backend'))
    import app
sys.path.insert(0, str(ROOT / 'tools'))
import lab_runtime as lab
import app as app_package
import app.config as app_config
from app.data.database import opened, transaction
from app.data.migrations import upgrade, validate
from app.data import servers as server_data
from app.services import servers as server_service
from app.services.registration import iso
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
import secrets
import sqlite3
import threading
from unittest.mock import patch

def application(mode='demo', database='baseline.sqlite3', inbox='private-inbox.json'):
    if '--pre' in sys.argv: database='pre.sqlite3'
    empty = lab.RUNTIME / 'empty-config-root'
    empty.mkdir(exist_ok=True)
    app_config.PROJECT_ROOT = empty
    app = app_package.create_app({'APP_MODE':mode,'DATABASE_PATH':str(lab.checked_database(database)),
        **lab.config(),'FRONTEND_DIST':str(ROOT/'runtime/build'),'SMTP_CONFIGURED':False,'MAIL_TRANSPORT':'mock'})
    app.extensions['mail'] = lab.Inbox(lab.RUNTIME / inbox)
    return app

lab.application = application

def output(name, value):
    (lab.RUNTIME / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def copy_database(source, target):
    with opened(lab.checked_database(source)) as a, opened(lab.checked_database(target), create=True) as b:
        a.backup(b)

def run_probes():
    private = json.loads((lab.RUNTIME/'private-login.json').read_text(encoding='utf-8'))
    assert private['fictional'] is True
    password = private['password']
    copy_database('baseline.sqlite3', 'review-backend.sqlite3')
    app = application(database='review-backend.sqlite3', inbox='review-private-inbox.json')
    path = app.config['DATABASE_PATH']
    report = {'at':lab.now(),'fictional':True,'requests':[],'checks':[],'contract_counterexamples':[]}
    def record(label, expected, actual, **extra):
        report['checks'].append({'id':label,'expected':expected,'actual':actual,'match':expected==actual,**extra})
    def client(index):
        return lab.login(app, private['accounts'][index]['login_name'], password)
    def post(c, payload, csrf='valid'):
        headers = {}
        if csrf != 'missing': headers['X-CSRFToken'] = c.get('/api/auth/csrf').json['data']['csrf_token'] if csrf=='valid' else 'wrong'
        response = c.post('/api/management/servers',json=payload,headers=headers)
        report['requests'].append({'method':'POST','path':'/api/management/servers','payload':payload,
            'csrf':csrf,'status':response.status_code,'response':response.json})
        return response
    def rows():
        with opened(path) as third: return [dict(r) for r in third.execute('SELECT * FROM servers ORDER BY id')]
    head, member, other = client(0), client(1), client(2)
    with opened(path) as third:
        report['schema'] = [dict(r) for r in third.execute('PRAGMA table_info(servers)')]
        report['foreign_keys'] = third.execute('PRAGMA foreign_keys').fetchone()[0]
    record('empty-list', [], member.get('/api/servers').json['data']['servers'])
    first = post(head, {'name':' \u0085独立评审 A  B\u3000','description':'识别说明\n原样保留'})
    record('create-status',201,first.status_code)
    saved = first.json['data']['server']
    required = ['full_name','name_key','description','enabled','version','updated_at']
    missing = [key for key in ['enabled','version','updated_at'] if key not in {r['name'] for r in report['schema']}]
    report['original_f01_recheck'] = ({'id':'Y21-E01','source':'AC-01/04/12, T§1',
        'missing_schema_columns':missing,'create_response':first.json,'third_connection':rows()})
    record('F01-required-columns',[],missing)
    record('F01-initial-values',(True,1),(saved['enabled'],saved['version']))
    with opened(path) as third:
        row=third.execute('SELECT * FROM servers WHERE id=?',(saved['id'],)).fetchone()
        record('F01-created-at-equals-updated-at',iso(row['created_at']),saved['updated_at'])
    report['timestamp_serialization']={'post_updated_at':saved['updated_at'],'actual_type':type(saved['updated_at']).__name__,'contract_expected':'ISO8601 UTC string ending Z','matches_contract':isinstance(saved['updated_at'],str) and saved['updated_at'].endswith('Z')}
    record('name-strip-preserve', '独立评审 A  B', saved['name'])
    record('member-same-id',saved,member.get('/api/servers').json['data']['servers'][0])
    before=rows()
    record('duplicate',409,post(head,{'name':'独立评审 A  B','description':'不得覆盖'}).status_code)
    record('duplicate-preserves-row',before,rows())
    for value in ['', ' \u3000\u0085', None, 12]: record('invalid-name-'+str(type(value)),422,post(head,{'name':value}).status_code)
    for name in ['独立评审 a  B','独立评审 A B','<img src=x onerror=globalThis.__xss=1> 全名'*35]:
        record('exact-name-'+name[:12],201,post(head,{'name':name,'description':'说明'*300}).status_code)
    before=rows()
    for csrf in ['missing','wrong']: record('csrf-'+csrf,422,post(head,{'name':'不得写入-'+csrf},csrf).status_code)
    record('member-forged-role',403,post(member,{'name':'不得伪造','role':'head','account_id':1}).status_code)
    record('csrf-role-no-write',before,rows())
    for index in [None,3,4,5,6,7]:
        actor=app.test_client() if index is None else client(index)
        response=actor.get('/api/servers')
        record('permission-'+str(index),401 if index is None else 403,response.status_code)
        record('permission-no-data-'+str(index),False,'data' in response.json)
    # NFR-1只验证当前新增入口；已有真实profile查找作为正向对照。
    positive=member.get('/api/platform-accounts/lookup?platform_account=FictionalPlatform2')
    record('profile-positive-control',200,positive.status_code)
    report['profile_positive_control']={'status':positive.status_code,'response':positive.json}
    # 独立客户端、独立请求连接，SQL trace标识写锁开始；第三连接查胜者内容。
    for same in [True,False]:
        barrier=threading.Barrier(2); traces=[]; lock=threading.Lock()
        original=server_service.get_db
        def traced():
            db=original()
            def trace(sql):
                if sql in ['BEGIN IMMEDIATE','COMMIT','ROLLBACK']:
                    with lock: traces.append({'thread':threading.get_ident(),'connection':id(db),'sql':sql,'at':lab.now()})
            db.set_trace_callback(trace)
            return db
        def worker(i):
            actor=client(0)
            token=actor.get('/api/auth/csrf').json['data']['csrf_token']
            body={'name':f'独立并发-{same}-'+('same' if same else str(i)),'description':f'胜者内容-{i}'}
            barrier.wait(5)
            response=actor.post('/api/management/servers',json=body,headers={'X-CSRFToken':token})
            return {'request':body,'status':response.status_code,'response':response.json}
        with patch.object(server_service,'get_db',traced), ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(worker,[0,1]))
        record('concurrent-'+str(same),[201,409] if same else [201,201],sorted(r['status'] for r in results),traces=traces,requests=results)
        expected=[r['response']['data']['server'] for r in results if r['status']==201]
        actual=[{k:(bool(r[k]) if k=='enabled' else iso(r[k]) if k=='updated_at' else r[k]) for k in ['id','name','description','enabled','version','updated_at']} for r in rows() if r['name'].startswith(f'独立并发-{same}-')]
        record('concurrent-third-'+str(same),sorted(expected,key=lambda r:r['id']),actual)
    # 真实1.6撤销后持原Cookie请求新入口，再重申并真实拒审。
    lab.post(head, '/api/management/members/3/revoke', {})
    record('real-revoke-list',403,other.get('/api/servers').status_code)
    record('real-revoke-create',403,post(other,{'name':'已撤销不得新增'}).status_code)
    lab.post(other,'/api/me/membership-application',{'platform_account':'FictionalPlatform2','research_group':'虚构组2','expected_version':2})
    record('reapplication-pending',403,other.get('/api/servers').status_code)
    lab.post(head,'/api/management/members/applications/3/review',{'decision':'rejected','expected_version':3,'reason':'虚构补正'})
    record('reapplication-rejected',403,other.get('/api/servers').status_code)
    # 插入后的回滚和真正5秒默认忙碌，不改变产品。
    before=rows(); original_insert=server_data.insert
    def broken(*args): original_insert(*args); raise sqlite3.OperationalError('review injected after insert')
    with patch.object(server_data,'insert',broken): record('rollback-response',503,post(head,{'name':'回滚不得留下'}).status_code)
    record('rollback-third',before,rows())
    with opened(path) as blocker, transaction(blocker):
        record('busy-5s',503,post(head,{'name':'锁超时不得留下'}).status_code)
    record('busy-third',before,rows())
    # admin受控前置，真实BEGIN IMMEDIATE等待后降级/资格撤销/密码版本变化。
    for change,status in [('demote',403),('revoke',403),('reset',401)]:
        with opened(path) as db:
            db.execute("UPDATE accounts SET membership_status='active',management_role='admin',auth_version=1 WHERE id=2")
        actor=client(1); token=actor.get('/api/auth/csrf').json['data']['csrf_token']; entered=threading.Event(); original=server_service.get_db
        def traced_wait():
            db=original(); db.set_trace_callback(lambda sql: entered.set() if sql=='BEGIN IMMEDIATE' else None); return db
        with opened(path) as blocker:
            blocker.execute('BEGIN IMMEDIATE')
            with patch.object(server_service,'get_db',traced_wait), ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(actor.post,'/api/management/servers',json={'name':'排队后不得保存-'+change},headers={'X-CSRFToken':token})
                try:
                    assert entered.wait(4)
                    if change=='demote': blocker.execute("UPDATE accounts SET management_role='member' WHERE id=2")
                    elif change=='revoke': blocker.execute("UPDATE accounts SET management_role='member',membership_status='revoked' WHERE id=2")
                    else: blocker.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=2')
                finally: blocker.execute('COMMIT')
                response=future.result(10)
                record('lock-recheck-'+change,status,response.status_code,response=response.json)
        record('lock-recheck-third-'+change,before,rows())
    # 真实1.9找回主管理员；两个旧登录均拒绝新清单入口，head/profile保留。
    old2=client(0); reset=app.test_client()
    flow=lab.post(reset,'/api/auth/password-reset/start',{'email':private['accounts'][0]['email']})
    capability=lab.post(reset,'/api/auth/password-reset/verify',lab.binding(flow,lab.code(app)))
    new_password=secrets.token_urlsafe(24)
    lab.post(reset,'/api/auth/password-reset/complete',{'reset_grant':capability['reset_grant'],'password':new_password})
    for i,old in enumerate([head,old2]):
        record('real-reset-list-'+str(i),401,old.get('/api/servers').status_code)
        record('real-reset-post-'+str(i),401,post(old,{'name':'旧登录不得保存'+str(i)}).status_code)
    fresh=lab.login(app,private['accounts'][0]['login_name'],new_password)
    record('new-login-still-head','head',fresh.get('/api/auth/context').json['data']['account']['role'])
    # GET不改服务器任何字段，失败不伪装空；错误和深链接边界。
    before=rows()
    for _ in range(3): record('repeat-read',200,fresh.get('/api/servers').status_code)
    record('read-no-business-write',before,rows())
    with patch.object(server_data,'listing',side_effect=sqlite3.OperationalError('review read fault')):
        response=fresh.get('/api/servers'); record('read-failure',503,response.status_code)
        record('read-failure-no-data',False,'data' in response.json)
    for route in ['/servers','/management/servers']: record('deep-link-'+route,200,fresh.get(route).status_code)
    for route in ['/api/missing-review-route','/assets/missing-review.js']: record('error-route-'+route,404,fresh.get(route).status_code)
    # independent v5→v6 migration with real registration/approval/head data from fresh fictional prepared DB,
    # copied into a genuine original-chain database without changing original scripts.
    oldpath=lab.checked_database('review-old-v5.sqlite3')
    oldchain=ROOT/'baseline/code/backend/migrations'
    upgrade(oldpath,directory=oldchain)
    with opened(lab.checked_database('baseline.sqlite3')) as source, opened(oldpath) as old:
        tables=[r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('servers','schema_migrations')")]
        # Copy accepted baseline-shaped records in dependency order; no credentials emitted.
        for table in ['accounts','email_flows','email_challenges','membership_applications','verified_profiles','administration_head','reset_grants']:
            columns=[r['name'] for r in source.execute(f'PRAGMA table_info("{table}")')]
            data=[tuple(r) for r in source.execute(f'SELECT * FROM "{table}"')]
            if data: old.executemany(f'INSERT INTO "{table}" VALUES({",".join("?" for _ in columns)})',data)
        before_migration={t:[tuple(r) for r in old.execute(f'SELECT * FROM "{t}" ORDER BY rowid')] for t in tables}
    upgraded=upgrade(oldpath)
    with opened(oldpath) as current:
        after_migration={t:[tuple(r) for r in current.execute(f'SELECT * FROM "{t}" ORDER BY rowid')] for t in tables}
        record('migration-original-records',True,before_migration==after_migration)
        record('migration-schema',7,validate(current))
        record('migration-foreign-keys',[],current.execute('PRAGMA foreign_key_check').fetchall())
        record('migration-missing-registrations',None,current.execute("SELECT name FROM sqlite_master WHERE name='registrations'").fetchone())
    record('migration-applied',2,upgraded['applied'])
    record('migration-repeat',0,upgrade(oldpath)['applied'])
    with opened(upgraded['backup']) as backup: record('backup-valid-v5',5,validate(backup,oldchain))
    report['blocked_events']=lab.BLOCKED
    report['failed_check_count']=sum(not c['match'] for c in report['checks'])
    output('review-backend.json',report)
    print(json.dumps({'checks':len(report['checks']),'failed_checks':report['failed_check_count'],
        'contract_counterexamples':len(report['contract_counterexamples']),'blocked_events':lab.BLOCKED},ensure_ascii=False))
    if report['failed_check_count']: raise SystemExit(2)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('action',choices=['prepare','probes','serve','pre-copy']); parser.add_argument('--mode',default='demo'); parser.add_argument('--port',type=int,default=8041)
    parser.add_argument('--pre',action='store_true'); parser.add_argument('--fixed-ms',type=int); args=parser.parse_args()
    if args.fixed_ms is not None: server_service.now_ms=lambda:args.fixed_ms
    if args.action=='prepare': lab.prepare()
    elif args.action=='probes': run_probes()
    elif args.action=='pre-copy': copy_database('baseline.sqlite3','pre.sqlite3')
    else:
        from waitress import serve
        print(json.dumps({'mode':args.mode,'port':args.port,'app_module':app_package.__file__,'server_service_module':server_service.__file__,'server_service_sha256':hashlib.sha256(Path(server_service.__file__).read_bytes()).hexdigest(),'fixed_fictional_ms':args.fixed_ms,'private_database':('runtime/pre.sqlite3' if args.pre else 'runtime/baseline.sqlite3')},ensure_ascii=False),flush=True)
        serve(application(args.mode),host='127.0.0.1',port=args.port)

if __name__=='__main__': main()

