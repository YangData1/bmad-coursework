"""通过共同运行辅助器，在runtime新副本验证1.7及真实前序业务链。"""
from contextlib import closing
from datetime import datetime
import hashlib
import importlib.metadata
import json
from pathlib import Path
import secrets
import sqlite3

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import lab_runtime as lab

PATH = '/api/management/members/profiles'


def saved(dbname):
    with closing(sqlite3.connect(lab.checked_database(dbname))) as db:
        db.row_factory = sqlite3.Row
        names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {name:[dict(r) for r in db.execute('SELECT * FROM '+name)] for name in names}


def clone_database(name):
    with closing(sqlite3.connect(lab.checked_database('baseline.sqlite3'))) as source:
        with closing(sqlite3.connect(lab.checked_database(name))) as target:
            source.backup(target)


def main():
    directory = lab.RUNTIME / ('review17-runtime-' + datetime.now().strftime('%Y%m%dT%H%M%S%f'))
    directory.mkdir()
    private = json.loads((lab.RUNTIME/'private-login.json').read_text(encoding='utf-8'))
    baseline_before = hashlib.sha256(lab.checked_database('baseline.sqlite3').read_bytes()).hexdigest()
    report = {'observed_at':lab.now(),'cwd':str(lab.ROOT),'modes':[], 'real_mail_attempts':0,
              'independent_review':True,'human_acceptance':None,
              'versions':{name:importlib.metadata.version(name) for name in ['Flask','Werkzeug','Flask-WTF','waitress','pytest','email-validator']},
              'sqlite_version':sqlite3.sqlite_version}
    for mode in ['demo','development']:
        dbname=directory.name+'/'+mode+'.sqlite3';clone_database(dbname)
        app=lab.application(mode,dbname,directory.name+'/'+mode+'-private-inbox.json')
        head=lab.login(app,'Lab_主管',private['password'])
        viewer=lab.login(app,'Lab_乙',private['password'])
        # 原注册/申请/审核建立本轮新目标；不使用直接INSERT代替实际前序业务。
        member=app.test_client();password=secrets.token_urlsafe(24)
        flow=lab.post(member,'/api/auth/register/start',dict(login_name='Story17_'+mode,email='story17-'+mode+'@example.org',password=password))
        lab.post(member,'/api/auth/register/complete',lab.binding(flow,lab.code(app)))
        account=lab.post(member,'/api/auth/login',dict(identifier='Story17_'+mode,password=password))['account']
        target=account['account_id'];platform='Source17_'+mode
        lab.post(member,'/api/me/membership-application',dict(platform_account=platform,research_group='明确虚构初始组17',expected_version=None))
        lab.post(head,f'/api/management/members/applications/{target}/review',dict(decision='approved',reason='',expected_version=1))
        before=saved(dbname)
        initial=head.get(f'{PATH}/{target}').json['data']
        old_lookup=viewer.get('/api/platform-accounts/lookup',query_string={'platform_account':platform})
        assert old_lookup.json['data']['contact']['email']==account['email']
        requests=[]
        def update(value,group,version):
            token=head.get('/api/auth/csrf').json['data']['csrf_token']
            r=head.post(f'{PATH}/{target}',json=dict(platform_account=value,research_group=group,expected_version=version),headers={'X-CSRFToken':token})
            requests.append(dict(method='POST',path=f'{PATH}/{target}',status=r.status_code,code=r.json['code'],
                request_id=r.json['request_id'],cache_control=r.headers.get('Cache-Control')))
            assert r.status_code==200,r.json['code']
            return r.json['data']
        group_only=update(platform,'明确虚构只改课题组17',1)
        assert group_only['verified_profile']['version']==2
        updated=update('Updated17_'+mode,'明确虚构更新组17',2)
        key=updated['verified_profile']['platform_account']
        lookup=viewer.get('/api/platform-accounts/lookup',query_string={'platform_account':key})
        assert lookup.json['data']['contact']==dict(platform_account=key,research_group='明确虚构更新组17',email=account['email'],member_disabled=False)
        assert viewer.get('/api/platform-accounts/lookup',query_string={'platform_account':platform}).json['data']['contact'] is None
        after=saved(dbname)
        assert {k:v for k,v in before.items() if k!='verified_profiles'}=={k:v for k,v in after.items() if k!='verified_profiles'}
        assert len(after['verified_profiles'])==len(before['verified_profiles'])
        unauthorized=[]
        actors=[('anonymous',app.test_client(),401)]
        for name in ['Lab_未申请','Lab_待审','Lab_未通过','Lab_已撤销','Lab_重申']:
            actors.append((name,lab.login(app,name,private['password']),403))
        actors.append(('ordinary-active',viewer,403))
        for label,client,status in actors:
            for path in [PATH,f'{PATH}/{target}']:
                r=client.get(path)
                assert r.status_code==status and not r.json.get('data')
                assert not any(marker in r.text for marker in [key,'明确虚构更新组17',account['email']])
                assert r.headers['Cache-Control']=='no-store'
                unauthorized.append(dict(actor=label,path=path,status=r.status_code,shared_fields_returned=0,request_id=r.json['request_id']))
            if label!='ordinary-active':
                r=client.get('/api/platform-accounts/lookup',query_string={'platform_account':key})
                assert r.status_code==status and not r.json.get('data')
                unauthorized.append(dict(actor=label,path='/api/platform-accounts/lookup',status=r.status_code,shared_fields_returned=0))
        # 真实1.6撤销后只维护profile，不恢复资格，再走原申请/审核。
        lab.post(head,f'/api/management/members/{target}/revoke',{})
        revoked_before=saved(dbname)
        update(key,'明确虚构撤销后核对组17',3)
        assert member.get('/api/platform-accounts/lookup',query_string={'platform_account':key}).status_code==403
        assert viewer.get('/api/platform-accounts/lookup',query_string={'platform_account':key}).json['data']['contact']['member_disabled'] is True
        revoked_after=saved(dbname)
        assert revoked_before['accounts']==revoked_after['accounts'] and revoked_before['membership_applications']==revoked_after['membership_applications']
        lab.post(member,'/api/me/membership-application',dict(platform_account=key,research_group='明确虚构重审组17',expected_version=2))
        lab.post(head,f'/api/management/members/applications/{target}/review',dict(decision='approved',reason='',expected_version=3))
        persisted=head.get(f'{PATH}/{target}').json['data']
        restart=lab.application(mode,dbname,directory.name+'/'+mode+'-restart-private-inbox.json')
        restarted_head=lab.login(restart,'Lab_主管',private['password'])
        assert restarted_head.get(f'{PATH}/{target}').json['data']==persisted
        assert member.get('/api/auth/context').json['data']['account']['membership_status']=='active'
        with closing(sqlite3.connect(lab.checked_database(dbname))) as third:
            assert not third.execute('PRAGMA foreign_key_check').fetchall()
            assert not third.execute("SELECT name FROM sqlite_master WHERE name IN ('servers','registrations')").fetchall()
        report['modes'].append(dict(mode=mode,database=str(lab.checked_database(dbname).relative_to(lab.ROOT)),
            normal_predecessors=['registration','login','application','existing-bootstrap-head','review'],
            group_only=True,both_fields=True,old_key_empty=True,current_lookup_correct=True,identity_other_tables_unchanged=True,
            real_revocation_reapply_review=True,revoked_profile_edit_did_not_restore_qualification=True,
            restart_equal=True,foreign_keys=True,no_registration_tables=True,initial_version=initial['verified_profile']['version'],
            final_profile=persisted,requests=requests,unauthorized=unauthorized))
    report['baseline_database_unchanged']=baseline_before==hashlib.sha256(lab.checked_database('baseline.sqlite3').read_bytes()).hexdigest()
    report['blocked_events']=lab.BLOCKED
    assert report['baseline_database_unchanged'] and not lab.BLOCKED
    (directory/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(result='passed',report=str((directory/'result.json').relative_to(lab.ROOT)),modes=['demo','development'],
        real_predecessor_chain=True,real_mail_attempts=0,baseline_unchanged=True),ensure_ascii=False))


if __name__=='__main__':main()
