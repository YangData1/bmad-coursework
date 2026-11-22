"""注册服务拥有准备、回写和最终消费的各自短事务；网络/哈希在锁外。"""

from datetime import datetime, timezone
import hashlib
import hmac
import json
import secrets
import sqlite3
import time

from flask import current_app
from werkzeug.security import generate_password_hash

from ..data import registration as data
from ..data.database import get_db, transaction
from .registration_inputs import RegistrationError, flow_request, registration_details


def now_ms():
    return time.time_ns() // 1_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def code_mac(flow, generation, code):
    context = json.dumps([flow['id'], flow['purpose'], flow['subject_key'], flow['target_email_key'], generation, code], ensure_ascii=False, separators=(',', ':'))
    return hmac.new(current_app.config['OTP_HMAC_KEY'].encode(), context.encode(), hashlib.sha256).hexdigest()


def reject_duplicate(db, login_key, email_key):
    field = data.duplicate_field(db, login_key, email_key)
    if field:
        message = '该邮箱已经注册' if field == 'email' else '该系统登录名已被使用'
        raise RegistrationError('EMAIL_REGISTERED' if field == 'email' else 'LOGIN_NAME_EXISTS', message, 409, {field: message})


def bound_flow(db, payload, email_key):
    flow = data.flow(db, payload['flow_id'])
    if (flow is None or flow['purpose'] != 'register' or flow['subject_key'] != email_key
            or flow['target_email_key'] != email_key
            or flow['current_generation'] != payload['generation']
            or flow['submission_version'] != payload['submission_version']
            or not hmac.compare_digest(flow['flow_token_hash'], token_hash(payload['flow_token']))):
        raise RegistrationError('FLOW_INVALID', '注册流程已失效或不匹配，请重新填写并获取验证码。', 409)
    return flow


def send_callback(db, flow_id, generation, state):
    with transaction(db):
        db.execute('UPDATE email_challenges SET send_state=?,send_finished_at=? WHERE flow_id=? AND generation=?', (state, now_ms(), flow_id, generation))


def begin(payload):
    login, login_key, address, email_key, password = registration_details(payload)
    db = get_db()
    reject_duplicate(db, login_key, email_key)
    mail = current_app.extensions['mail']
    if getattr(mail, 'configured', True) is False:
        raise RegistrationError('MAIL_NOT_CONFIGURED', '邮件依赖未配置，请联系本机负责人配置后重试。', 503)
    password_hash = generate_password_hash(password, method='scrypt')
    capability = secrets.token_urlsafe(32)
    with transaction(db):
        now = now_ms()
        reject_duplicate(db, login_key, email_key)
        previous = data.scope(db, email_key)
        if previous and now < previous['resend_at']:
            raise RegistrationError('RESEND_TOO_EARLY', '尚未到60秒，请等待后重新获取；原验证码未改变。', 409, data={'resend_at': iso(previous['resend_at']), 'server_now': iso(now)})
        generation = previous['current_generation'] + 1 if previous else 1
        if previous:
            flow_id = previous['id']
            db.execute('UPDATE email_challenges SET invalidated_at=COALESCE(invalidated_at,?) WHERE flow_id=? AND consumed_at IS NULL', (now, flow_id))
            db.execute('UPDATE email_flows SET current_generation=?,submission_version=?,flow_token_hash=?,resend_at=?,target_email=?,draft_login_name=?,draft_login_key=?,draft_password_hash=?,closed_at=NULL WHERE id=?', (generation, generation, token_hash(capability), now+60_000, address, login, login_key, password_hash, flow_id))
        else:
            flow_id = db.execute("INSERT INTO email_flows(purpose,subject_key,target_email,target_email_key,current_generation,submission_version,flow_token_hash,resend_at,created_at,draft_login_name,draft_login_key,draft_password_hash) VALUES('register',?,?,?,?,?,?,?,?,?,?,?)", (email_key,address,email_key,generation,generation,token_hash(capability),now+60_000,now,login,login_key,password_hash)).lastrowid
        flow = data.flow(db, flow_id)
        previous_challenge = data.challenge(db, flow_id, generation-1) if previous else None
        while True:
            code = f'{secrets.randbelow(1_000_000):06d}'
            if previous_challenge is None or not hmac.compare_digest(previous_challenge['code_mac'], code_mac(flow, generation-1, code)):
                break
        db.execute("INSERT INTO email_challenges(flow_id,generation,code_mac,created_at,expires_at,send_state) VALUES(?,?,?,?,?,'prepared')", (flow_id,generation,code_mac(flow,generation,code),now,now+600_000))
    try:
        state = mail.send(recipient=address, subject='系统账号注册验证码', body=f'本次用途：注册本人系统账号。\n验证码：{code}\n验证码自生成起10分钟有效，仅可使用一次。请勿向他人提供。')
        if state not in {'accepted', 'failed', 'unknown'}:
            state = 'unknown'
    except Exception:
        state = 'unknown'
    try:
        send_callback(db, flow_id, generation, state)
    except sqlite3.DatabaseError:
        state = 'unknown'
    return {
        'flow_id': flow_id, 'flow_token': capability, 'generation': generation,
        'submission_version': generation, 'email': address, 'send_state': state,
        'server_now': iso(now_ms()), 'expires_at': iso(now+600_000), 'resend_at': iso(now+60_000),
    }


def finish(payload):
    email_key = flow_request(payload, with_code=True)
    db = get_db()
    wrong = None
    with transaction(db):
        now = now_ms()
        flow = bound_flow(db, payload, email_key)
        challenge = data.challenge(db, flow['id'], flow['current_generation'])
        if (flow['closed_at'] is not None or challenge is None or challenge['consumed_at'] is not None
                or challenge['invalidated_at'] is not None or challenge['failed_attempts'] >= 5
                or now >= challenge['expires_at'] or challenge['send_state'] == 'failed'):
            raise RegistrationError('CODE_UNAVAILABLE', '验证码已失效、已使用或发送明确失败，请按原60秒规则重新获取。', 409, {'code': '当前验证码不可用。'})
        if not hmac.compare_digest(challenge['code_mac'], code_mac(flow, flow['current_generation'], payload['code'])):
            attempts = challenge['failed_attempts'] + 1
            db.execute('UPDATE email_challenges SET failed_attempts=?,invalidated_at=? WHERE id=?', (attempts, now if attempts == 5 else None, challenge['id']))
            wrong = RegistrationError('CODE_INCORRECT', '验证码错误。' if attempts < 5 else '已连续错误5次，验证码失效，请重新获取。', 422, {'code': f'验证码错误，剩余{5-attempts}次。'})
        else:
            reject_duplicate(db, flow['draft_login_key'], flow['target_email_key'])
            account_id = data.create_account(db, flow, now)
            db.execute('UPDATE email_challenges SET consumed_at=? WHERE id=?', (now, challenge['id']))
            db.execute('UPDATE email_flows SET closed_at=?,account_id=? WHERE id=?', (now, account_id, flow['id']))
    if wrong:
        raise wrong
    return {'registered': True, 'login_name': flow['draft_login_name']}


def result(payload):
    email_key = flow_request(payload)
    db = get_db()
    with transaction(db, write=False):
        flow = bound_flow(db, payload, email_key)
        return {'registered': flow['closed_at'] is not None, 'login_name': flow['draft_login_name']}
