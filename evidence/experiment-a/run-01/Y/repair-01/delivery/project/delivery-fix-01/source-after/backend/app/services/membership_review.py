"""管理员审核：同一事务核权限、目标及版本，并共同保存三个对象。"""

import sqlite3

from ..data import auth as accounts, membership, membership_review as data
from ..data.database import get_db, transaction
from .auth import require_scope
from .membership import snapshot
from .registration import iso, now_ms
from .registration_inputs import RegistrationError


def target_snapshot(db, account_id):
    account = accounts.by_id(db, account_id)
    if account is None or membership.application(db, account_id) is None:
        raise RegistrationError('APPLICATION_NOT_FOUND', '未找到该账号的当前申请，请重新选择。', 404)
    result = snapshot(db, account)
    profile = data.profile(db, account_id)
    result['verified_profile'] = None if profile is None else {
        'platform_account': profile['platform_account'], 'research_group': profile['research_group'],
        'version': profile['version'], 'verified_by': profile['verified_by'], 'verified_at': iso(profile['verified_at']),
    }
    return result


def listing():
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        return {'applications': [{
            'account_id': row['account_id'], 'login_name': row['login_name'],
            'platform_account': row['proposed_platform_account'], 'research_group': row['proposed_research_group'],
            'status': row['status'], 'version': row['version'], 'submitted_at': iso(row['submitted_at']),
        } for row in data.pending(db)]}


def read(account_id):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        return target_snapshot(db, account_id)


def details(payload):
    if not isinstance(payload, dict) or set(payload) != {'expected_version', 'decision', 'reason'}:
        raise RegistrationError('VALIDATION_ERROR', '审核只接受当前申请版本、处理结果及未通过原因。')
    fields = {}
    if type(payload['expected_version']) is not int or payload['expected_version'] < 1:
        fields['expected_version'] = '请核对最新申请后再审核。'
    if payload['decision'] not in ('approved', 'rejected'):
        fields['decision'] = '请选择通过或未通过。'
    reason = payload['reason']
    if not isinstance(reason, str) or (payload['decision'] == 'rejected' and not reason.strip()):
        fields['reason'] = '未通过时请填写原因，不能全为空白。'
    if fields:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors=fields)
    return payload['expected_version'], payload['decision'], reason.strip() if payload['decision'] == 'rejected' else None


def review(account_id, payload):
    db = get_db()
    try:
        with transaction(db):
            actor = require_scope(db, 'management')
            version, decision, reason = details(payload)
            account = accounts.by_id(db, account_id)
            application = membership.application(db, account_id)
            if account is None or application is None:
                raise RegistrationError('APPLICATION_NOT_FOUND', '未找到该账号的当前申请，请重新选择。', 404)
            if application['version'] != version:
                raise RegistrationError('APPLICATION_VERSION_CONFLICT', '本次审核未保存；申请已变化，请核对最新内容后重新决定。', 409)
            if (application['status'] != 'pending' or account['membership_status'] == 'active'
                    or account['management_role'] != 'member'):
                raise RegistrationError('APPLICATION_STATE_CONFLICT', '本次审核未保存；当前已不是可审核的待处理申请，请核对最新状态。', 409)
            now = now_ms()
            if decision == 'approved':
                platform = application['proposed_platform_account']
                if membership.occupied(db, platform, account_id):
                    raise RegistrationError('PLATFORM_ACCOUNT_LINKED', '该平台账号已有关联；本次审核未保存，请通过现实已有渠道核对。', 409)
                data.verify_profile(db, account_id, platform, application['proposed_research_group'], actor['id'], now)
                data.activate_member(db, account_id)
            data.decide(db, account_id, decision, reason, actor['id'], now)
            return target_snapshot(db, account_id)
    except sqlite3.IntegrityError:
        # 唯一/FK/保护约束兜底；不把数据库或占用者细节返给调用者。
        raise RegistrationError('REVIEW_CONFLICT', '本次审核未保存，相关修改已回滚；请核对当前申请和关联后再处理。', 409) from None
