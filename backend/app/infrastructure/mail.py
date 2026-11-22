from dataclasses import dataclass, field


@dataclass
class MockSMTP:
    """仅test模式装配；无网络调用，发送记录只留测试内存。"""

    deliveries: list = field(default_factory=list)

    def send(self, *, recipient, subject, body):
        self.deliveries.append({"recipient": recipient, "subject": subject, "body": body})
        return "accepted"


@dataclass(frozen=True)
class MailDependency:
    configured: bool
    # T-01仅提供配置入口；真实发送适配随1.1实现，不预建发码能力。


def init_mail(app):
    app.extensions["mail"] = (
        MockSMTP() if app.config["APP_MODE"] == "test"
        else MailDependency(app.config["SMTP_CONFIGURED"])
    )
    if app.config["APP_MODE"] != "test" and not app.config["SMTP_CONFIGURED"]:
        app.logger.warning("邮件依赖未配置（未发信）。")
