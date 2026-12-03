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


@usage_registrations_api.get('/registrations/<registration_id>')
def result(registration_id):
    return success(service.read_result(registration_id, request.args))


@usage_registrations_api.post('/registrations/<registration_id>/end')
def end(registration_id):
    saved, already = service.end(registration_id, request.get_json(), has_query=bool(request.args))
    return success(saved, 'ALREADY_ENDED' if already else 'REGISTRATION_ENDED',
                   '该原登记已结束，请核对原方式和时刻。' if already else '本人原登记已结束并保存。')


@usage_registrations_api.patch('/registrations/<registration_id>')
def update(registration_id):
    return success(service.update(registration_id, request.get_json(), has_query=bool(request.args)),
                   'REGISTRATION_UPDATED', '本人计划已更新并保存。')
