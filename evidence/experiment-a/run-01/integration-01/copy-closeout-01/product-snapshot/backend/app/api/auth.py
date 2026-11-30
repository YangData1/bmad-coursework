from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import auth
from ..services.registration_inputs import RegistrationError

auth_api = Blueprint('auth', __name__, url_prefix='/api')


@auth_api.errorhandler(RegistrationError)
def auth_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


@auth_api.post('/auth/login')
def login():
    return success(auth.login(request.get_json()), 'LOGGED_IN', '已登录本人系统账号；登录不授予成员资格。')


@auth_api.get('/auth/context')
@auth_api.get('/me/account')
def context():
    return success(auth.context())


@auth_api.post('/auth/notices/ack')
def acknowledge_notice():
    return success(auth.acknowledge_notice(request.get_json()))


@auth_api.post('/auth/logout')
def logout():
    auth.logout()
    return success({}, 'LOGGED_OUT', '当前浏览器已退出登录。')
