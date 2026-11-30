from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import membership_review
from ..services.registration_inputs import RegistrationError

membership_review_api = Blueprint('membership_review', __name__, url_prefix='/api/management/members/applications')


@membership_review_api.errorhandler(RegistrationError)
def review_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


def no_query():
    if request.args:
        raise RegistrationError('VALIDATION_ERROR', '此接口不接受额外查询字段。')


@membership_review_api.get('')
def listing():
    result = membership_review.listing()
    no_query()
    return success(result)


@membership_review_api.get('/<int:account_id>')
def read(account_id):
    result = membership_review.read(account_id)
    no_query()
    return success(result)


@membership_review_api.post('/<int:account_id>/review')
def review(account_id):
    result = membership_review.review(account_id, request.get_json())
    return success(result, 'APPLICATION_REVIEWED', '审核结果已保存。')
