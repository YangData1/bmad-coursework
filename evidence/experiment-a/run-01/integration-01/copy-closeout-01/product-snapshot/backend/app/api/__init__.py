from flask import Blueprint, current_app
from flask_wtf.csrf import generate_csrf

from ..responses import success
from ..services.runtime import status

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/auth/csrf")
def csrf_token():
    return success({"csrf_token": generate_csrf()})


@api.get("/system/status")
def system_status():
    return success(status(current_app.config, current_app.extensions["schema_version"]))
