"""公开本人找回；验证码→一次能力→原子改密，不授予登录或资格。"""

import hmac
import secrets

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

from ..data import password_reset as data, registration as verification_data
from ..data.database import get_db, transaction
from .email_verification import (now_ms, iso, token_hash, prepare_challenge, verify_challenge,
                                 update_send_state, deliver)
from .registration_inputs import RegistrationError, email_address, flow_request, password_value


def unavailable():
    return RegistrationError('RESET_UNAVAILABLE', '重置凭据已失效、已使用或账号凭据已变化，请按原流程重新办理。', 409)


def send_callback(db, flow_id, generation, state):
    update_send_state(db, flow_id, generation, state, now_ms())


def begin(payload):
    if not isinstance(payload, dict) or set(payload) != {'email'}:
        raise RegistrationError('VALIDATION_ERROR', '找回仅接受当前邮箱字段。')
    try:
        _, key = email_address(payload['email'])
    except ValueError as error:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors={'email': str(error)}) from None
    db = get_db()
    mail = current_app.extensions['mail']
    if getattr(mail, 'configured', True) is False:
        raise RegistrationError('MAIL_NOT_CONFIGURED', '邮件依赖未配置，请联系本机负责人配置后重试。', 503)
    capability = secrets.token_urlsafe(32)
    with transaction(db):
        account = data.account_by_email(db, key)
        if account is None:
            raise RegistrationError('RESET_EMAIL_UNKNOWN', '该邮箱不是当前已注册邮箱，请核对地址或使用原系统登录名登录。', 409,
                                    {'email': '请填写该账号当前已验证邮箱。'})
        now = now_ms()
        previous = data.scope(db, account['id'], key)
        if previous and now < previous['resend_at']:
            raise RegistrationError('RESEND_TOO_EARLY', '尚未到60秒，请等待后重新获取；原验证码或重置凭据未改变。', 409,
                                    data={'resend_at': iso(previous['resend_at']), 'server_now': iso(now)})
        flow = data.prepare_flow(db, account, token_hash(capability), previous, now)
        code = prepare_challenge(db, flow, now)
    state = deliver(mail, db, flow, code, send_callback, subject='重设本人密码验证码', purpose='找回并重设本人系统密码')
    return {'flow_id': flow['id'], 'flow_token': capability, 'generation': flow['current_generation'],
            'submission_version': flow['submission_version'], 'email': flow['target_email'], 'send_state': state,
            'server_now': iso(now_ms()), 'expires_at': iso(now + 600_000), 'resend_at': iso(now + 60_000)}


def verify(payload):
    key = flow_request(payload, with_code=True, label='找回密码')
    db = get_db()
    wrong = None
    capability = secrets.token_urlsafe(32)
    with transaction(db):
        now = now_ms()
        flow = verification_data.flow(db, payload['flow_id'])
        if (flow is None or flow['purpose'] != 'reset_password' or flow['account_id'] is None
                or flow['subject_key'] != str(flow['account_id']) or flow['target_email_key'] != key
                or flow['current_generation'] != payload['generation'] or flow['submission_version'] != payload['submission_version']
                or not hmac.compare_digest(flow['flow_token_hash'], token_hash(payload['flow_token']))):
            raise RegistrationError('FLOW_INVALID', '找回流程已失效或不匹配，请按原流程重新办理。', 409)
        account = data.account_by_id(db, flow['account_id'])
        if (account is None or account['email_key'] != key or flow['email_version'] != account['email_version']
                or flow['auth_version'] != account['auth_version']):
            raise unavailable()
        challenge, wrong = verify_challenge(db, flow, payload['code'], now)
        if wrong is None:
            data.consume_challenge(db, challenge['id'], now)
            data.issue_grant(db, token_hash(capability), account, challenge)
            result = {'reset_grant': capability, 'email': flow['target_email'],
                      'expires_at': iso(challenge['expires_at']), 'server_now': iso(now)}
    if wrong:
        raise wrong
    return result


def valid_grant(db, digest, now):
    grant = data.grant(db, digest)
    if (grant is None or grant['consumed_at'] is not None or grant['invalidated_at'] is not None
            or now >= grant['expires_at'] or grant['expires_at'] > grant['code_expires_at']
            or grant['purpose'] != 'reset_password' or grant['closed_at'] is not None
            or grant['code_consumed_at'] is None or grant['code_invalidated_at'] is not None
            or grant['generation'] != grant['current_generation']
            or grant['flow_account_id'] != grant['account_id'] or grant['subject_key'] != str(grant['account_id'])):
        raise unavailable()
    account = data.account_by_id(db, grant['account_id'])
    if (account is None or account['email_key'] != grant['target_email_key']
            or account['email_version'] != grant['email_version'] or account['auth_version'] != grant['auth_version']
            or grant['flow_email_version'] != account['email_version'] or grant['flow_auth_version'] != account['auth_version']):
        raise unavailable()
    return grant, account


def finish(payload):
    if (not isinstance(payload, dict) or set(payload) != {'reset_grant', 'password'}
            or not isinstance(payload['reset_grant'], str) or len(payload['reset_grant']) != 43):
        raise unavailable()
    try:
        password = password_value(payload['password'])
    except ValueError as error:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors={'password': str(error)}) from None
    db = get_db()
    digest = token_hash(payload['reset_grant'])
    _, original = valid_grant(db, digest, now_ms())
    # 两次昂贵运算均在写锁外；写锁内只比原始hash/版本，不重复慢哈希。
    if check_password_hash(original['password_hash'], password):
        raise RegistrationError('PASSWORD_UNCHANGED', '新密码不能与当前密码相同，请设置不同的新密码。', 422,
                                {'password': '请使用不同于当前密码的新密码。'})
    replacement = generate_password_hash(password, method='scrypt')
    with transaction(db):
        now = now_ms()
        grant, latest = valid_grant(db, digest, now)
        if (latest['password_hash'] != original['password_hash'] or latest['auth_version'] != original['auth_version']
                or latest['email_version'] != original['email_version']):
            raise unavailable()
        data.consume_grant(db, grant['id'], now)
        data.replace_password(db, latest['id'], replacement)
        data.close_capabilities(db, latest['id'], now)
