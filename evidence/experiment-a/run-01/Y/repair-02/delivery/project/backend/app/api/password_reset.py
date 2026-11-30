from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import password_reset
from ..services.registration_inputs import RegistrationError

password_reset_api = Blueprint('password_reset', __name__, url_prefix='/api/auth/password-reset')


@password_reset_api.errorhandler(RegistrationError)
def reset_error(error):
    payload = dict(ok=False, code=error.code, message=error.message, field_errors=error.field_errors, request_id=g.request_id)
    if error.data is not None:
        payload['data'] = error.data
    return jsonify(payload), error.status


@password_reset_api.before_request
def no_query_fields():
    if request.args:
        raise RegistrationError('VALIDATION_ERROR', '找回密码不接受URL参数。')


@password_reset_api.post('/start')
def start():
    result = password_reset.begin(request.get_json())
    messages = {'accepted': '验证码已提交发送，请查收；验证后还需设置新密码。',
                'failed': '邮件发送明确失败，本次码不可用；请按60秒规则重新获取。',
                'unknown': '发送结果未确认，请先查收；如收到本次码可在有效期内验证。'}
    return success(result, 'MAIL_' + result['send_state'].upper(), messages[result['send_state']])


@password_reset_api.post('/verify')
def verify():
    return success(password_reset.verify(request.get_json()), 'RESET_VERIFIED', '验证码已验证，请在原截止前设置不同于当前密码的新密码。')


@password_reset_api.post('/complete')
def complete():
    password_reset.finish(request.get_json())
    return success(None, 'PASSWORD_RESET', '密码已重置，全部旧登录已失效，请使用新密码重新登录。')
