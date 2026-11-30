"""S11-REVIEW-001：后端权威解析不变，IDNA等价域和原始本地部分独立回归。"""

import pytest

from app.services.registration_inputs import email_address
from test_registration import DETAILS, binding, post, rows, start


@pytest.mark.parametrize('separator', ['.', '。', '．', '｡'])
def test_idna_domain_separators_keep_local_part_and_complete_registration(app, client, separator):
    local = f'A{separator}B+Tag'
    address = f'{local}@例子{separator}中国'
    assert email_address(f'  {address}  ') == (address, f'{local}@xn--fsqu00a.xn--fiqs8s')
    flow, code = start(app, client, email=f'  {address}  ')
    assert flow['email'] == address
    assert app.extensions['mail'].deliveries[-1]['recipient'] == address
    current, = rows(app, 'email_flows')
    assert current['target_email'] == address
    assert current['target_email_key'] == f'{local}@xn--fsqu00a.xn--fiqs8s'
    assert post(client, 'complete', binding(flow, code)).json['code'] == 'REGISTERED'
    account, = rows(app, 'accounts')
    assert account['email'] == address
    assert account['email_key'] == current['target_email_key']
    assert account['membership_status'] == 'none'
    assert account['management_role'] == 'member'


def test_idna_equivalent_domains_share_cooldown_and_registered_email_uniqueness(app, client):
    flow, code = start(app, client, email='Test@例子。中国')
    original = rows(app, 'email_flows') + rows(app, 'email_challenges')
    for separator in ['.', '。', '．', '｡']:
        response = post(client, 'start', {**DETAILS, 'email': f'Test@例子{separator}中国'})
        assert response.json['code'] == 'RESEND_TOO_EARLY'
        assert rows(app, 'email_flows') + rows(app, 'email_challenges') == original
    assert len(app.extensions['mail'].deliveries) == 1
    assert post(client, 'complete', binding(flow, code)).json['code'] == 'REGISTERED'
    for separator in ['.', '。', '．', '｡']:
        response = post(client, 'start', {**DETAILS, 'login_name': 'Other', 'email': f'Test@例子{separator}中国'})
        assert response.json['code'] == 'EMAIL_REGISTERED'
    assert len(rows(app, 'accounts')) == 1
    assert len(app.extensions['mail'].deliveries) == 1


@pytest.mark.parametrize('address', [
    '', 'abc', 'Test@例子', '@例子。中国', 'Test@@例子。中国',
    'Test @例子。中国', 'Test@例子。中 国', 'Test@。中国', 'Test@例子。',
    '\nTest@例子。中国', 'Test@例子。中国\r\nBcc:other@example.org',
    'Test@例子。。中国', 'Test@-例子。中国', 'Test@例子。-中国',
    'Test@例子。中国\x00',
])
def test_idna_invalid_input_is_independently_rejected_without_challenge_or_mail(app, client, address):
    response = post(client, 'start', {**DETAILS, 'email': address})
    assert response.status_code == 422
    assert 'email' in response.json['field_errors']
    assert not rows(app, 'email_flows')
    assert not rows(app, 'email_challenges')
    assert not rows(app, 'accounts')
    assert not app.extensions['mail'].deliveries
