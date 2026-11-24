"""本人验证新邮箱；身份/邮箱版本/唯一性及一次消费在同一短事务。"""

import hmac
import secrets

from flask import current_app

from ..data import email_change as data, registration as verification_data
from ..data.database import get_db, transaction
from .auth import require_scope, identity, current_account
from .email_verification import (now_ms, iso, token_hash, prepare_challenge, verify_challenge,
                                 update_send_state, deliver)
from .registration_inputs import RegistrationError, email_address, flow_request


def reject_target(db, account, email_key):
    owner = data.email_owner(db, email_key)
    if owner:
        same = owner['id'] == account['id']
        message = '该地址已是本人当前邮箱，无需更换。' if same else '该邮箱已经注册，请使用另一个本人可收信地址。'
        raise RegistrationError('EMAIL_UNCHANGED' if same else 'EMAIL_REGISTERED', message, 409, {'email': message})


def send_callback(db, flow_id, generation, state):
    update_send_state(db, flow_id, generation, state, now_ms())


def begin(payload):
    db = get_db()
    account = require_scope(db, 'own_account')
    if not isinstance(payload, dict) or set(payload) != {'email'}:
        raise RegistrationError('VALIDATION_ERROR', '换邮箱仅接受新邮箱字段。')
    try:
        address, key = email_address(payload['email'])
    except ValueError as error:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors={'email': str(error)}) from None
    reject_target(db, account, key)
    mail = current_app.extensions['mail']
    if getattr(mail, 'configured', True) is False:
        raise RegistrationError('MAIL_NOT_CONFIGURED', '邮件依赖未配置，请联系本机负责人配置后重试。', 503)
    capability = secrets.token_urlsafe(32)
    with transaction(db):
        account = require_scope(db, 'own_account')
        now = now_ms()
        reject_target(db, account, key)
        previous = data.scope(db, account['id'], key)
        if previous and now < previous['resend_at']:
            raise RegistrationError('RESEND_TOO_EARLY', '尚未到60秒，请等待后重新获取；原验证码未改变。', 409,
                                    data={'resend_at': iso(previous['resend_at']), 'server_now': iso(now)})
        flow = data.prepare_flow(db, account, address, key, token_hash(capability), previous, now)
        code = prepare_challenge(db, flow, now)
    state = deliver(mail, db, flow, code, send_callback, subject='更换本人邮箱验证码', purpose='更换本人联系与登录邮箱')
    return {'flow_id': flow['id'], 'flow_token': capability, 'generation': flow['current_generation'],
            'submission_version': flow['submission_version'], 'email': address, 'email_version': flow['email_version'],
            'account_id': account['id'], 'send_state': state, 'server_now': iso(now_ms()),
            'expires_at': iso(now + 600_000), 'resend_at': iso(now + 60_000)}


def finish(payload):
    db = get_db()
    require_scope(db, 'own_account')
    key = flow_request(payload, with_code=True, label='换邮箱')
    wrong = None
    with transaction(db):
        account = require_scope(db, 'own_account')
        now = now_ms()
        flow = verification_data.flow(db, payload['flow_id'])
        if (flow is None or flow['purpose'] != 'change_email' or flow['account_id'] != account['id']
                or flow['subject_key'] != str(account['id']) or flow['target_email_key'] != key
                or flow['current_generation'] != payload['generation'] or flow['submission_version'] != payload['submission_version']
                or not hmac.compare_digest(flow['flow_token_hash'], token_hash(payload['flow_token']))):
            raise RegistrationError('FLOW_INVALID', '换邮箱流程已失效或不匹配，请核对当前邮箱后重新获取。', 409)
        if flow['email_version'] != account['email_version'] or flow['auth_version'] != account['auth_version']:
            raise RegistrationError('EMAIL_VERSION_CONFLICT', '当前邮箱或登录凭据已变化，请先核对当前账号后重新办理。', 409)
        challenge, wrong = verify_challenge(db, flow, payload['code'], now)
        if wrong is None:
            reject_target(db, account, key)
            data.replace_email(db, account['id'], flow)
            data.consume(db, challenge['id'], now)
            data.close_old_capabilities(db, account['id'], account['email_version'], now)
            result = identity(db, current_account(db))
    if wrong:
        raise wrong
    return result
