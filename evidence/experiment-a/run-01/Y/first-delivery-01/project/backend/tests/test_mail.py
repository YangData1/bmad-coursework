import smtplib
import ssl

import pytest

from app.infrastructure.mail import QQSMTP


@pytest.mark.parametrize('tls',['ssl','starttls'])
@pytest.mark.parametrize('failure,expected',[('none','accepted'),('connect','failed'),('login','failed'),('mail','failed'),('rcpt','failed'),('data_reject','failed'),('data_timeout','unknown'),('quit','accepted')])
def test_smtp_classification_tls_timeout_and_no_retry(monkeypatch,tls,failure,expected):
    events=[]
    class Fake:
        def __init__(self,*args,**kw):
            events.append('connect')
            assert kw['timeout'] == 15
            if tls == 'ssl':
                assert kw['context'].verify_mode == ssl.CERT_REQUIRED and kw['context'].check_hostname
            if failure == 'connect': raise OSError('fictional secret must never leak')
        def ehlo(self): events.append('ehlo')
        def starttls(self,context):
            assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
            events.append('tls')
        def login(self,*args):
            events.append('login')
            if failure == 'login': raise smtplib.SMTPAuthenticationError(535,b'fictional')
        def mail(self,*args,**kw):
            events.append('mail')
            return (550 if failure == 'mail' else 250,b'fictional')
        def rcpt(self,*args):
            events.append('rcpt')
            return (550 if failure == 'rcpt' else 250,b'fictional')
        def data(self,*args):
            events.append('data')
            if failure == 'data_timeout': raise TimeoutError('fictional')
            if failure == 'data_reject': raise smtplib.SMTPDataError(554,b'fictional')
            return 250,b'fictional'
        def quit(self):
            events.append('quit')
            if failure == 'quit': raise smtplib.SMTPServerDisconnected('fictional')
        def close(self): events.append('close')
    monkeypatch.setattr(smtplib,'SMTP_SSL',Fake)
    monkeypatch.setattr(smtplib,'SMTP',Fake)
    mail=QQSMTP(dict(SMTP_HOST='smtp.qq.com',SMTP_PORT=465 if tls=='ssl' else 587,SMTP_TLS_MODE=tls,SMTP_TIMEOUT_SECONDS=15,SMTP_USERNAME='sender@example.org',SMTP_FROM='sender@example.org',SMTP_APP_PASSWORD='fictional'))
    assert mail.send(recipient='receiver@example.org',subject='虚构测试',body='虚构验证码') == expected
    assert events.count('connect') == 1 and events.count('data') <= 1
    if tls == 'starttls' and 'login' in events: assert events.index('tls') < events.index('login')
