"""首次引导、日常任免和唯一职责交接；最外层唯一事务负责人。"""

import sqlite3

from ..data import administration as data, auth, membership
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration_inputs import RegistrationError
from .registration import now_ms
from .registration_inputs import login_name
from .runtime import require_head


class BootstrapError(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def candidate(db, mode, login):
    if mode != 'bootstrap':
        raise BootstrapError('BOOTSTRAP_REQUIRED', '首次引导只能在显式 bootstrap 模式执行。')
    if data.has_head(db):
        raise BootstrapError('HEAD_EXISTS', '已有主管理员归属，拒绝覆盖；更换须走后续正式交接。')
    try:
        _, key = login_name(login)
    except ValueError as error:
        raise BootstrapError('INVALID_LOGIN', str(error)) from None
    account = auth.by_identifier(db, 'login_key', key)
    if account is None:
        raise BootstrapError('ACCOUNT_NOT_FOUND', '指定系统登录名不存在；请由本人完成原注册流程。')
    if not data.verified_email(db, account):
        raise BootstrapError('EMAIL_NOT_VERIFIED', '缺少与当前邮箱绑定的成功注册验证记录，拒绝初始化。')
    application = membership.application(db, account['id'])
    if application is None:
        raise BootstrapError('APPLICATION_REQUIRED', '指定账号尚未本人申请；请先登录并提交成员资格申请。')
    if application['status'] != 'pending' or account['management_role'] != 'member':
        raise BootstrapError('APPLICATION_STATE_CONFLICT', '需核对当前待审核申请和原普通账号状态。')
    return account, application


def preview(db, mode, login):
    with transaction(db, write=False):
        account, application = candidate(db, mode, login)
        return dict(account_id=account['id'], login_name=account['login_name'],
                    application_version=application['version'],
                    platform_account=application['proposed_platform_account'],
                    research_group=application['proposed_research_group'])


def initialize(db, mode, login, *, application_version, platform_account, research_group, verification_source):
    for value in (platform_account, research_group, verification_source):
        if not isinstance(value, str) or not value.strip():
            raise BootstrapError('VERIFICATION_REQUIRED', '平台账号、课题组及脱敏核对来源均须完整填写。')
    platform, group, source = (v.strip() for v in (platform_account, research_group, verification_source))
    if type(application_version) is not int or application_version < 1:
        raise BootstrapError('APPLICATION_VERSION_REQUIRED', '请核对当前申请版本。')
    try:
        with transaction(db):
            # 取写锁后重验全部前置，不能沿用命令预览或等待之前的状态。
            account, application = candidate(db, mode, login)
            if application['version'] != application_version:
                raise BootstrapError('APPLICATION_VERSION_CONFLICT', '申请已变化；请重新核对，不自动覆盖。')
            if (platform != application['proposed_platform_account'] or group != application['proposed_research_group']):
                raise BootstrapError('VERIFICATION_MISMATCH', '核对资料与当前本人申请不一致，拒绝初始化；请先核对实际申请与依据。')
            if membership.occupied(db, platform, account['id']):
                raise BootstrapError('PLATFORM_ACCOUNT_LINKED', '平台关联冲突；请通过现实渠道核对，不覆盖其他账号。')
            now = now_ms()
            data.save_profile(db, account['id'], platform, group, now)
            data.activate(db, account['id'])
            data.approve(db, account['id'], now)
            data.establish(db, account['id'])
            require_head(db)
            result = dict(account_id=account['id'], verification_source=source)
        return result
    except sqlite3.IntegrityError:
        raise BootstrapError('INITIALIZATION_CONFLICT', '初始化约束冲突，所有相关修改已回滚；请重新核对。') from None


def target_snapshot(db, account_id):
    account = auth.by_id(db, account_id)
    if account is None:
        raise RegistrationError('MEMBER_NOT_FOUND', '未找到该系统账号，请重新选择。', 404)
    profile = data.profile(db, account_id)
    return {key: account[key] for key in ('login_name', 'membership_status', 'management_role', 'revocation_seq', 'demotion_seq')} | {
        'account_id': account_id, 'role': 'head' if auth.head_id(db) == account_id else account['management_role'],
        'verified_profile': dict(profile) if profile else None,
    }


def read(account_id=None, *, has_query=False):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'head')
        if has_query:
            raise RegistrationError('VALIDATION_ERROR', '角色管理读取不接受额外查询字段。')
        head = data.head_snapshot(db)
        if account_id is not None:
            return {'target': target_snapshot(db, account_id), 'head': head}
        return {'members': [target_snapshot(db, row['id']) for row in data.members(db)], 'head': head}


def appoint(account_id, payload, *, has_query=False):
    return change_role(account_id, payload, has_query=has_query, demoting=False)


def demote(account_id, payload, *, has_query=False):
    return change_role(account_id, payload, has_query=has_query, demoting=True)


def change_role(account_id, payload, *, has_query=False, demoting):
    db = get_db()
    try:
        with transaction(db):
            require_scope(db, 'head')
            fields = {'expected_head_version', 'expected_revocation_seq', 'expected_demotion_seq',
                      'expected_membership_status', 'expected_management_role'}
            if not isinstance(payload, dict) or set(payload) != fields or has_query:
                raise RegistrationError('VALIDATION_ERROR', '任免只接受当前目标资格、角色、撤销/降级序号及主管理员归属版本。')
            for key, minimum in [('expected_head_version', 1), ('expected_revocation_seq', 0), ('expected_demotion_seq', 0)]:
                if type(payload[key]) is not int or payload[key] < minimum:
                    raise RegistrationError('VALIDATION_ERROR', '请核对完整有效的目标快照和主管理员归属版本。')
            expected_role = 'admin' if demoting else 'member'
            if payload['expected_membership_status'] != 'active' or payload['expected_management_role'] != expected_role:
                raise RegistrationError('TARGET_STATE_CONFLICT', '目标不适用本次角色调整，请重新核对当前资格和角色。', 409)
            head = data.head_snapshot(db)
            target = target_snapshot(db, account_id)
            if head['version'] != payload['expected_head_version']:
                raise RegistrationError('HEAD_VERSION_CONFLICT', '主管理员归属已变化，请刷新核对并重新确认。', 409)
            if (target['membership_status'] != 'active' or target['management_role'] != expected_role
                    or target['role'] == 'head' or target['revocation_seq'] != payload['expected_revocation_seq']
                    or target['demotion_seq'] != payload['expected_demotion_seq']):
                raise RegistrationError('TARGET_STATE_CONFLICT', '目标资格、角色或状态快照已变化，请刷新核对并重新确认；本次未保存角色调整。', 409)
            (data.demote if demoting else data.appoint)(db, account_id)
            return {'target': target_snapshot(db, account_id), 'head': head}
    except sqlite3.IntegrityError:
        raise RegistrationError('DEMOTION_CONFLICT' if demoting else 'APPOINTMENT_CONFLICT',
                                '角色调整未保存，相关修改已回滚，请核对目标当前状态。', 409) from None


def transfer(payload, *, has_query=False):
    db = get_db()
    try:
        with transaction(db):
            actor = require_scope(db, 'head')
            fields = {'account_id', 'expected_head_version', 'expected_revocation_seq', 'expected_demotion_seq',
                      'expected_membership_status', 'expected_management_role'}
            if not isinstance(payload, dict) or set(payload) != fields or has_query:
                raise RegistrationError('VALIDATION_ERROR', '交接只接受原目标账号、当前资格/角色/撤销及降级序号与主管理员归属版本。')
            for key, minimum in [('account_id', 1), ('expected_head_version', 1),
                                 ('expected_revocation_seq', 0), ('expected_demotion_seq', 0)]:
                if type(payload[key]) is not int or payload[key] < minimum:
                    raise RegistrationError('VALIDATION_ERROR', '请核对完整有效的原目标和交接快照。')
            head = data.head_snapshot(db)
            if head['version'] != payload['expected_head_version']:
                raise RegistrationError('HEAD_VERSION_CONFLICT', '主管理员归属已变化，请刷新核对并重新确认交接。', 409)
            target = target_snapshot(db, payload['account_id'])
            if (payload['expected_membership_status'] != 'active' or payload['expected_management_role'] != 'admin'
                    or target['account_id'] == actor['id'] or target['membership_status'] != 'active'
                    or target['management_role'] != 'admin' or target['role'] == 'head'
                    or target['revocation_seq'] != payload['expected_revocation_seq']
                    or target['demotion_seq'] != payload['expected_demotion_seq']):
                raise RegistrationError('TARGET_STATE_CONFLICT', '只能向另一现有有效管理员交接；目标状态快照已变化或不适用，请刷新核对并重新确认。', 409)
            data.transfer_head(db, target['account_id'])
            result = {'previous_head': target_snapshot(db, actor['id']),
                      'target': target_snapshot(db, target['account_id']), 'head': data.head_snapshot(db)}
        return result
    except sqlite3.IntegrityError:
        raise RegistrationError('HEAD_TRANSFER_CONFLICT', '交接未保存，归属修改已回滚，请核对当前状态。', 409) from None
