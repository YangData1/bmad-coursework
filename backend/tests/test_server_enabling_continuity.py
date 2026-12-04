"""启用后的三类登记经真实身份维护不变，重启及另路径完整备份恢复。"""
from pathlib import Path
import sqlite3
import pytest
from app import create_app
from app.data.database import opened
from app.data.migrations import validate
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD
from test_usage_registrations import usage, post as create
from test_end_registrations import end
from test_server_correction import correction
from test_server_disabling import disabling, snapshot
from test_server_enabling import enabling, enable


def test_real_reapplication_profile_email_password_and_restart(enabling, app):
    head, clients, accounts, sid, _, old, own, _ = enabling
    owner = clients[0]; account = accounts[0]
    assert enable(head, sid).status_code == 200
    n = create(owner, sid).json['data']['registration']
    frozen = snapshot(app)
    assert revoke(head, account['id']).status_code == 200
    assert apply(owner, dict(platform_account='Platform14_0', research_group='虚构重申28', expected_version=2)).status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 403
    assert create(owner, sid).status_code == 403
    assert review(head, account['id'], 'rejected', version=3, reason='虚构补正').status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 403
    assert apply(owner, dict(platform_account='Platform14_0', research_group='虚构重审28', expected_version=4)).status_code == 200
    assert review(head, account['id'], version=5).status_code == 200
    assert owner.get('/api/auth/context').json['data']['account']['role'] == 'member'
    assert profile_post(head, account['id'], 'EnableCurrent28', '虚构当前组28', version=2).status_code == 200
    flow, code = email_start(app, owner, 'enable-current28@example.org')
    assert email_post(owner, 'complete', binding(flow, code)).status_code == 200
    reset = app.test_client(); _, _, cap = grant(app, reset, 'enable-current28@example.org')
    assert complete(reset, cap).status_code == 200
    assert owner.get(f'/api/registrations/{own["id"]}').status_code == 401
    assert login(owner, 'enable-current28@example.org', NEW_PASSWORD).status_code == 200
    for item, kind in [(old, 'self'), (own, 'server_disabled'), (n, None)]:
        assert owner.get(f'/api/registrations/{item["id"]}').json['data']['registration']['end_kind'] == kind
    assert create(owner, sid).json['code'] == 'REGISTRATION_EXISTS'
    detail = head.get(f'/api/servers/{sid}').json['data']
    assert len(detail['plans']) == 1 and detail['plans'][0]['email'] == 'enable-current28@example.org'
    assert detail['plans'][0]['research_group'] == '虚构当前组28'
    after = snapshot(app)
    assert after['registrations'] == frozen['registrations'] and after['servers'] == frozen['servers']
    restarted = create_app({k: app.config[k] for k in ['APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY']})
    again = restarted.test_client(); assert login(again, 'enable-current28@example.org', NEW_PASSWORD).status_code == 200
    assert again.get(f'/api/servers/{sid}').json['data']['registration']['id'] == n['id']
    assert snapshot(app) == after
    print('ENABLE AC12 真实撤销/重申/拒绝/补正/获批/关联/Mock换邮箱找回；三类登记完整保持、重启持久。')


def test_full_database_backup_restore_other_path(enabling, app, tmp_path):
    head, clients, _, sid, *_ = enabling
    assert enable(head, sid).status_code == 200
    new = create(clients[0], sid).json['data']['registration']
    original = Path(app.config['DATABASE_PATH']); backup = tmp_path/'fictional-current-backup.sqlite3'
    restored = tmp_path/'fictional-restored.sqlite3'
    def full(db):
        names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {name: [tuple(r) for r in db.execute(f'SELECT * FROM "{name}" ORDER BY 1')] for name in names}
    with opened(original) as source:
        before = full(source)
        with opened(backup, create=True) as destination: source.backup(destination)
    # 先保留现状备份，再从备份恢复到另一个此前不存在文件；不覆盖原库。
    assert not restored.exists()
    with opened(backup) as source, opened(restored, create=True) as destination: source.backup(destination)
    with opened(restored) as restored_db, opened(original) as source:
        assert full(restored_db) == before == full(source)
        assert not restored_db.execute('PRAGMA foreign_key_check').fetchall()
        assert restored_db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        validate(restored_db)
        indexes = restored_db.execute("SELECT sql FROM sqlite_master WHERE name='uq_registration_open_account_server'").fetchone()[0]
        assert 'WHERE ended_at IS NULL' in indexes
        assert restored_db.execute('SELECT count(*) FROM administration_head WHERE slot=1').fetchone()[0] == 1
    config = {k: app.config[k] for k in ['APP_MODE', 'SECRET_KEY', 'OTP_HMAC_KEY']}
    copy_app = create_app(config | {'DATABASE_PATH': str(restored)})
    copy_owner = copy_app.test_client(); assert login(copy_owner, 'Review_申请0').status_code == 200
    # fixture中的系统登录名以真实账号返回为准，不凭平台账号推断。
    assert copy_owner.get(f'/api/servers/{sid}').json['data']['registration']['id'] == new['id']
    assert create(copy_owner, sid).json['code'] == 'REGISTRATION_EXISTS'
    assert end(copy_owner, new['id']).status_code == 200
    assert create(copy_owner, sid).status_code == 201
    with opened(original) as source: assert full(source) == before
    print('ENABLE AC15 SQLite backup/另路径恢复、全表/结构校验/外键/索引/head/副本启动及真实约束，原库逐字段保持。')
