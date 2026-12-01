from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import usage_registrations as service
from ..services.registration_inputs import RegistrationError

usage_registrations_api = Blueprint('usage_registrations', __name__, url_prefix='/api')


@usage_registrations_api.errorhandler(RegistrationError)
def usage_error(error):
    result = dict(ok=False, code=error.code, message=error.message,
                  field_errors=error.field_errors, request_id=g.request_id)
    if error.data is not None:
        result['data'] = error.data
    return jsonify(result), error.status


@usage_registrations_api.get('/servers/<int:server_id>')
def detail(server_id):
    return success(service.read(server_id, request.args))


@usage_registrations_api.get('/servers/<int:server_id>/registrations/mine')
def own(server_id):
    return success(service.read(server_id, request.args, own_only=True))


@usage_registrations_api.post('/servers/<int:server_id>/registrations')
def create(server_id):
    return success(service.create(server_id, request.get_json()), 'REGISTRATION_CREATED', '本人使用登记已保存。'), 201
