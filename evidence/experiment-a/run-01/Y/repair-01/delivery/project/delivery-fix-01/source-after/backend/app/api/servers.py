from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import servers
from ..services.registration_inputs import RegistrationError

servers_api = Blueprint('servers', __name__, url_prefix='/api')


@servers_api.errorhandler(RegistrationError)
def server_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


@servers_api.get('/servers')
def listing():
    return success(servers.listing(request.args))


@servers_api.post('/management/servers')
def create():
    return success(servers.create(request.get_json()), 'SERVER_CREATED', '服务器清单已保存。'), 201
