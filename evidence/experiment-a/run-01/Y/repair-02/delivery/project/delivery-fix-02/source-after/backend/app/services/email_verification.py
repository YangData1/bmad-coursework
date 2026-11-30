"""邮箱用途共用原语；调用者负责事务及身份变更的原子完成点。"""

from datetime import datetime, timezone
import hashlib
import hmac
import json
import secrets
import sqlite3
import time

from flask import current_app

from ..data import registration as data
from ..data.database import transaction
from .registration_inputs import RegistrationError


def now_ms():
    return time.time_ns() // 1_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def code_mac(flow, generation, code):
    context = json.dumps([flow['id'], flow['purpose'], flow['subject_key'], flow['target_email_key'], generation, code], ensure_ascii=False, separators=(',', ':'))
    return hmac.new(current_app.config['OTP_HMAC_KEY'].encode(), context.encode(), hashlib.sha256).hexdigest()


def prepare_challenge(db, flow, now):
    generation = flow['current_generation']
    previous = data.challenge(db, flow['id'], generation - 1)
    while True:
        code = f'{secrets.randbelow(1_000_000):06d}'
        if previous is None or not hmac.compare_digest(previous['code_mac'], code_mac(flow, generation - 1, code)):
            break
    db.execute("INSERT INTO email_challenges(flow_id,generation,code_mac,created_at,expires_at,send_state) VALUES(?,?,?,?,?,'prepared')",
               (flow['id'], generation, code_mac(flow, generation, code), now, now + 600_000))
    return code


def verify_challenge(db, flow, code, now):
    """错误计数写入后返回错误，由最外层先提交再抛出；不可回滚计数。"""
    challenge = data.challenge(db, flow['id'], flow['current_generation'])
    if (flow['closed_at'] is not None or challenge is None or challenge['consumed_at'] is not None
            or challenge['invalidated_at'] is not None or challenge['failed_attempts'] >= 5
            or now >= challenge['expires_at'] or challenge['send_state'] == 'failed'):
        raise RegistrationError('CODE_UNAVAILABLE', '验证码已失效、已使用或发送明确失败，请按原60秒规则重新获取。', 409, {'code': '当前验证码不可用。'})
    wrong = None
    if not hmac.compare_digest(challenge['code_mac'], code_mac(flow, flow['current_generation'], code)):
        attempts = challenge['failed_attempts'] + 1
        db.execute('UPDATE email_challenges SET failed_attempts=?,invalidated_at=? WHERE id=?',
                   (attempts, now if attempts == 5 else None, challenge['id']))
        wrong = RegistrationError('CODE_INCORRECT', '验证码错误。' if attempts < 5 else '已连续错误5次，验证码失效，请重新获取。',
                                  422, {'code': f'验证码错误，剩余{5-attempts}次。'})
    return challenge, wrong


def update_send_state(db, flow_id, generation, state, now):
    with transaction(db):
        # 只更新这代发送字段，不改代次、作废或消费状态。
        db.execute('UPDATE email_challenges SET send_state=?,send_finished_at=? WHERE flow_id=? AND generation=?',
                   (state, now, flow_id, generation))


def deliver(mail, db, flow, code, callback, *, subject, purpose):
    """必须在准备事务提交后调用；可能提交过的邮件不重试。"""
    if db.in_transaction:
        raise RuntimeError('邮件发送不能持有数据库事务。')
    try:
        state = mail.send(recipient=flow['target_email'], subject=subject,
                          body=f'本次用途：{purpose}。\n验证码：{code}\n验证码自生成起10分钟有效，仅可使用一次。请勿向他人提供。')
        if state not in {'accepted', 'failed', 'unknown'}:
            state = 'unknown'
    except Exception:
        state = 'unknown'
    try:
        callback(db, flow['id'], flow['current_generation'], state)
    except sqlite3.DatabaseError:
        state = 'unknown'
    return state
