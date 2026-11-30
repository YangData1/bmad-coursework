"""授权和查找在同一只读快照内，不从申请草稿生成共享资料。"""

from ..data import platform_lookup as data
from ..data.database import get_db, transaction
from .auth import require_scope
from .registration_inputs import RegistrationError


def read(parameters):
    db = get_db()
    with transaction(db, write=False):
        require_scope(db, 'shared')
        if set(parameters) != {'platform_account'} or len(parameters.getlist('platform_account')) != 1:
            raise RegistrationError('VALIDATION_ERROR', '查询只接受一个完整平台账号。',
                                    field_errors={'platform_account': '请填写一个完整平台账号。'})
        key = parameters['platform_account'].strip()
        if not key:
            raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。',
                                    field_errors={'platform_account': '请填写平台账号，不能全为空白。'})
        row = data.lookup(db, key)
        contact = None if row is None else {
            'platform_account': row['platform_account'], 'research_group': row['research_group'],
            'email': row['email'], 'member_disabled': row['membership_status'] != 'active',
        }
        return {'query': key, 'contact': contact}
