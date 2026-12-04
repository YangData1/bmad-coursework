from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import administration
from ..services.registration_inputs import RegistrationError

administration_api = Blueprint('administration', __name__, url_prefix='/api/management/administrators')
head_api = Blueprint('head', __name__, url_prefix='/api/management/head')


@administration_api.errorhandler(RegistrationError)
@head_api.errorhandler(RegistrationError)
def error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


@administration_api.get('')
def listing():
    return success(administration.read(has_query=bool(request.args)))


@administration_api.get('/<int:account_id>')
def read(account_id):
    return success(administration.read(account_id, has_query=bool(request.args)))


@administration_api.post('/<int:account_id>/appoint')
def appoint(account_id):
    return success(administration.appoint(account_id, request.get_json(), has_query=bool(request.args)),
                   'ADMINISTRATOR_APPOINTED', '已任命为普通管理员，原账号和成员能力保留。')


@administration_api.post('/<int:account_id>/demote')
def demote(account_id):
    return success(administration.demote(account_id, request.get_json(), has_query=bool(request.args)),
                   'ADMINISTRATOR_DEMOTED', '已降为普通成员，管理权限立即收回；成员资格、原登录、资料和本人登记保留。')


@head_api.post('/transfer')
def transfer():
    return success(administration.transfer(request.get_json(), has_query=bool(request.args)),
                   'HEAD_TRANSFERRED', '已移交唯一主管理员职责；原主管理员保留普通管理员、成员能力和原登录。')
