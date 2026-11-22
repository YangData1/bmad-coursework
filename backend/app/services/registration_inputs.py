"""前后端均校验；本模块是服务端输入和规范键的唯一入口。"""

import re

from email_validator import EmailNotValidError, validate_email


class RegistrationError(Exception):
    def __init__(self, code, message, status=422, field_errors=None, data=None):
        self.code, self.message, self.status = code, message, status
        self.field_errors, self.data = field_errors or {}, data


def email_address(value):
    if not isinstance(value, str) or '\r' in value or '\n' in value:
        raise ValueError('请输入有效邮箱，不能包含换行。')
    address = value.strip()
    try:
        parsed = validate_email(address, check_deliverability=False)
    except EmailNotValidError:
        raise ValueError('请输入有效的完整邮箱地址。') from None
    # 只规范域；保留本地部分的大小写、点号、加号和Unicode原始值。
    local = address.rsplit('@', 1)[0]
    return address, f'{local}@{parsed.ascii_domain.lower()}'


def registration_details(payload):
    if not isinstance(payload, dict) or set(payload) - {'login_name', 'email', 'password'}:
        raise RegistrationError('VALIDATION_ERROR', '注册字段无效。')
    errors = {}
    login = payload.get('login_name')
    login = login.strip() if isinstance(login, str) else ''
    if not re.fullmatch(r'[\u4e00-\u9fffA-Za-z0-9_-]{2,32}', login):
        errors['login_name'] = '登录名须为2—32个汉字、英文字母、数字、下划线或短横线。'
    password = payload.get('password')
    if (not isinstance(password, str) or not 8 <= len(password) <= 128
            or password.isspace() or password.isdecimal()):
        errors['password'] = '密码须为8—128个字符，不能全为空白或全为数字。'
    try:
        address, email_key = email_address(payload.get('email'))
    except ValueError as error:
        errors['email'] = str(error)
    if errors:
        raise RegistrationError('VALIDATION_ERROR', '请修改标出的字段。', field_errors=errors)
    return login, login.lower(), address, email_key, password


def flow_request(payload, *, with_code=False):
    required = {'flow_id', 'flow_token', 'generation', 'submission_version', 'email'}
    if with_code:
        required.add('code')
    if not isinstance(payload, dict) or set(payload) != required:
        raise RegistrationError('FLOW_INVALID', '注册流程无效，请重新填写并获取验证码。', 409)
    for key in ('flow_id', 'generation', 'submission_version'):
        if type(payload[key]) is not int or payload[key] < 1:
            raise RegistrationError('FLOW_INVALID', '注册流程无效。', 409)
    if not isinstance(payload['flow_token'], str) or len(payload['flow_token']) != 43:
        raise RegistrationError('FLOW_INVALID', '注册流程无效。', 409)
    try:
        _, key = email_address(payload['email'])
    except ValueError:
        raise RegistrationError('FLOW_INVALID', '注册邮箱与流程不匹配。', 409) from None
    if with_code and (not isinstance(payload['code'], str) or not re.fullmatch(r'[0-9]{6}', payload['code'])):
        raise RegistrationError('VALIDATION_ERROR', '请输入六位数字验证码。', field_errors={'code': '验证码须为六位ASCII数字，保留开头的0。'})
    return key
