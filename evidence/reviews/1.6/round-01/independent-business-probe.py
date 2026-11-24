"""独立评审反例；仅新建test临时库、MockSMTP，所有业务变化走正式API/CLI。"""

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import secrets
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'backend'))
from app import create_app
from app.data.database import opened
from app.services import membership_revocation as service

OUTPUT = Path(__file__).with_name('independent-business-probe.json')
app = create_app({'APP_MODE': 'test'})
password = secrets.token_urlsafe(24)
checks = []


def post(client, url, body):
    csrf = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(url, json=body, headers={'X-CSRFToken': csrf})


def success(response):
    assert response.status_code == 200, (response.status_code, response.json['code'])
    return response.json['data']


def setup(name, platform):
    client = app.test_client()
    flow = success(post(client, '/api/auth/register/start', {
        'login_name': name, 'email': name + '@example.org', 'password': password}))
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    success(post(client, '/api/auth/register/complete', {
        **{k: flow[k] for k in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')}, 'code': code}))
    account = success(post(client, '/api/auth/login', {'identifier': name, 'password': password}))['account']
    success(post(client, '/api/me/membership-application', {
        'platform_account': platform, 'research_group': '独立评审原已核对组_' + name, 'expected_version': None}))
    return client, account['account_id']


def decide(head, target, version, decision='approved'):
    return post(head, f'/api/management/members/applications/{target}/review', {
        'expected_version': version, 'decision': decision, 'reason': '独立评审真实拒绝原因' if decision == 'rejected' else ''})


def revoke(head, target):
    return post(head, f'/api/management/members/{target}/revoke', {})


def lookup(client, key):
    return client.get('/api/platform-accounts/lookup', query_string={'platform_account': key})


def snapshot():
    with opened(app.config['DATABASE_PATH']) as db:
        return {name: [dict(r) for r in db.execute('SELECT * FROM ' + name + ' ORDER BY 1')]
                for name in ['accounts', 'membership_applications', 'verified_profiles', 'administration_head']}


def denied(client, label):
    response = lookup(client, 'Review16_ObserverPlatform')
    assert response.status_code == 403 and not response.json.get('data')
    assert 'review16_observer@example.org' not in response.text
    assert response.headers['Cache-Control'] == 'no-store'
    checks.append({'case': label, 'status': response.status_code, 'shared_values': 0})


try:
    head, head_id = setup('review16_head', 'Review16_HeadPlatform')
    app.config['APP_MODE'] = 'bootstrap'
    result = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', 'review16_head',
        '--application-version', '1', '--platform-account', 'Review16_HeadPlatform',
        '--research-group', '独立评审原已核对组_review16_head', '--verification-source', '明确虚构独立评审API申请', '--confirm'])
    assert result.exit_code == 0
    app.config['APP_MODE'] = 'test'
    target, target_id = setup('review16_target', 'Review16_OldPlatform')
    observer, observer_id = setup('review16_observer', 'Review16_ObserverPlatform')
    for account_id in [target_id, observer_id]:
        success(decide(head, account_id, 1))
    positive = success(lookup(target, 'Review16_ObserverPlatform'))['contact']
    assert positive['email'] == 'review16_observer@example.org'
    before = snapshot()
    assert revoke(head, head_id).json['code'] == 'MANAGEMENT_TARGET_PROTECTED'
    assert snapshot() == before

    # 在真实UPDATE之后、返回快照时注入约束异常；核对409与完整回滚。
    original = service.target_snapshot
    def fail_after_write(db, account_id):
        if db.execute('SELECT membership_status FROM accounts WHERE id=?', (account_id,)).fetchone()[0] == 'revoked':
            raise sqlite3.IntegrityError('review injected constraint failure')
        return original(db, account_id)
    service.target_snapshot = fail_after_write
    try:
        failed = revoke(head, target_id)
        assert failed.status_code == 409 and failed.json['code'] == 'REVOCATION_CONFLICT'
    finally:
        service.target_snapshot = original
    assert snapshot() == before
    checks.append({'case': 'constraint_exception_after_actual_update', 'status': 409, 'complete_business_rollback': True})

    success(revoke(head, target_id))
    revoked = snapshot()
    target_row = next(r for r in revoked['accounts'] if r['id'] == target_id)
    assert target_row['revocation_seq'] == 1 and target_row['auth_version'] == 1
    assert success(target.get('/api/auth/context'))['identity_notice'] == 'membership_revoked'
    success(post(target, '/api/auth/notices/ack', {}))
    assert revoke(head, target_id).json['code'] == 'ALREADY_REVOKED'
    assert snapshot() == revoked
    denied(target, 'real_revocation_original_cookie')

    # 第二个本人会话重新登录不授资格；旧会话保留以检查下一次撤销提醒。
    applicant = app.test_client()
    success(post(applicant, '/api/auth/login', {'identifier': 'review16_target', 'password': password}))
    denied(applicant, 'relogin_before_reapplication')
    linked = post(applicant, '/api/me/membership-application', {
        'platform_account': 'Review16_ObserverPlatform', 'research_group': '错误重申草稿', 'expected_version': 2})
    assert linked.status_code == 409 and linked.json['code'] == 'PLATFORM_ACCOUNT_LINKED'
    assert 'review16_observer@example.org' not in linked.text and snapshot() == revoked
    checks.append({'case': 'reapply_to_other_verified_platform', 'status': 409, 'business_unchanged': True})

    for version, group in [(2, '独立评审重申草稿'), (4, '独立评审补正后组')]:
        success(post(applicant, '/api/me/membership-application', {
            'platform_account': 'Review16_NewPlatform', 'research_group': group, 'expected_version': version}))
        denied(applicant, 'pending_version_' + str(version + 1))
        assert snapshot()['verified_profiles'] == before['verified_profiles']
        assert success(lookup(observer, 'Review16_NewPlatform'))['contact'] is None
        old = success(lookup(observer, 'Review16_OldPlatform'))['contact']
        assert old['email'] == 'review16_target@example.org' and old['member_disabled']
        assert old['research_group'] == '独立评审原已核对组_review16_target'
        if version == 2:
            success(decide(head, target_id, 3, 'rejected'))
            own = success(applicant.get('/api/me/membership-application'))
            assert own['application']['reason'] == '独立评审真实拒绝原因'
            denied(applicant, 'rejected_before_correction')
    success(decide(head, target_id, 5))
    context = success(applicant.get('/api/auth/context'))
    assert context['account']['account_id'] == target_id and context['account']['role'] == 'member'
    assert context['permissions']['shared'] and not context['permissions']['management']
    assert success(lookup(observer, 'Review16_OldPlatform'))['contact'] is None
    new = success(lookup(observer, 'Review16_NewPlatform'))['contact']
    assert new['research_group'] == '独立评审补正后组' and not new['member_disabled']
    approved = snapshot()
    assert decide(head, target_id, 1).json['code'] == 'APPLICATION_VERSION_CONFLICT'
    assert snapshot() == approved
    checks.append({'case': 'real_reapply_reject_correct_approve_changed_platform', 'old_profile_retained_until_approval': True,
                   'stable_account_id': target_id, 'approved_role': 'member', 'old_review_rejected': True})

    success(revoke(head, target_id))
    twice = snapshot()
    assert next(r for r in twice['accounts'] if r['id'] == target_id)['revocation_seq'] == 2
    assert success(target.get('/api/auth/context'))['identity_notice'] == 'membership_revoked'
    assert revoke(head, target_id).json['code'] == 'ALREADY_REVOKED' and snapshot() == twice
    denied(target, 'second_revocation_old_cookie_seen_first_notice')
    denied(applicant, 'second_revocation_reapproved_session')
    unchanged = ['id', 'login_name', 'login_key', 'email', 'email_key', 'email_version', 'password_hash', 'auth_version', 'created_at']
    original_account = next(r for r in before['accounts'] if r['id'] == target_id)
    final_account = next(r for r in twice['accounts'] if r['id'] == target_id)
    assert all(original_account[k] == final_account[k] for k in unchanged)
    assert twice['administration_head'] == before['administration_head'] and len(twice['accounts']) == 3
    checks.append({'case': 'second_real_revocation_cycle', 'revocation_seq': 2, 'auth_version': 1,
                   'old_ack_does_not_hide_new_notice': True, 'stable_identity_and_head': True})
    OUTPUT.write_text(json.dumps({'observed_at': datetime.now(timezone.utc).isoformat(), 'checks': checks,
        'business_setup': 'real registration/verification/login/application/CLI bootstrap/review APIs',
        'business_sql_writes': 0, 'revocation_fixture_used': False, 'mock_deliveries': len(app.extensions['mail'].deliveries),
        'personal_database_used': False, 'real_mail_attempts': 0, 'human_acceptance': None}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('独立反例全部通过：约束异常回滚、关联冲突、草稿保留旧profile、真实拒绝补正获批、双周期收权和提醒。')
finally:
    app.extensions['test_directory'].cleanup()
