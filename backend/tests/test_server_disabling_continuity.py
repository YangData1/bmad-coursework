"""实际管理关闭→撤销/重申/补正/重审/资料/Mock邮箱密码维护→同库重启。"""
from app import create_app
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD
from test_usage_registrations import usage, post as create
from test_update_registrations import update, AT
from test_end_registrations import end
from test_server_correction import correction, patch
from test_server_disabling import disabling, disable, read, snapshot


def test_real_closed_terminal_survives_full_identity_chain_and_restart(disabling,app):
    head,clients,accounts,sid,other,old,own,actor=disabling;owner=clients[0];account=accounts[0]
    assert disable(head,sid).status_code==200
    closed=snapshot(app)
    assert revoke(head,account['id']).status_code==200
    assert apply(owner,dict(platform_account='Platform14_0',research_group='虚构重申27',expected_version=2)).status_code==200
    assert owner.get(f'/api/servers/{sid}').status_code==403
    assert review(head,account['id'],'rejected',version=3,reason='虚构补正').status_code==200
    assert apply(owner,dict(platform_account='Platform14_0',research_group='虚构重审27',expected_version=4)).status_code==200
    assert review(head,account['id'],version=5).status_code==200
    assert owner.get('/api/auth/context').json['data']['account']['role']=='member'
    assert profile_post(head,account['id'],'DisableCurrent27','虚构当前组27',version=2).status_code==200
    flow,code=email_start(app,owner,'disable-current27@example.org')
    assert email_post(owner,'complete',binding(flow,code)).status_code==200
    reset=app.test_client();_,_,cap=grant(app,reset,'disable-current27@example.org');assert complete(reset,cap).status_code==200
    assert owner.get(f'/api/registrations/{own["id"]}').status_code==401
    assert login(owner,'disable-current27@example.org',NEW_PASSWORD).status_code==200
    for item in [old,own]:
        result=owner.get(f'/api/registrations/{item["id"]}').json['data']['registration']
        assert result['end_kind']==('self' if item['id']==old['id'] else 'server_disabled')
    assert create(owner,sid).json['code']=='SERVER_DISABLED'
    assert update(owner,own['id'],dict(AT,expected_version=2)).json['code']=='REGISTRATION_ENDED'
    lookup=head.get('/api/platform-accounts/lookup?platform_account=DisableCurrent27').json['data']
    assert 'disable-current27@example.org' in str(lookup) and '虚构当前组27' in str(lookup)
    assert snapshot(app)['registrations']==closed['registrations']
    assert snapshot(app)['servers']==closed['servers'] and snapshot(app)['administration_head']==closed['administration_head']
    assert patch(head,sid,dict(name='真实停用后修正',expected_version=2,description='关闭保持')).status_code==200
    assert snapshot(app)['registrations']==closed['registrations'] and not read(head,sid).json['data']['server']['enabled']
    frozen=snapshot(app)
    restarted=create_app({k:app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']})
    client=restarted.test_client();assert login(client,'disable-current27@example.org',NEW_PASSWORD).status_code==200
    assert client.get(f'/api/servers/{sid}').json['data']['plans']==[]
    assert client.get(f'/api/registrations/{own["id"]}').json['data']['registration']['end_kind']=='server_disabled'
    assert snapshot(app)==frozen
    print('DISABLE_CONTINUITY AC11/14/16 全部真实API/CLI路径，无fixture冒充身份联动，原终态整行保持；同库重启通过。')
