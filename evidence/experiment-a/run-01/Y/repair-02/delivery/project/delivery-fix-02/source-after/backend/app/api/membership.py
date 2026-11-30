from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import membership
from ..services.registration_inputs import RegistrationError

membership_api = Blueprint('membership', __name__, url_prefix='/api/me')


@membership_api.errorhandler(RegistrationError)
def membership_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


@membership_api.get('/membership-application')
def read():
    result = membership.read()
    # 此接口没有目标ID参数；拒绝伪造的查询参数，不提供他人查询族。
    if request.args:
        raise RegistrationError('VALIDATION_ERROR', '本人申请不接受目标账号参数。')
    return success(result)


@membership_api.post('/membership-application')
def submit():
    return success(membership.submit(request.get_json()), 'APPLICATION_SUBMITTED', '本人申请已保存，待管理员人工核对；尚未授予成员资格。')
