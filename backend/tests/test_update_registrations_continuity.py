"""2.5真实更新/self终态→身份维护→再次更新→应用重启。"""
from app import create_app
from app.data.database import opened
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD
from test_servers import post as server_post
from test_usage_registrations import usage, post, rows
from test_end_registrations import end
from test_update_registrations import update, AT, UNKNOWN


def test_actual_updated_plan_and_terminal_identity_cycle_restart(usage,app):
    head,clients,accounts,sid,_=usage;owner,account=clients[0],accounts[0]
    old=post(owner,sid,AT).json['data']['registration'];assert end(owner,old['id']).status_code==200
    r=post(owner,sid).json['data']['registration']
    assert update(owner,r['id'],dict(AT,expected_version=1,change_note='最新计划必须保持')).status_code==200
    original=rows(app)
    assert revoke(head,account['id']).status_code==200
    assert update(owner,r['id']).status_code==403
    assert apply(owner,dict(platform_account='Platform14_0',research_group='虚构重申25',expected_version=2)).status_code==200
    assert update(owner,r['id']).status_code==403
    assert review(head,account['id'],'rejected',version=3,reason='虚构补正').status_code==200
    assert apply(owner,dict(platform_account='Platform14_0',research_group='虚构重审25',expected_version=4)).status_code==200
    assert review(head,account['id'],version=5).status_code==200
    assert rows(app)==original
    assert profile_post(head,account['id'],'UpdateCurrent25','虚构当前资料25',version=2).status_code==200
    flow,code=email_start(app,owner,'update-current25@example.org');assert email_post(owner,'complete',binding(flow,code)).status_code==200
    reset=app.test_client();_,_,capability=grant(app,reset,'update-current25@example.org');assert complete(reset,capability).status_code==200
    assert update(owner,r['id']).status_code==401
    assert login(owner,'update-current25@example.org',NEW_PASSWORD).status_code==200 and rows(app)==original
    shared=clients[1].get(f'/api/servers/{sid}').json['data']['plans'][0]
    assert shared['platform_account']=='UpdateCurrent25' and shared['email']=='update-current25@example.org' and shared['research_group']=='虚构当前资料25'
    assert update(owner,r['id'],dict(UNKNOWN,expected_version=2,change_note='本次无法预计')).status_code==200
    assert rows(app)[0]==original[0]
    frozen=rows(app)
    restarted=create_app({k:app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']})
    fresh=restarted.test_client();assert login(fresh,account['login_name'],NEW_PASSWORD).status_code==200
    assert fresh.get(f'/api/servers/{sid}').json['data']['registration']['version']==3
    assert fresh.get(f'/api/registrations/{old["id"]}').json['data']['registration']['end_kind']=='self'
    assert rows(app)==frozen
    with opened(app.config['DATABASE_PATH']) as db:
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        assert db.execute('SELECT count(*) FROM administration_head').fetchone()[0]==1
    print('UPDATE_CONTINUITY E1-R1/R2真实更新+旧self→撤销/重申/补正/重审→资料核对/Mock换邮箱/找回→后续更新→同库重启；归属/计划/终态保持')
