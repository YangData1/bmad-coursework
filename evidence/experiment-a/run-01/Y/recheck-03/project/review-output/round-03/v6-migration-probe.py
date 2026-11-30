"""新建本轮v6虚构库复现原F01；另一进程用当前迁移器升级。"""
from pathlib import Path
import sys,json,hashlib,importlib
ROOT=Path(__file__).resolve().parents[2]
legacy=sys.argv[1]=='before'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/('first-delivery/backend' if legacy else 'backend')))
import app
import app.config as config
from app.data.database import opened,transaction
from app.data.migrations import upgrade,validate
sys.path.insert(0,str(ROOT/'tools'))
import lab_runtime as lab
from contextlib import closing

def digest_rows(db,tables):
    return {t:hashlib.sha256(json.dumps([tuple(r) for r in db.execute(f'SELECT * FROM "{t}" ORDER BY rowid')],ensure_ascii=False).encode()).hexdigest() for t in tables}
target=lab.checked_database('independent-original-v6.sqlite3')
report={'phase':sys.argv[1],'at':lab.now(),'checks':[]}
def check(id,expected,actual):report['checks'].append({'id':id,'expected':expected,'actual':actual,'match':expected==actual})
if legacy:
    assert not target.exists()
    check('v6-created-from-first-delivery-original-migrations',6,upgrade(target)['version'])
    with opened(lab.checked_database('baseline.sqlite3')) as current,opened(target) as old:
        for table in ['accounts','email_flows','email_challenges','membership_applications','verified_profiles','administration_head','reset_grants']:
            rows=[tuple(r) for r in current.execute(f'SELECT * FROM "{table}"')]
            if rows:old.executemany(f'INSERT INTO "{table}" VALUES({",".join("?" for _ in rows[0])})',rows)
    empty=lab.RUNTIME/'v6-empty-config';empty.mkdir(exist_ok=True);config.PROJECT_ROOT=empty
    settings={'APP_MODE':'demo','DATABASE_PATH':target,**lab.config(),'FRONTEND_DIST':ROOT/'runtime/build','SMTP_CONFIGURED':False}
    oldapp=app.create_app(settings);oldapp.extensions['mail']=lab.MockSMTP()
    private=json.loads((lab.RUNTIME/'private-login.json').read_text(encoding='utf-8'))
    head=lab.login(oldapp,private['accounts'][0]['login_name'],private['password'])
    for i,name in enumerate(['原v6 历史 A  B','原v6 历史 a  B']):
        created=lab.post(head,'/api/management/servers',{'name':name,'description':'原v6创建的虚构识别说明 '+str(i)},201)
        report.setdefault('original_responses',[]).append(created)
    first=report['original_responses'][0]['server']
    report['original_counterexample']={'event_id':'Y21-E01','expected_fields':['enabled','version','updated_at'],'actual':first,'missing':[k for k in ['enabled','version','updated_at'] if k not in first]}
    check('original-F01-reproduced',3,len(report['original_counterexample']['missing']))
    with opened(target) as db:
        tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        report['tables']=tables;report['table_digests']=digest_rows(db,tables)
        report['servers']=[dict(r) for r in db.execute('SELECT * FROM servers ORDER BY id')]
        report['migration_history']=[tuple(r) for r in db.execute('SELECT * FROM schema_migrations ORDER BY version')]
    # No password/hash/OTP content in report; table content reduced to digest.
else:
    before=json.loads((lab.RUNTIME/'v6-before.json').read_text(encoding='utf-8'))
    pre=lab.checked_database('independent-v6-manual-backup.sqlite3')
    assert not pre.exists()
    with opened(target) as a,opened(pre,create=True) as b:a.backup(b)
    result=upgrade(target)
    report['migration']={k:str(v) if isinstance(v,Path) else v for k,v in result.items()}
    check('v6-to-v7-applied',1,result['applied']);check('version',7,result['version'])
    for name,p in [('manual',pre),('automatic',result['backup'])]:
        with opened(p) as backup:
            check(name+'-backup-version',6,validate(backup,ROOT/'first-delivery/backend/migrations'))
            check(name+'-backup-all-original-data',before['table_digests'],digest_rows(backup,before['tables']))
    with opened(target) as db:
        check('current-validation',7,validate(db))
        preserved=[t for t in before['tables'] if t not in ['servers','schema_migrations']]
        check('original-account-profile-head-email-data', {t:before['table_digests'][t] for t in preserved},digest_rows(db,preserved))
        check('original-migration-history',before['migration_history'],[list(r) for r in db.execute('SELECT * FROM schema_migrations WHERE version<=6 ORDER BY version')])
        rows=[dict(r) for r in db.execute('SELECT * FROM servers ORDER BY id')]
        for old,new in zip(before['servers'],rows,strict=True):
            check('legacy-fields-'+str(old['id']),old,{k:new[k] for k in old})
            check('backfilled-fields-'+str(old['id']),[1,1,old['created_at']],[new['enabled'],new['version'],new['updated_at']])
        check('foreign-keys-on',1,db.execute('PRAGMA foreign_keys').fetchone()[0]);check('foreign-key-check',[],db.execute('PRAGMA foreign_key_check').fetchall())
        report['upgraded_servers']=rows
        snapshot=digest_rows(db,before['tables'])
    check('idempotent-applied',0,upgrade(target)['applied'])
    with opened(target) as db:check('idempotent-all-rows',snapshot,digest_rows(db,before['tables']))
    report['backfill_source']='updated_at=旧行created_at；0006仅新增；不使用迁移时间冒充历史修改事件'
    report['script_bytes_0001_0006']=[{'path':p.relative_to(ROOT).as_posix(),'same':p.read_bytes()==(ROOT/'first-delivery/backend/migrations'/p.name).read_bytes()} for p in sorted((ROOT/'backend/migrations').glob('*.sql'))[:6]]
    check('original-six-migrations-byte-identical',True,all(r['same'] for r in report['script_bytes_0001_0006']))
    empty=lab.RUNTIME/'v6-current-empty-config';empty.mkdir(exist_ok=True);config.PROJECT_ROOT=empty
    currentapp=app.create_app({'APP_MODE':'demo','DATABASE_PATH':target,**lab.config(),'FRONTEND_DIST':ROOT/'runtime/build','SMTP_CONFIGURED':False})
    currentapp.extensions['mail']=lab.MockSMTP()
    private=json.loads((lab.RUNTIME/'private-login.json').read_text(encoding='utf-8'))
    member=lab.login(currentapp,private['accounts'][1]['login_name'],private['password'])
    response=member.get('/api/servers');check('legacy-current-api-200',200,response.status_code)
    from datetime import datetime,timezone,timedelta
    report['legacy_current_api']=response.json
    for row in rows:
        actual=next(r for r in response.json['data']['servers'] if r['id']==row['id'])
        expected=(datetime(1970,1,1,tzinfo=timezone.utc)+timedelta(milliseconds=row['created_at'])).isoformat(timespec='milliseconds').replace('+00:00','Z')
        check('legacy-iso-from-original-created-ms-'+str(row['id']),expected,actual['updated_at'])
report['blocked_events']=lab.BLOCKED;report['failed_checks']=sum(not c['match'] for c in report['checks'])
outfile='v6-before.json' if legacy else 'v6-upgrade.json'
(lab.RUNTIME/outfile).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'phase':sys.argv[1],'checks':len(report['checks']),'failed_checks':report['failed_checks'],'blocked_events':lab.BLOCKED}))
if report['failed_checks']:raise SystemExit(2)
