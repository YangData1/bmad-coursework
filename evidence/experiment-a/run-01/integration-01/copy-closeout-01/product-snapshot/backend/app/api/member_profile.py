from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import member_profile
from ..services.registration_inputs import RegistrationError

member_profile_api = Blueprint('member_profile', __name__, url_prefix='/api/management/members/profiles')


@member_profile_api.errorhandler(RegistrationError)
def profile_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


@member_profile_api.get('')
def listing():
    return success(member_profile.listing(has_query=bool(request.args)))


@member_profile_api.get('/<int:account_id>')
def read(account_id):
    return success(member_profile.read(account_id, has_query=bool(request.args)))


@member_profile_api.post('/<int:account_id>')
def save(account_id):
    return success(member_profile.save(account_id, request.get_json(), has_query=bool(request.args)),
                   'PROFILE_UPDATED', '已核对资料已保存，当前关联已更新。')
