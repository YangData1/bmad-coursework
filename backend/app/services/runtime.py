import sqlite3

from ..config import ConfigurationError


def require_head(connection):
    try:
        rows = connection.execute(
            "SELECT h.slot, h.account_id, h.version, a.membership_status, a.management_role "
            "FROM administration_head h LEFT JOIN accounts a ON a.id = h.account_id"
        ).fetchall()
    except sqlite3.DatabaseError:
        raise ConfigurationError("正常模式需要合法唯一主管理员；当前只能显式使用 bootstrap。") from None
    if (len(rows) != 1 or rows[0]["slot"] != 1
            or not isinstance(rows[0]["version"], int) or rows[0]["version"] < 1
            or rows[0]["membership_status"] != "active" or rows[0]["management_role"] != "admin"):
        raise ConfigurationError("主管理员归属无效，拒绝正常启动。")


def status(config, schema_version):
    return {
        "mode": config["APP_MODE"], "schema_version": schema_version,
        "mail_configured": config["SMTP_CONFIGURED"],
        "mail_message": "邮件配置已填写，发送能力尚未交付。" if config["SMTP_CONFIGURED"] else "邮件依赖未配置",
    }
