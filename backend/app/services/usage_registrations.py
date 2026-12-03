"""本人使用登记：锁内复核，最外层唯一事务，按原ID终结。"""

from datetime import datetime, timezone
import re
import sqlite3

from ..data import usage_registrations as data, servers as server_data
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration import iso, now_ms
from .registration_inputs import RegistrationError
from .servers import serialize as serialize_server


def serialize(row):
    if row is None:
        return None
    result = {key: row[key] for key in ('id', 'account_id', 'server_id', 'estimate_kind', 'change_note',
                                       'version', 'end_kind', 'end_reason', 'ended_by')}
    return result | {key: iso(row[key]) if row[key] is not None else None
                     for key in ('expected_end_at', 'created_at', 'updated_at', 'ended_at')}


def target(db, server_id):
    row = server_data.by_id(db, server_id)
    if row is None:
        raise RegistrationError('SERVER_NOT_FOUND', '未找到该服务器，请返回列表核对目标。', 404)
    return row


def serialize_shared(row):
    # 缺资料是读取异常，不能悄悄漏掉这条登记或伪装成无人登记。
    if row['platform_account'] is None or row['research_group'] is None:
        raise RegistrationError('SHARED_PROFILE_UNAVAILABLE', '未能完整读取计划的已核对联系资料，请稍后重试。', 503)
    return {key: row[key] for key in ('id', 'account_id', 'server_id', 'estimate_kind', 'change_note',
                                      'platform_account', 'research_group', 'email')} | {
        'expected_end_at': iso(row['expected_end_at']) if row['expected_end_at'] is not None else None,
        'updated_at': iso(row['updated_at']), 'member_disabled': row['membership_status'] != 'active',
    }


def read(server_id, parameters, *, own_only=False):
    db = get_db()
    with transaction(db, write=False):
        account = require_scope(db, 'shared')
        if parameters:
            raise RegistrationError('VALIDATION_ERROR', '详情读取不接受其他账号或查询字段。')
        server = target(db, server_id)
        result = {'registration': serialize(data.own_open(db, account['id'], server_id)), 'server_now': iso(now_ms())}
        if not own_only:
            result['server'] = serialize_server(server)
            result['plans'] = [serialize_shared(row) for row in data.shared_open(db, server_id)]
        return result


def estimate(payload, now):
    if isinstance(payload, dict) and set(payload) & {'account_id', 'server_id', 'role', 'active', 'membership_status'}:
        raise RegistrationError('FORBIDDEN', '只能为当前本人及路径中的服务器登记。', 403)
    if not isinstance(payload, dict) or not {'estimate_kind'} <= set(payload) <= {'estimate_kind', 'expected_end_at'}:
        raise RegistrationError('VALIDATION_ERROR', '创建只接受预计类型和具体预计时刻。')
    kind, value = payload['estimate_kind'], payload.get('expected_end_at')
    fields = {}
    expected = None
    if kind == 'unknown':
        if value is not None:
            fields['expected_end_at'] = '无法预计时请清空具体预计时刻。'
    elif kind == 'at':
        try:
            # 要求完整日期、时分及明确时区；不接受日期简写、周日期或无时区字符串。
            if not isinstance(value, str) or not re.fullmatch(
                    r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)', value):
                raise ValueError()
            parsed = datetime.fromisoformat(value).astimezone(timezone.utc)
            delta = parsed - datetime(1970, 1, 1, tzinfo=timezone.utc)
            expected = (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000
            if expected <= now:
                fields['expected_end_at'] = '具体预计结束时间必须严格晚于当前北京时间。'
        except (ValueError, OverflowError):
            fields['expected_end_at'] = '请填写完整有效日期和北京时间，并包含时区。'
    else:
        fields['estimate_kind'] = '请选择具体预计结束时间或无法预计。'
    if fields:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段，本次未保存。', field_errors=fields)
    return kind, expected


def exists(row, now):
    raise RegistrationError('REGISTRATION_EXISTS', '已有本人未结束登记，请核对下方已保存结果；本次未新增或覆盖。', 409,
                            data={'registration': serialize(row), 'server_now': iso(now)})


def create(server_id, payload):
    db = get_db()
    with transaction(db):
        account = require_scope(db, 'shared')
        server = target(db, server_id)
        if not server['enabled']:
            raise RegistrationError('SERVER_DISABLED', '该服务器清单项已停用，不能新建登记，请返回列表核对。', 409)
        # 身份字段即便已有登记也不接受；其余输入在已有检查后核对。
        if isinstance(payload, dict) and set(payload) & {'account_id', 'server_id', 'role', 'active', 'membership_status'}:
            raise RegistrationError('FORBIDDEN', '只能为当前本人及路径中的服务器登记。', 403)
        now = now_ms()
        existing = data.own_open(db, account['id'], server_id)
        if existing is not None:
            exists(existing, now)
        kind, expected = estimate(payload, now)
        try:
            row = data.insert(db, account['id'], server_id, kind, expected, now)
        except sqlite3.IntegrityError as error:
            # 只映射本部分唯一；其他外键/CHECK/约束错误不得伪装成已有本人登记。
            if (getattr(error, 'sqlite_errorname', '') == 'SQLITE_CONSTRAINT_UNIQUE'
                    and str(error) == 'UNIQUE constraint failed: registrations.account_id, registrations.server_id'):
                existing = data.own_open(db, account['id'], server_id)
                if existing is not None:
                    exists(existing, now)
            raise
        return {'registration': serialize(row), 'server_now': iso(now)}


def own_by_id(db, account, registration_id):
    if not re.fullmatch(r'[1-9][0-9]*', registration_id) or len(registration_id) > 19 or int(registration_id) > 9223372036854775807:
        raise RegistrationError('VALIDATION_ERROR', '请核对原登记编号。')
    row = data.by_id(db, int(registration_id))
    if row is None:
        raise RegistrationError('REGISTRATION_NOT_FOUND', '未找到该登记，请核对原登记编号。', 404)
    if row['account_id'] != account['id']:
        raise RegistrationError('FORBIDDEN', '只能办理或核对本人的原登记。', 403)
    return row


def read_result(registration_id, parameters):
    db = get_db()
    with transaction(db, write=False):
        account = require_scope(db, 'shared')
        if parameters:
            raise RegistrationError('VALIDATION_ERROR', '结果核对不接受额外查询字段。')
        row = own_by_id(db, account, registration_id)
        return {'registration': serialize(row), 'server_now': iso(now_ms())}


def update(registration_id, payload, *, has_query=False):
    db = get_db()
    with transaction(db):
        account = require_scope(db, 'shared')
        row = own_by_id(db, account, registration_id)
        if row['ended_at'] is not None:
            raise RegistrationError('REGISTRATION_ENDED', '该原登记已结束，本次未保存；请核对原登记结果。', 409)
        if not target(db, row['server_id'])['enabled']:
            raise RegistrationError('SERVER_DISABLED', '该服务器清单项已停用，不能更新登记。', 409)
        if isinstance(payload, dict) and set(payload) & {
                'account_id', 'server_id', 'role', 'active', 'membership_status',
                'ended_at', 'end_kind', 'end_reason', 'ended_by'}:
            raise RegistrationError('FORBIDDEN', '只能更新本人原登记的预计和本次说明，身份、归属及结束字段不可提交。', 403)
        if has_query or not isinstance(payload, dict) or not {'expected_version', 'estimate_kind'} <= set(payload) <= {
                'expected_version', 'estimate_kind', 'expected_end_at', 'change_note'}:
            raise RegistrationError('VALIDATION_ERROR', '更新只接受原版本、预计类型/时刻和本次说明。')
        version = payload['expected_version']
        if type(version) is not int or version < 1:
            raise RegistrationError('VALIDATION_ERROR', '请刷新取得有效的原登记版本，本次未保存。',
                                    field_errors={'expected_version': '缺少或无效的原版本，请刷新后重新修改。'})
        # 版本检查在说明/预计校验之前，不能用最新原预计替旧页计算缺说明错误。
        if version != row['version']:
            raise RegistrationError('VERSION_CONFLICT', '本次未保存，请刷新查看最新内容后手动修改。', 409)
        now = now_ms()
        kind, expected = estimate({key: payload[key] for key in ('estimate_kind', 'expected_end_at') if key in payload}, now)
        note = payload.get('change_note', '')
        if not isinstance(note, str):
            raise RegistrationError('VALIDATION_ERROR', '请填写文字说明，本次未保存。', field_errors={'change_note': '本次说明应为文字。'})
        required = row['estimate_kind'] == 'at' and (kind == 'unknown' or expected > row['expected_end_at'])
        if required and not note.strip():
            raise RegistrationError('VALIDATION_ERROR', '延长原预计或改为无法预计须说明，本次未保存。',
                                    field_errors={'change_note': '延长原预计或从具体时间改为无法预计，请填写非空白说明。'})
        saved = data.update_plan(db, row['id'], kind, expected, note, now)
        return {'registration': serialize(saved), 'server_now': iso(now)}


def end(registration_id, payload, *, has_query=False):
    db = get_db()
    with transaction(db):
        account = require_scope(db, 'shared')
        row = own_by_id(db, account, registration_id)
        if has_query:
            raise RegistrationError('VALIDATION_ERROR', '结束不接受额外查询字段。')
        if isinstance(payload, dict) and set(payload) & {'account_id', 'role', 'end_kind', 'ended_by', 'ended_at'}:
            raise RegistrationError('FORBIDDEN', '本人及结束方式、操作者和时刻均由服务端核对。', 403)
        if payload != {}:
            raise RegistrationError('VALIDATION_ERROR', '结束只接受确认原登记的空对象，不提交计划或版本。')
        if row['ended_at'] is not None:
            return {'registration': serialize(row), 'server_now': iso(now_ms())}, True
        now = now_ms()
        row = data.end_self(db, row['id'], account['id'], now)
        return {'registration': serialize(row), 'server_now': iso(now)}, False
