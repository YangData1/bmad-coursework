"""同一事务核对当前资格/角色并读取或保存；数据库保证并发唯一性。"""

import sqlite3
import re

from ..data import servers as data
from ..data import usage_registrations as registrations
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration import iso, now_ms
from .registration_inputs import RegistrationError


def serialize(row):
    """库存保持UTC毫秒；在对外服务边界复用既有Z时间契约。"""
    return dict(row) | {'updated_at': iso(row['updated_at'])}


def listing(parameters, *, managing=False):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management' if managing else 'shared')
        if parameters:
            raise RegistrationError('VALIDATION_ERROR', '服务器清单不接受额外查询字段。')
        return {'servers': [serialize(row) for row in data.listing(db)]}


def details(payload):
    if not isinstance(payload, dict) or not {'name'} <= set(payload) <= {'name', 'description'}:
        raise RegistrationError('VALIDATION_ERROR', '登记只接受原平台完整名称和可选识别说明。',
                                field_errors={'name': '请填写原平台完整名称。'})
    name, description = payload['name'], payload.get('description', '')
    fields = {}
    if not isinstance(name, str) or not name.strip():
        fields['name'] = '请填写原平台完整名称，不能全为空白。'
    if not isinstance(description, str):
        fields['description'] = '识别说明应为文字；不填写时请留空。'
    if fields:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors=fields)
    return name.strip(), description


def create(payload):
    db = get_db()
    try:
        with transaction(db):
            actor = require_scope(db, 'management')
            name, description = details(payload)
            return {'server': serialize(data.insert(db, name, description, actor['id'], now_ms()))}
    except sqlite3.IntegrityError as error:
        if getattr(error, 'sqlite_errorname', '') != 'SQLITE_CONSTRAINT_UNIQUE':
            raise
        raise RegistrationError('SERVER_NAME_EXISTS', '该完整名称已登记，本次未新增。', 409,
                                field_errors={'name': '去掉首尾空白后的完整名称不能重复，请先核对服务器列表。'}) from None


def target(db, server_id):
    if (not re.fullmatch(r'[1-9][0-9]*', server_id) or len(server_id) > 19
            or int(server_id) > 9223372036854775807):
        raise RegistrationError('VALIDATION_ERROR', '请核对原服务器编号。')
    row = data.by_id(db, int(server_id))
    if row is None:
        raise RegistrationError('SERVER_NOT_FOUND', '未找到该服务器，请刷新清单核对原目标。', 404)
    return row


def read(server_id, parameters):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        if parameters:
            raise RegistrationError('VALIDATION_ERROR', '管理读取不接受额外查询字段。')
        return {'server': serialize(target(db, server_id))}


def name_exists():
    raise RegistrationError('SERVER_NAME_EXISTS', '该完整名称已登记，本次修正未保存。', 409,
                            field_errors={'name': '另一清单项已使用该完整名称，请核对后修改。'})


def correct(server_id, payload, *, has_query=False):
    db = get_db()
    try:
        with transaction(db):
            require_scope(db, 'management')
            original = target(db, server_id)
            if isinstance(payload, dict) and set(payload) & {
                    'id', 'server_id', 'enabled', 'account_id', 'role', 'registrations',
                    'ended_at', 'end_kind', 'end_reason', 'ended_by'}:
                raise RegistrationError('FORBIDDEN', '修正只允许名称和识别说明，身份、状态及登记字段不可提交。', 403)
            if has_query or not isinstance(payload, dict) or not {'name', 'expected_version'} <= set(payload) <= {
                    'name', 'description', 'expected_version'}:
                raise RegistrationError('VALIDATION_ERROR', '修正只接受原版本、完整名称及可选识别说明。')
            version = payload['expected_version']
            if type(version) is not int or version < 1:
                raise RegistrationError('VALIDATION_ERROR', '缺少或无效的原版本，请刷新后重新修改。',
                                        field_errors={'expected_version': '请刷新核对原服务器版本。'})
            if version != original['version']:
                raise RegistrationError('VERSION_CONFLICT', '本次修改未保存，请刷新查看最新内容后手动修改。', 409)
            name, description = details({key: payload[key] for key in ('name', 'description') if key in payload})
            if data.other_named(db, name, original['id']):
                name_exists()
            return {'server': serialize(data.correct(db, original['id'], name, description, now_ms()))}
    except sqlite3.IntegrityError as error:
        # 仅名称唯一冲突映射为重名；CHECK/外键等不伪装成业务冲突。
        if (getattr(error, 'sqlite_errorname', '') == 'SQLITE_CONSTRAINT_UNIQUE'
                and str(error) == 'UNIQUE constraint failed: servers.name'):
            name_exists()
        raise


def disable_result(server_id, parameters):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'management')
        if parameters:
            raise RegistrationError('VALIDATION_ERROR', '停用结果核对不接受额外查询字段。')
        server = target(db, server_id)
        return {'server': serialize(server), 'open_count': registrations.open_count(db, server['id'])}


def disable(server_id, payload, *, has_query=False):
    db = get_db()
    with transaction(db):
        actor = require_scope(db, 'management')
        original = target(db, server_id)
        if isinstance(payload, dict) and set(payload) & {
                'id', 'server_id', 'enabled', 'account_id', 'role', 'registrations',
                'ended_at', 'end_kind', 'end_reason', 'ended_by'}:
            raise RegistrationError('FORBIDDEN', '只能停用路径中的服务器；关闭范围、原因、时刻和操作者由服务端确定。', 403)
        if has_query or not isinstance(payload, dict) or set(payload) != {'expected_version'}:
            raise RegistrationError('VALIDATION_ERROR', '停用只接受已核对的服务器原版本。')
        version = payload['expected_version']
        if type(version) is not int or version < 1:
            raise RegistrationError('VALIDATION_ERROR', '原版本无效，请重新读取核对服务器。')
        if not original['enabled']:
            return {'server': serialize(original), 'open_count': registrations.open_count(db, original['id'])}, True
        if version != original['version']:
            raise RegistrationError('VERSION_CONFLICT', '本次未停用，请重新读取当前服务器后手动确认。', 409)
        now = now_ms()
        saved = data.disable(db, original['id'], now)
        registrations.close_for_disabled_server(db, original['id'], actor['id'], now)
        return {'server': serialize(saved), 'open_count': registrations.open_count(db, original['id'])}, False


def enable(server_id, payload, *, has_query=False):
    """锁内核当前管理身份/原ID；重复仅现状，实际变更核管理版本。"""
    db = get_db()
    with transaction(db):
        require_scope(db, 'management')
        original = target(db, server_id)
        if isinstance(payload, dict) and set(payload) & {
                'id', 'server_id', 'enabled', 'account_id', 'role', 'registrations',
                'ended_at', 'end_kind', 'end_reason', 'ended_by', 'membership_status',
                'management_role', 'restore'}:
            raise RegistrationError('FORBIDDEN', '只能启用原服务器清单项，不能恢复登记、资格、角色或实验。', 403)
        if has_query or not isinstance(payload, dict) or set(payload) != {'expected_version'}:
            raise RegistrationError('VALIDATION_ERROR', '启用只接受已核对的服务器原版本。')
        version = payload['expected_version']
        if type(version) is not int or version < 1:
            raise RegistrationError('VALIDATION_ERROR', '原版本无效，请重新读取核对服务器。')
        if original['enabled']:
            return {'server': serialize(original)}, True
        if version != original['version']:
            raise RegistrationError('VERSION_CONFLICT', '本次未启用，请重新读取当前服务器并核实后手动确认。', 409)
        return {'server': serialize(data.enable(db, original['id'], now_ms()))}, False
