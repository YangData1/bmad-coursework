"""关联核对保存：当前管理授权、资料版本和平台唯一在同一短事务核验。"""

import sqlite3

from ..data import auth as accounts, member_profile as data, membership
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration import iso, now_ms
from .registration_inputs import RegistrationError


def snapshot(db, account_id):
    account = accounts.by_id(db, account_id)
    row = data.profile(db, account_id)
    if account is None or row is None:
        raise RegistrationError('PROFILE_NOT_FOUND', '未找到该账号的已核对资料，请重新选择。', 404)
    return {
        'account_id': account_id, 'login_name': account['login_name'], 'email': account['email'],
        'membership_status': account['membership_status'],
        'role': 'head' if accounts.head_id(db) == account_id else account['management_role'],
        'verified_profile': {key: row[key] for key in (
            'platform_account', 'research_group', 'version', 'verified_by',
        )} | {'verified_at': iso(row['verified_at'])},
    }


def no_query(has_query):
    if has_query:
        raise RegistrationError('VALIDATION_ERROR', '资料维护接口不接受额外查询字段。')


def listing(*, has_query=False):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        no_query(has_query)
        return {'members': [snapshot(db, row['account_id']) for row in data.targets(db)]}


def read(account_id, *, has_query=False):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        no_query(has_query)
        return snapshot(db, account_id)


def details(payload):
    if not isinstance(payload, dict) or set(payload) != {'platform_account', 'research_group', 'expected_version'}:
        raise RegistrationError('VALIDATION_ERROR', '仅接受平台账号、课题组及当前资料版本；不能修改资格、角色或账号信息。')
    fields = {}
    for field, label in [('platform_account', '平台账号'), ('research_group', '课题组')]:
        if not isinstance(payload[field], str) or not payload[field].strip():
            fields[field] = f'请填写{label}，不能全为空白。'
    version = payload['expected_version']
    if type(version) is not int or version < 1:
        fields['expected_version'] = '请核对最新已保存资料后再修改。'
    if fields:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors=fields)
    return payload['platform_account'].strip(), payload['research_group'].strip(), version


def save(account_id, payload, *, has_query=False):
    db = get_db()
    try:
        with transaction(db):
            actor = require_scope(db, 'management')
            no_query(has_query)
            platform, group, version = details(payload)
            current = data.profile(db, account_id)
            if current is None:
                raise RegistrationError('PROFILE_NOT_FOUND', '未找到该账号的已核对资料，请重新选择。', 404)
            if current['version'] != version:
                raise RegistrationError('PROFILE_VERSION_CONFLICT', '本次修改未保存；资料已变化，请核对最新内容后手动修改。', 409)
            if membership.occupied(db, platform, account_id):
                message = '该平台账号已有关联；本次修改未保存，请通过现实已有渠道核对。'
                raise RegistrationError('PLATFORM_ACCOUNT_LINKED', message, 409, {'platform_account': message})
            if data.update(db, account_id, platform, group, version, actor['id'], now_ms()) != 1:
                raise RegistrationError('PROFILE_VERSION_CONFLICT', '本次修改未保存；请核对最新资料后手动修改。', 409)
            return snapshot(db, account_id)
    except sqlite3.IntegrityError:
        raise RegistrationError('PROFILE_CONFLICT', '本次修改未保存，相关资料已回滚；请核对当前平台关联。', 409) from None
