"""3.2真实三类登记、全部旧管理拒绝、降级后身份维护/重申及重启。"""
from app import create_app
from test_auth import login,auth_post
from test_membership_review import setup, post as review
from test_usage_registrations import usage, post as create
from test_server_correction import correction,patch
from test_server_disabling import disable,snapshot
from test_server_enabling import enable
from test_end_registrations import end
from test_update_registrations import update,AT
from test_servers import post as new_server
from test_administration import appoint,PATH
from test_administration_demotion import demote,payload
from test_membership_revocation import revoke
from test_membership import post as apply
from test_member_profile import post as profile
from test_email_change import start as email_start,post as email_post,binding
from test_password_reset import grant,complete,NEW_PASSWORD


def test_real_demotion_all_management_denied_own_three_states_identity_and_restart(correction,app):
    head,clients,accounts,sid,other,old,closed,actor=correction;own=clients[0];target=accounts[0]['id']
    assert disable(head,sid).status_code==200
    assert enable(head,sid).status_code==200
    current=create(own,sid).json['data']['registration']
    assert create(clients[1],sid).status_code==201
    assert appoint(head,target).status_code==200
    assert new_server(own,{'name':'真实任命后管理正向对照'}).status_code==201
    assert revoke(head,target).status_code==403
    assert demote(head,target).status_code==200
    before=snapshot(app)
    requests=[lambda:review(own,accounts[2]['id']),lambda:revoke(own,accounts[1]['id']),
              lambda:profile(own,accounts[1]['id']),lambda:new_server(own,{'name':'不得创建'}),
              lambda:patch(own,other['id']),lambda:disable(own,sid,{'expected_version':3}),
              lambda:enable(own,sid,{'expected_version':3}),lambda:demote(own,actor['id'],payload(head,actor['id']))]
    for request in requests:assert request().status_code==403 and snapshot(app)==before
    for path in [PATH,'/api/management/members/applications','/api/management/members','/api/management/members/profiles','/api/management/servers']:
        r=own.get(path);assert r.status_code==403 and not r.json.get('data')
    # 3.3现已交付，真实降级后的原Cookie也必须被当前head授权拒绝。
    token=own.get('/api/auth/csrf').json['data']['csrf_token']
    assert own.post('/api/management/head/transfer',json={},headers={'X-CSRFToken':token}).status_code==403
    assert own.get(f'/api/servers/{sid}').json['data']['plans']
    assert own.get('/api/platform-accounts/lookup?platform_account=Platform14_1').status_code==200
    assert update(own,current['id'],dict(AT,expected_version=1)).status_code==200
    other_open=next(r for r in before['registrations'] if r['account_id']==accounts[1]['id'] and r['ended_at'] is None)
    assert update(own,other_open['id'],dict(AT,expected_version=1)).status_code==403
    assert end(own,other_open['id']).status_code==403
    assert end(own,current['id']).status_code==200
    current=create(own,sid).json['data']['registration'];assert create(own,sid).status_code==409
    frozen=snapshot(app)
    assert profile(head,target,'DemotionCurrent32','降级后当前组32').status_code==200
    flow,code=email_start(app,own,'demoted-current32@example.org')
    assert email_post(own,'complete',binding(flow,code)).status_code==200
    reset=app.test_client();_,_,cap=grant(app,reset,'demoted-current32@example.org');assert complete(reset,cap).status_code==200
    assert own.get('/api/auth/context').json['code']=='SESSION_RESET'
    assert login(own,'demoted-current32@example.org',NEW_PASSWORD).status_code==200
    assert own.get('/api/auth/context').json['data']['account']['role']=='member'
    assert snapshot(app)['registrations']==frozen['registrations']
    for record,kind in [(old,'self'),(closed,'server_disabled'),(current,None)]:
        assert own.get(f'/api/registrations/{record["id"]}').json['data']['registration']['end_kind']==kind
    assert revoke(head,target).status_code==200
    ctx=own.get('/api/auth/context').json['data'];assert ctx['identity_notice']=='membership_revoked'
    assert own.get(f'/api/servers/{sid}').status_code==403 and create(own,sid).status_code==403
    assert apply(own,dict(platform_account='DemotionCurrent32',research_group='降级后重申',expected_version=2)).status_code==200
    assert review(head,target,'rejected',version=3,reason='真实重申未通过').status_code==200
    assert apply(own,dict(platform_account='DemotionCurrent32',research_group='降级后重申',expected_version=4)).status_code==200
    assert review(head,target,version=5).status_code==200
    assert own.get('/api/auth/context').json['data']['account']['role']=='member'
    after=snapshot(app);assert after['registrations']==frozen['registrations'] and after['administration_head']==before['administration_head']
    restarted=create_app({k:app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']})
    again=restarted.test_client();assert login(again,'demoted-current32@example.org',NEW_PASSWORD).status_code==200
    assert again.get('/api/auth/context').json['data']['account']['role']=='member'
    assert again.get('/api/management/servers').status_code==403 and again.get(f'/api/servers/{sid}').status_code==200
    assert snapshot(app)==after
    print('DEMOTION AC05/07/11/12/17: real appoint/demote; old management denied, own/shared allowed, 3 states, identity, reapply, restart.')
