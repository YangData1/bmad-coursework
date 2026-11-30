"""同一事务核对当前资格/角色并读取或保存；数据库保证并发唯一性。"""

import sqlite3

from ..data import servers as data
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration import iso, now_ms
from .registration_inputs import RegistrationError


def serialize(row):
    """库存保持UTC毫秒；在对外服务边界复用既有Z时间契约。"""
    return dict(row) | {'updated_at': iso(row['updated_at'])}


def listing(parameters):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'shared')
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
