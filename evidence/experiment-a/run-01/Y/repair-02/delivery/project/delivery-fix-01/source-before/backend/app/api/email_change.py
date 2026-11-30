from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import email_change
from ..services.registration_inputs import RegistrationError

email_change_api = Blueprint('email_change', __name__, url_prefix='/api/me/email-change')


@email_change_api.errorhandler(RegistrationError)
def email_change_error(error):
    payload = dict(ok=False, code=error.code, message=error.message, field_errors=error.field_errors, request_id=g.request_id)
    if error.data is not None:
        payload['data'] = error.data
    return jsonify(payload), error.status


@email_change_api.before_request
def no_query_fields():
    if request.args:
        raise RegistrationError('VALIDATION_ERROR', '换邮箱不接受URL参数。')


@email_change_api.post('/start')
def start():
    result = email_change.begin(request.get_json())
    state = result['send_state']
    messages = {'accepted': '验证码已提交发送，验证成功前原邮箱继续生效。',
                'failed': '邮件发送明确失败，原邮箱继续生效；请按60秒规则重新获取。',
                'unknown': '发送结果未确认，请先查收；原邮箱继续生效。'}
    return success(result, f'MAIL_{state.upper()}', messages[state])


@email_change_api.post('/complete')
def complete():
    return success(email_change.finish(request.get_json()), 'EMAIL_CHANGED', '本人邮箱已更换，账号、资格和角色保持。')
