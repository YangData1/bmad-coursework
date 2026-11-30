from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import membership_revocation
from ..services.registration_inputs import RegistrationError

membership_revocation_api = Blueprint('membership_revocation', __name__, url_prefix='/api/management/members')


@membership_revocation_api.errorhandler(RegistrationError)
def revocation_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


def no_query():
    if request.args:
        raise RegistrationError('VALIDATION_ERROR', '此接口不接受额外查询字段。')


@membership_revocation_api.get('')
def listing():
    result = membership_revocation.listing()
    no_query()
    return success(result)


@membership_revocation_api.get('/<int:account_id>')
def read(account_id):
    result = membership_revocation.read(account_id)
    no_query()
    return success(result)


@membership_revocation_api.post('/<int:account_id>/revoke')
def revoke(account_id):
    result, changed = membership_revocation.revoke(account_id, request.get_json(), has_query=bool(request.args))
    return success(result, 'MEMBERSHIP_REVOKED' if changed else 'ALREADY_REVOKED',
                   '成员资格已撤销，原账号及已核对资料保留。' if changed else '目标当前已撤销资格，本次未重复变更。')
