import sqlite3

from flask import g, jsonify
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException


def success(data, code="OK", message="请求成功"):
    return jsonify(ok=True, code=code, message=message, data=data, request_id=g.request_id)


def failure(code, message, status):
    return jsonify(ok=False, code=code, message=message, field_errors={}, request_id=g.request_id), status


def register_errors(app):
    @app.errorhandler(CSRFError)
    def csrf_failure(_error):
        return failure("CSRF_INVALID", "请求验证已失效，请刷新后重试。", 422)

    @app.errorhandler(HTTPException)
    def http_failure(error):
        codes = {
            400: ("BAD_REQUEST", "请求格式无效。"), 401: ("UNAUTHENTICATED", "请先登录。"),
            403: ("FORBIDDEN", "当前无权执行此操作。"), 404: ("NOT_FOUND", "请求的内容不存在。"),
            405: ("METHOD_NOT_ALLOWED", "请求方式不支持。"), 409: ("CONFLICT", "当前状态存在冲突。"),
            413: ("REQUEST_TOO_LARGE", "请求内容过大。"), 415: ("UNSUPPORTED_MEDIA_TYPE", "请求格式不支持。"),
            422: ("VALIDATION_ERROR", "请求字段无效。"), 503: ("DEPENDENCY_UNAVAILABLE", "依赖暂不可用。"),
        }
        code, message = codes.get(error.code, ("HTTP_ERROR", "请求未能完成。"))
        response, status = failure(code, message, error.code)
        if error.code == 405:
            response.headers["Allow"] = ", ".join(error.valid_methods or [])
        return response, status

    @app.errorhandler(sqlite3.OperationalError)
    def database_failure(error):
        if getattr(error, "sqlite_errorcode", None) in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED}:
            return failure("DATABASE_BUSY", "数据库忙，本次未保存，请稍后重试。", 503)
        app.logger.error("request_id=%s code=DATABASE_UNAVAILABLE", g.request_id)
        return failure("DATABASE_UNAVAILABLE", "数据库暂不可用。", 503)

    @app.errorhandler(Exception)
    def unexpected_failure(_error):
        # 不记录异常文本或请求体，避免秘密随第三方异常泄露。
        app.logger.error("request_id=%s code=INTERNAL_ERROR", g.request_id)
        return failure("INTERNAL_ERROR", "服务暂时无法完成请求，请稍后重试。", 500)
