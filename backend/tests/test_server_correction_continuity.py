"""真实修正与身份/资料维护、后续本人操作及同库重启。"""
from app import create_app
from app.data.database import opened, transaction
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start,post as email_post,binding
from test_password_reset import grant,complete,NEW_PASSWORD
from test_usage_registrations import usage,post as create,rows
from test_update_registrations import update,AT,UNKNOWN
from test_end_registrations import end
from test_server_correction import correction,patch,read,business


def test_real_identity_and_profile_cycle_correction_and_original_operations_restart(correction,app):
    head,clients,accounts,sid,_,old,own,_=correction;owner=clients[0];account=accounts[0]
    original=business(app)
    assert revoke(head,account['id']).status_code==200
    assert patch(head,sid).status_code==200
    shared=clients[1].get(f'/api/servers/{sid}').json['data']['plans']
    target=next(r for r in shared if r['account_id']==account['id'])
    assert target['member_disabled'] is True and target['email']==account['email']
    assert apply(owner,dict(platform_account='Platform14_0',research_group='虚构重申26',expected_version=2)).status_code==200
    assert owner.get(f'/api/servers/{sid}').status_code==403
    assert review(head,account['id'],'rejected',version=3,reason='虚构补正').status_code==200
    assert apply(owner,dict(platform_account='Platform14_0',research_group='虚构重审26',expected_version=4)).status_code==200
    assert review(head,account['id'],version=5).status_code==200
    assert owner.get('/api/auth/context').json['data']['account']['role']=='member'
    assert profile_post(head,account['id'],'CorrectionCurrent26','虚构当前课题组26',version=2).status_code==200
    flow,code=email_start(app,owner,'correction-current26@example.org')
    assert email_post(owner,'complete',binding(flow,code)).status_code==200
    reset=app.test_client();_,_,cap=grant(app,reset,'correction-current26@example.org');assert complete(reset,cap).status_code==200
    assert owner.get(f'/api/servers/{sid}').status_code==401
    assert login(owner,'correction-current26@example.org',NEW_PASSWORD).status_code==200
    assert patch(head,sid,dict(name='真实资料维护后的原服务器',expected_version=2,description='新识别说明')).status_code==200
    assert rows(app)==original['registrations']
    current=clients[1].get(f'/api/servers/{sid}').json['data']
    target=next(r for r in current['plans'] if r['account_id']==account['id'])
    assert target['platform_account']=='CorrectionCurrent26' and target['research_group']=='虚构当前课题组26'
    assert target['email']=='correction-current26@example.org' and target['member_disabled'] is False
    assert current['server']['id']==sid and current['server']['name']=='真实资料维护后的原服务器'
    assert update(owner,own['id'],dict(UNKNOWN,expected_version=2,change_note='修正后本人继续计划')).status_code==200
    assert end(owner,own['id']).status_code==200
    fresh=create(owner,sid,AT).json['data']['registration']
    assert fresh['id']!=own['id'] and fresh['server_id']==sid
    assert end(owner,old['id']).json['code']=='ALREADY_ENDED'
    frozen=business(app)
    restarted=create_app({k:app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']})
    actor=restarted.test_client();assert login(actor,'correction-current26@example.org',NEW_PASSWORD).status_code==200
    assert actor.get(f'/api/servers/{sid}').json['data']['registration']['id']==fresh['id']
    assert business(app)==frozen and frozen['administration_head']==original['administration_head']
    print('CORRECTION_CONTINUITY 真实多人/更新/self→修正→撤销/重申/未过/补正/重审→资料核对/Mock换邮箱/找回→原ID修正/本人更新结束新建→重启；E1-R1/R2原归属/终态保持。')


def test_fixture_disabled_terminal_and_server_state_remain_exact(correction,app):
    head,_,_,sid,*_=correction
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        db.execute("UPDATE registrations SET ended_at=updated_at, end_kind='server_disabled',end_reason='服务器停用',ended_by=?,version=version+1 WHERE server_id=? AND ended_at IS NULL",(correction[-1]['id'],sid))
        db.execute('UPDATE servers SET enabled=0 WHERE id=?',(sid,))
    before=business(app)
    response=patch(head,sid)
    assert response.status_code==200 and response.json['data']['server']['enabled'] is False
    after=business(app)
    assert after['registrations']==before['registrations'] and after['servers'][0]['enabled']==0
    assert any(r['end_kind']=='self' for r in after['registrations'])
    assert any(r['end_kind']=='server_disabled' for r in after['registrations'])
    print('CORRECTION_FIXTURE 合法停用/server_disabled前置整行保持，不宣称2.7停用流程已实现。')
