"""独立评审探针；仅新test库，未来状态均明确受控，不修改产品。"""

import json
from pathlib import Path
import smtplib
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'backend/tests')]

from app import create_app
from app.config import ConfigurationError
from app.data.database import opened, transaction
from app.services import auth as auth_service
from test_auth import login
from test_bootstrap_head import snapshot
from test_membership import post as apply
from test_membership_review import setup, post as review


def forbidden_smtp(*_args, **_kwargs):
    raise AssertionError('评审禁止真实SMTP')


def main():
    smtplib.SMTP = smtplib.SMTP_SSL = forbidden_smtp
    application = create_app({'APP_MODE': 'test'})
    checks = []
    endpoint = '/api/platform-accounts/lookup'
    try:
        head, _, clients, accounts = setup.__wrapped__(application)
        for account in accounts[:2]:
            assert review(head, account['id']).status_code == 200
        actor, target = clients[0], accounts[1]

        def read(client=actor, key='Platform14_1'):
            response = client.get(endpoint, query_string={'platform_account': key})
            assert response.headers['Cache-Control'] == 'no-store'
            assert response.json['request_id']
            return response

        positive = read()
        assert positive.status_code == 200
        assert positive.json['data']['contact']['email'] == target['email']
        assert set(positive.json['data']['contact']) == {
            'platform_account', 'research_group', 'email', 'member_disabled'}
        checks.append({'id': 'IR-01', 'result': 'pass', 'positive': positive.json['data']})

        # 只模拟未来已完成邮箱变更的数据状态，绝不宣称已执行1.8。
        current_email = 'independent-current15@example.org'
        with opened(application.config['DATABASE_PATH']) as db, transaction(db):
            db.execute('UPDATE accounts SET email=?,email_key=?,email_version=email_version+1 WHERE id=?',
                       (current_email, current_email, target['id']))
        unchanged_profile = snapshot(application.config['DATABASE_PATH'])['verified_profiles']
        assert read().json['data']['contact']['email'] == current_email
        assert snapshot(application.config['DATABASE_PATH'])['verified_profiles'] == unchanged_profile
        checks.append({'id': 'IR-02', 'result': 'pass', 'controlled': 'accounts当前邮箱读源；不是1.8流程'})

        with opened(application.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?",
                       (target['id'],))
        assert apply(clients[1], {'platform_account': 'PrivateDraft_IR15',
                                 'research_group': '不公开草稿IR15', 'expected_version': 2}).status_code == 200
        for state in ['pending', 'rejected']:
            if state == 'rejected':
                assert review(head, target['id'], 'rejected', version=3, reason='不公开原因IR15').status_code == 200
            response = read()
            assert response.json['data']['contact'] == {
                'platform_account': 'Platform14_1', 'research_group': '虚构申请组1',
                'email': current_email, 'member_disabled': True}
            assert read(key='PrivateDraft_IR15').json['data']['contact'] is None
            denied = read(clients[1])
            assert denied.status_code == 403 and 'data' not in denied.json
            assert all(marker not in response.text + denied.text for marker in ['不公开草稿IR15', '不公开原因IR15'])
        checks.append({'id': 'IR-03', 'result': 'pass', 'controlled': '目标撤销；真实重申/拒绝；目标可联系、本人403'})

        with opened(application.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
        assert read().status_code == 200
        with opened(application.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?", (accounts[0]['id'],))
        assert read().status_code == 200
        checks.append({'id': 'IR-04', 'result': 'pass', 'controlled': '合法admin→member保留active共享能力；非史诗3流程'})

        original = auth_service.require_head
        def reject_head(db):
            assert db.in_transaction
            raise ConfigurationError('受控head依赖失效，不包含对象资料')
        auth_service.require_head = reject_head
        try:
            unavailable = read()
            assert unavailable.status_code == 503 and unavailable.json['code'] == 'HEAD_INVALID'
            assert 'data' not in unavailable.json and current_email not in unavailable.text
        finally:
            auth_service.require_head = original
        assert read().status_code == 200
        checks.append({'id': 'IR-05', 'result': 'pass', 'controlled': '正常模式同事务调用head核验；注入失败503零资料并恢复'})

        second = application.test_client()
        assert login(second, 'Review_申请0').status_code == 200
        assert read(second).status_code == 200
        with opened(application.config['DATABASE_PATH']) as db, transaction(db):
            db.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (accounts[0]['id'],))
        before = snapshot(application.config['DATABASE_PATH'])
        for client in [actor, second]:
            response = read(client)
            assert response.status_code == 401 and response.json['code'] == 'SESSION_RESET'
            assert 'data' not in response.json and current_email not in response.text
        assert snapshot(application.config['DATABASE_PATH']) == before
        checks.append({'id': 'IR-06', 'result': 'pass', 'controlled': '服务端登录版本变化使两个真实旧Cookie均401；非1.9流程'})

        report = {'checks': checks, 'test_database_only': True, 'real_smtp_attempts': 0,
                  'product_changes': False, 'human_acceptance': None}
        Path(__file__).with_suffix('.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'passed': len(checks), 'real_smtp_attempts': 0}, ensure_ascii=False))
    finally:
        application.extensions['test_directory'].cleanup()


if __name__ == '__main__':
    main()
