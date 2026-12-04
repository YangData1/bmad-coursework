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


@servers_api.get('/management/servers')
def management_listing():
    return success(servers.listing(request.args, managing=True))


@servers_api.get('/management/servers/<server_id>')
def management_read(server_id):
    return success(servers.read(server_id, request.args))


@servers_api.patch('/management/servers/<server_id>')
def correct(server_id):
    return success(servers.correct(server_id, request.get_json(), has_query=bool(request.args)),
                   'SERVER_CORRECTED', '已保存原服务器资料，原登记保持。')


@servers_api.get('/management/servers/<server_id>/disable-result')
def disable_result(server_id):
    return success(servers.disable_result(server_id, request.args))


@servers_api.post('/management/servers/<server_id>/disable')
def disable(server_id):
    result, repeated = servers.disable(server_id, request.get_json(), has_query=bool(request.args))
    return success(result, 'ALREADY_DISABLED' if repeated else 'SERVER_DISABLED',
                   '该清单项已停用，本次仅返回现状。' if repeated else '已停用清单项，并以服务器停用管理关闭该台全部未结束登记。')


@servers_api.post('/management/servers/<server_id>/enable')
def enable(server_id):
    result, repeated = servers.enable(server_id, request.get_json(), has_query=bool(request.args))
    return success(result, 'ALREADY_ENABLED' if repeated else 'SERVER_ENABLED',
                   '该原清单项当前已启用，本次仅返回现状。旧登记不恢复。' if repeated else
                   '已启用原服务器清单项，符合资格的成员需要时可新登记；旧登记及实验不恢复。')
