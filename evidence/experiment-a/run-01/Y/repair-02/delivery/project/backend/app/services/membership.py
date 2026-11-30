"""申请保存是唯一写事务负责人；资格与已核对资料由后续核对流程维护。"""

from ..data import membership as data
from ..data.database import get_db, transaction
from .auth import current_account, identity
from .registration import iso, now_ms
from .registration_inputs import RegistrationError


def details(payload):
    if not isinstance(payload, dict) or set(payload) != {'platform_account', 'research_group', 'expected_version'}:
        raise RegistrationError('VALIDATION_ERROR', '申请字段无效；不能提交他人ID、邮箱、资格或审核结果。')
    fields = {}
    for key, label in [('platform_account', '平台账号'), ('research_group', '课题组')]:
        if not isinstance(payload[key], str) or not payload[key].strip():
            fields[key] = f'请填写{label}，不能全为空白。'
    version = payload['expected_version']
    if version is not None and (type(version) is not int or version < 1):
        fields['expected_version'] = '请重新读取当前申请后再提交。'
    if fields:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors=fields)
    return payload['platform_account'].strip(), payload['research_group'].strip(), version


def snapshot(db, account):
    row = data.application(db, account['id'])
    result = identity(db, account)
    result['application'] = None if row is None else {
        'platform_account': row['proposed_platform_account'], 'research_group': row['proposed_research_group'],
        'status': row['status'], 'reason': row['reason'], 'version': row['version'],
        'submitted_at': iso(row['submitted_at']),
        'reviewed_at': iso(row['reviewed_at']) if row['reviewed_at'] is not None else None,
    }
    return result


def read():
    db = get_db()
    with transaction(db, write=False):
        return snapshot(db, current_account(db))


def submit(payload):
    db = get_db()
    with transaction(db):
        # 取锁后先核对当前本人；请求体或排队前的资格不能决定授权。
        account = current_account(db)
        if account['membership_status'] == 'active':
            raise RegistrationError('MEMBERSHIP_ACTIVE', '当前成员资格有效；资料变更请联系管理员核对。', 403)
        platform, group, version = details(payload)
        previous = data.application(db, account['id'])
        if previous and previous['status'] == 'pending':
            raise RegistrationError('APPLICATION_PENDING', '当前申请已待审核，请先查看，不能覆盖重提。', 409)
        if version != (previous['version'] if previous else None):
            raise RegistrationError('APPLICATION_VERSION_CONFLICT', '本次修改未保存；请核对最新申请后手动修改。', 409)
        if previous and previous['status'] != 'rejected' and account['membership_status'] != 'revoked':
            raise RegistrationError('APPLICATION_STATE_CONFLICT', '当前状态不允许重新申请，请先核对当前结果。', 409)
        if data.occupied(db, platform, account['id']):
            message = '该平台账号已有关联，请通过现实已有渠道联系管理员核对。'
            raise RegistrationError('PLATFORM_ACCOUNT_LINKED', message, 409, {'platform_account': message})
        data.save(db, account['id'], platform, group, previous, now_ms())
        return snapshot(db, account)
