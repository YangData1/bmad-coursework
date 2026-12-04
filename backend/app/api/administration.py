from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import administration
from ..services.registration_inputs import RegistrationError

administration_api = Blueprint('administration', __name__, url_prefix='/api/management/administrators')


@administration_api.errorhandler(RegistrationError)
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
