"""真实任命后的三类登记、身份维护、成员和管理边界、持久化。"""
from app import create_app
from test_auth import login
from test_membership_review import setup, post as review
from test_usage_registrations import usage, post as create
from test_server_correction import correction, patch
from test_server_disabling import disable,snapshot
from test_server_enabling import enable
from test_end_registrations import end
from test_update_registrations import update, AT
from test_member_profile import post as profile
from test_email_change import start as email_start, post as email_post,binding
from test_password_reset import grant,complete,NEW_PASSWORD
from test_membership import post as apply
from test_membership_revocation import revoke
from test_administration import appoint,payload,PATH


def test_true_appointment_three_states_identity_own_boundary_and_restart(correction,app):
    head,clients,accounts,sid,other,old,own,actor=correction;member=clients[0];target=accounts[0]['id']
    assert disable(head,sid).status_code==200
    assert enable(head,sid,{'expected_version':2}).status_code==200
    active=create(member,sid).json['data']['registration'];other_active=create(clients[1],sid).json['data']['registration']
    before=snapshot(app);assert appoint(head,target).status_code==200
    after=snapshot(app)
    for name in before:
        assert after[name]==([a|{'management_role':'admin'} if a['id']==target else a for a in before[name]] if name=='accounts' else before[name])
    assert member.get('/api/auth/context').json['data']['account']['role']=='admin'
    assert review(member,accounts[2]['id']).status_code==200
    assert patch(member,other['id'],dict(name='真实新任管理者修正',description='保留原关联',expected_version=1)).status_code==200
    for protected in [actor['id'],target,accounts[1]['id']]:
        if protected==accounts[1]['id']:assert appoint(head,protected).status_code==200
        frozen=snapshot(app);assert revoke(member,protected).status_code==403;assert snapshot(app)==frozen
    assert appoint(member,accounts[2]['id'],payload(head,accounts[2]['id'])).status_code==403
    assert apply(member,dict(platform_account='forged',research_group='forged',expected_version=2)).status_code==403
    assert review(member,target,extra={'role':'member'}).status_code==422
    assert profile(member,target,'Forged','组',version=1,extra={'role':'admin'}).status_code==422
    # 本人更新/结束/再创建、他人ID拒绝；随后冻结三类真实终态。
    assert update(member,other_active['id'],dict(AT,expected_version=1)).status_code==403
    assert end(member,other_active['id']).status_code==403
    assert update(member,active['id'],dict(AT,expected_version=1)).status_code==200
    assert end(member,active['id']).status_code==200
    current=create(member,sid).json['data']['registration']
    assert create(member,sid).status_code==409
    frozen=snapshot(app)
    assert profile(member,target,'AppointCurrent31','虚构当前组31',version=1).status_code==200
    flow,code=email_start(app,member,'appoint31-current@example.org')
    assert email_post(member,'complete',binding(flow,code)).status_code==200
    reset=app.test_client();_,_,cap=grant(app,reset,'appoint31-current@example.org');assert complete(reset,cap).status_code==200
    assert member.get(PATH).json['code']=='SESSION_RESET'
    assert login(member,'appoint31-current@example.org',NEW_PASSWORD).status_code==200
    assert member.get('/api/auth/context').json['data']['account']['role']=='admin'
    after=snapshot(app);assert after['registrations']==frozen['registrations'] and after['administration_head']==before['administration_head']
    detail=member.get(f'/api/servers/{sid}').json['data'];row=next(r for r in detail['plans'] if r['account_id']==target)
    assert row['email']=='appoint31-current@example.org' and row['research_group']=='虚构当前组31'
    for rid,kind in [(old['id'],'self'),(own['id'],'server_disabled'),(current['id'],None)]:assert member.get(f'/api/registrations/{rid}').json['data']['registration']['end_kind']==kind
    restarted=create_app({k:app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']})
    again=restarted.test_client();assert login(again,'appoint31-current@example.org',NEW_PASSWORD).status_code==200
    assert again.get('/api/auth/context').json['data']['account']['role']=='admin' and again.get('/api/management/servers').status_code==200
    assert snapshot(app)==after
    print('APPOINT AC04/09/10/11/15 E1-R4：真实任命/原会话审核修正、三类登记、本人边界、关联/Mock邮箱找回/重启，唯一head和登记完整保持。')


def test_real_admin_revokes_ordinary_member_and_manages_server_lifecycle(usage,app):
    head,clients,accounts,sid,_=usage;member=clients[0]
    assert create(clients[1],sid).status_code==201
    assert appoint(head,accounts[0]['id']).status_code==200
    before=snapshot(app)
    assert revoke(member,accounts[1]['id']).status_code==200
    # 普通资格维护不结束遗留；随后由许可的整台停用实际共同关闭。
    assert snapshot(app)['registrations']==before['registrations']
    assert disable(member,sid).status_code==200
    assert snapshot(app)['registrations'][0]['end_kind']=='server_disabled'
    assert enable(member,sid,{'expected_version':2}).status_code==200
    assert snapshot(app)['administration_head']==before['administration_head']
    assert create(member,sid).status_code==201
    print('APPOINT E1-R4：真实新任admin许可撤销普通成员/停用含遗留共同关闭/启用原对象/本人新登记。')
