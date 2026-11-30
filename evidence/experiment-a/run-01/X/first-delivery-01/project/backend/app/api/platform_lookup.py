from flask import Blueprint, g, jsonify, request

from ..responses import success
from ..services import platform_lookup
from ..services.registration_inputs import RegistrationError

platform_lookup_api = Blueprint('platform_lookup', __name__, url_prefix='/api/platform-accounts')


@platform_lookup_api.errorhandler(RegistrationError)
def lookup_error(error):
    return jsonify(ok=False, code=error.code, message=error.message,
                   field_errors=error.field_errors, request_id=g.request_id), error.status


@platform_lookup_api.get('/lookup')
def lookup():
    return success(platform_lookup.read(request.args))
