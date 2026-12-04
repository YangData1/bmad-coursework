"""登录、当前身份和授权的共用入口；没有资格/角色变更能力。"""

from flask import current_app, session
from werkzeug.security import check_password_hash
from itsdangerous import BadSignature, URLSafeSerializer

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
        return notice_context(db, account)


def notice_signer():
    return URLSafeSerializer(current_app.secret_key, salt='identity-notice-snapshot')


def notice_context(db, account):
    result = identity(db, account)
    kind, field = None, None
    if account['membership_status'] == 'revoked' and account['revocation_seq'] > session.get('seen_revocation_seq', 0):
        kind, field = 'membership_revoked', 'revocation_seq'
    elif account['membership_status'] == 'active' and account['management_role'] == 'member' and account['demotion_seq'] > session.get('seen_demotion_seq', 0):
        kind, field = 'management_demoted', 'demotion_seq'
    if kind:
        result['identity_notice'] = kind
        # 签名只绑定已有计数与本人登录，不增加数据库字段或权限版本。
        result['identity_notice_snapshot'] = notice_signer().dumps(dict(
            account_id=account['id'], auth_version=account['auth_version'], kind=kind, seq=account[field]))
    return result


def acknowledge_notice(payload):
    db = get_db()
    with transaction(db, write=False):
        account = current_account(db)
        if not isinstance(payload, dict) or set(payload) != {'notice_snapshot'} or not isinstance(payload['notice_snapshot'], str):
            raise RegistrationError('VALIDATION_ERROR', '请提交实际展示的身份提醒快照，不接受权限或账号字段。')
        try:
            snapshot = notice_signer().loads(payload['notice_snapshot'])
        except BadSignature:
            raise RegistrationError('VALIDATION_ERROR', '身份提醒快照无效，请重新核实当前身份。') from None
        if (not isinstance(snapshot, dict) or set(snapshot) != {'account_id', 'auth_version', 'kind', 'seq'}
                or snapshot['account_id'] != account['id'] or snapshot['auth_version'] != account['auth_version']
                or snapshot['kind'] not in {'membership_revoked', 'management_demoted'}
                or type(snapshot['seq']) is not int or snapshot['seq'] < 1):
            raise RegistrationError('VALIDATION_ERROR', '身份提醒快照不属于当前本人登录，请重新核实。')
        field = 'revocation_seq' if snapshot['kind'] == 'membership_revoked' else 'demotion_seq'
        if snapshot['seq'] > account[field]:
            raise RegistrationError('VALIDATION_ERROR', '身份提醒快照不适用，请重新核实。')
        session['seen_' + field] = max(session.get('seen_' + field, 0), snapshot['seq'])
        return notice_context(db, account)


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
