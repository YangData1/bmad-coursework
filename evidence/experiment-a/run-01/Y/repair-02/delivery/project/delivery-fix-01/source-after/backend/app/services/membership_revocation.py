"""当前普通成员撤销；最外层唯一事务负责人。"""

import sqlite3

from ..data import auth as accounts, membership_revocation as data
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration_inputs import RegistrationError


def target_snapshot(db, account_id):
    account = accounts.by_id(db, account_id)
    if account is None:
        raise RegistrationError('MEMBER_NOT_FOUND', '未找到该系统账号，请重新选择。', 404)
    profile = data.profile(db, account_id)
    return {
        'account_id': account['id'], 'login_name': account['login_name'], 'email': account['email'],
        'membership_status': account['membership_status'],
        'role': 'head' if accounts.head_id(db) == account_id else account['management_role'],
        'verified_profile': dict(profile) if profile is not None else None,
    }


def listing():
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        return {'members': [target_snapshot(db, row['id']) for row in data.members(db)]}


def read(account_id):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        return target_snapshot(db, account_id)


def revoke(account_id, payload, *, has_query=False):
    db = get_db()
    try:
        with transaction(db):
            require_scope(db, 'management')
            if payload != {} or not isinstance(payload, dict) or has_query:
                raise RegistrationError('VALIDATION_ERROR', '撤销只接受所选账号；不接受资格、角色、原因或额外字段。')
            account = accounts.by_id(db, account_id)
            if account is None:
                raise RegistrationError('MEMBER_NOT_FOUND', '未找到该系统账号，请重新选择。', 404)
            if account['management_role'] != 'member' or accounts.head_id(db) == account_id:
                raise RegistrationError('MANAGEMENT_TARGET_PROTECTED', '管理人员须先按角色规则处理，不能直接撤销成员资格。', 403)
            if account['membership_status'] == 'revoked':
                return target_snapshot(db, account_id), False
            if account['membership_status'] != 'active':
                raise RegistrationError('MEMBERSHIP_STATE_CONFLICT', '当前不是可撤销的有效普通成员，请核对最新资格。', 409)
            data.revoke(db, account_id)
            return target_snapshot(db, account_id), True
    except sqlite3.IntegrityError:
        raise RegistrationError('REVOCATION_CONFLICT', '本次撤销未保存，相关修改已回滚；请核对目标当前资格。', 409) from None
