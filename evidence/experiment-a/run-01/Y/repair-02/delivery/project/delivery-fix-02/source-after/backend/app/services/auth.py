"""登录、当前身份和授权的共用入口；没有资格/角色变更能力。"""

from flask import current_app, session
from werkzeug.security import check_password_hash

from ..config import ConfigurationError
from ..data import auth as data
from ..data.database import get_db, transaction
from .registration_inputs import RegistrationError, login_details
from .runtime import require_head


def current_account(db):
    account_id, version = session.get('account_id'), session.get('auth_version')
    if type(account_id) is not int or type(version) is not int:
        raise RegistrationError('LOGIN_REQUIRED', '请先登录本人系统账号。', 401)
    account = data.by_id(db, account_id)
    if account is None:
        raise RegistrationError('LOGIN_REQUIRED', '登录已失效，请重新登录。', 401)
    if account['auth_version'] != version:
        raise RegistrationError('SESSION_RESET', '密码已重置，原登录已失效，请使用新密码重新登录。', 401)
    return account


def identity(db, account):
    if current_app.config['APP_MODE'] in {'development', 'demo'}:
        try:
            require_head(db)
        except ConfigurationError:
            raise RegistrationError('HEAD_INVALID', '主管理员归属无效，服务已拒绝本次操作；请停止服务并核对。', 503) from None
    head = data.head_id(db)
    role = 'head' if head == account['id'] else account['management_role']
    shared = current_app.config['APP_MODE'] != 'bootstrap' and account['membership_status'] == 'active'
    return {
        'account': {key: account[key] for key in ('login_name', 'email', 'email_version', 'membership_status', 'management_role')}
                   | {'account_id': account['id'], 'role': role},
        'permissions': {'own_account': True, 'shared': shared,
                        'management': shared and role in {'admin', 'head'}, 'head': shared and role == 'head'},
    }


def require_scope(db, scope):
    """未来业务在自己的同一事务中复用；隐藏导航不能代替本检查。"""
    account = current_account(db)
    if not identity(db, account)['permissions'].get(scope, False):
        raise RegistrationError('FORBIDDEN', '当前无权执行此操作。', 403)
    return account


def context():
    db = get_db()
    with transaction(db, write=False):
        account = current_account(db)
        result = identity(db, account)
        if account['membership_status'] == 'revoked' and account['revocation_seq'] > session.get('seen_revocation_seq', 0):
            result['identity_notice'] = 'membership_revoked'
        elif account['membership_status'] == 'active' and account['management_role'] == 'member' and account['demotion_seq'] > session.get('seen_demotion_seq', 0):
            result['identity_notice'] = 'management_demoted'
        return result


def acknowledge_notice(payload):
    db = get_db()
    with transaction(db, write=False):
        account = current_account(db)
        if payload != {}:
            raise RegistrationError('VALIDATION_ERROR', '身份提醒确认不接受权限或账号字段。')
        session.update(seen_revocation_seq=account['revocation_seq'], seen_demotion_seq=account['demotion_seq'])
        return identity(db, account)


def login(payload):
    (column, key), password = login_details(payload)
    db = get_db()
    # 此查询不持事务；慢哈希验证期间不占SQLite写锁。
    original = data.by_identifier(db, column, key)
    if original is None or not check_password_hash(original['password_hash'], password):
        raise RegistrationError('INVALID_CREDENTIALS', '邮箱或系统登录名与密码不匹配。', 401)
    with transaction(db):
        latest = data.by_id(db, original['id'])
        if (latest is None or latest['password_hash'] != original['password_hash']
                or latest['auth_version'] != original['auth_version']):
            raise RegistrationError('LOGIN_CHANGED', '验证期间账号凭据已变化，请使用当前密码重新登录。', 409)
        result = identity(db, latest)
        session.clear()
        session.update(account_id=latest['id'], auth_version=latest['auth_version'],
                       seen_revocation_seq=latest['revocation_seq'], seen_demotion_seq=latest['demotion_seq'])
    return result


def logout():
    # 幂等清理当前浏览器；不改变auth_version或其他设备会话。
    session.clear()
