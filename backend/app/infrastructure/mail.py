"""一次有界加密SMTP提交；只返回接受程度，不把投递当作验证。"""

from dataclasses import dataclass, field
from email.message import EmailMessage
from email.policy import SMTP, SMTPUTF8
import smtplib
import ssl


@dataclass
class MockSMTP:
    """仅test模式装配，虚构邮件只留测试内存。"""
    deliveries: list = field(default_factory=list)

    def send(self, *, recipient, subject, body):
        self.deliveries.append({'recipient': recipient, 'subject': subject, 'body': body})
        return 'accepted'


@dataclass(frozen=True)
class MailDependency:
    configured: bool = False

    def send(self, **_kwargs):
        return 'failed'


class QQSMTP:
    def __init__(self, config):
        self.config = config
        self.configured = True

    def send(self, *, recipient, subject, body):
        cfg = self.config
        smtp = None
        submitting = False
        accepted = False
        try:
            context = ssl.create_default_context()
            if cfg['SMTP_TLS_MODE'] == 'ssl':
                smtp = smtplib.SMTP_SSL(cfg['SMTP_HOST'], cfg['SMTP_PORT'], timeout=cfg['SMTP_TIMEOUT_SECONDS'], context=context)
                smtp.ehlo()
            else:
                smtp = smtplib.SMTP(cfg['SMTP_HOST'], cfg['SMTP_PORT'], timeout=cfg['SMTP_TIMEOUT_SECONDS'])
                smtp.ehlo()
                smtp.starttls(context=context)
                smtp.ehlo()
            smtp.login(cfg['SMTP_USERNAME'], cfg['SMTP_APP_PASSWORD'])
            from ..services.registration_inputs import email_address
            sender, sender_key = email_address(cfg['SMTP_FROM'])
            _, recipient_key = email_address(recipient)
            unicode_envelope = not (sender_key + recipient_key).isascii()
            if unicode_envelope and not smtp.has_extn('smtputf8'):
                return 'failed'
            message = EmailMessage(policy=SMTPUTF8 if unicode_envelope else SMTP)
            message['From'], message['To'], message['Subject'] = sender, recipient, subject
            message.set_content(body)
            options = ['SMTPUTF8', 'BODY=8BITMIME'] if unicode_envelope else []
            if smtp.mail(sender_key, options=options)[0] != 250:
                return 'failed'
            if smtp.rcpt(recipient_key)[0] not in (250, 251):
                return 'failed'
            submitting = True
            code, _ = smtp.data(message.as_bytes())
            accepted = code == 250
            return 'accepted' if accepted else 'failed'
        except smtplib.SMTPResponseException:
            return 'failed'
        except (OSError, smtplib.SMTPException):
            return 'unknown' if submitting else 'failed'
        except (ValueError, UnicodeError):
            return 'failed'
        finally:
            if smtp is not None:
                try:
                    if accepted:
                        smtp.quit()
                except (OSError, smtplib.SMTPException):
                    pass
                finally:
                    try:
                        smtp.close()
                    except (OSError, smtplib.SMTPException):
                        pass


def init_mail(app):
    app.extensions['mail'] = (
        MockSMTP() if app.config['APP_MODE'] == 'test'
        else QQSMTP(app.config) if app.config['SMTP_CONFIGURED'] else MailDependency()
    )
    if app.config['APP_MODE'] != 'test' and not app.config['SMTP_CONFIGURED']:
        app.logger.warning('邮件依赖未配置（未发信）。')
