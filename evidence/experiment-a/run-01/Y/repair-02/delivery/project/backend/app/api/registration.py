from flask import Blueprint, jsonify, request, g

from ..responses import success
from ..services import registration
from ..services.registration_inputs import RegistrationError

registration_api = Blueprint('registration', __name__, url_prefix='/api/auth/register')


@registration_api.errorhandler(RegistrationError)
def registration_error(error):
    payload = dict(ok=False, code=error.code, message=error.message, field_errors=error.field_errors, request_id=g.request_id)
    if error.data is not None:
        payload['data'] = error.data
    return jsonify(payload), error.status


@registration_api.post('/start')
def start():
    data = registration.begin(request.get_json())
    state = data['send_state']
    messages = {
        'accepted': '验证码已提交发送，请查收；收信后填写验证码完成注册。',
        'failed': '邮件发送明确失败，本次验证码不可用；旧码不恢复，请按60秒规则重新获取。',
        'unknown': '发送结果未确认，请先查收；如收到本次验证码，可在有效期内填写。请勿立即重复发送。',
    }
    return success(data, f'MAIL_{state.upper()}', messages[state])


@registration_api.post('/complete')
def complete():
    return success(registration.finish(request.get_json()), 'REGISTERED', '注册成功，请返回登录入口，由本人登录；尚未获得成员资格。')


@registration_api.post('/status')
def status():
    return success(registration.result(request.get_json()), 'REGISTRATION_STATUS', '本次注册结果已核对。')
