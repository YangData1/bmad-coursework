"""本轮追加的只读/拒绝/会话边界验证；test强隔离，不改应用。"""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
from app import create_app
from test_auth import register, login
from test_registration import DETAILS, rows

out=Path(__file__).parent/'request-boundaries.json'
if out.exists():
    raise RuntimeError('拒绝覆盖已有结果。')
app=create_app({'APP_MODE':'test'})
try:
    a,b=app.test_client(),app.test_client()
    account=register(app,a)
    assert login(a).status_code==200
    assert login(b).status_code==200
    before=rows(app,'accounts')
    tests=[]
    for name,body,token,expected in [
        ('no-csrf',dict(identifier=DETAILS['email'],password=DETAILS['password']),None,'CSRF_INVALID'),
        ('bad-csrf',dict(identifier=DETAILS['email'],password=DETAILS['password']),'wrong','CSRF_INVALID'),
        ('wrong-password',dict(identifier=DETAILS['email'],password='Wrong_虚构密码'),'fresh','INVALID_CREDENTIALS'),
        ('forged-identity',dict(identifier=DETAILS['email'],password=DETAILS['password'],account_id=999),'fresh','VALIDATION_ERROR'),
    ]:
        if token=='fresh': token=a.get('/api/auth/csrf').json['data']['csrf_token']
        response=a.post('/api/auth/login',json=body,headers={'X-CSRFToken':token} if token else {})
        current=a.get('/api/auth/context')
        assert response.json['code']==expected
        assert current.status_code==200 and current.json['data']['account']['account_id']==account['id']
        assert not response.json.get('data') and response.headers['Cache-Control']=='no-store'
        tests.append({'case':name,'status':response.status_code,'code':response.json['code'],
                      'identity_preserved':True,'error_contains_account_data':False,'cache_control':'no-store'})
    token=a.get('/api/auth/csrf').json['data']['csrf_token']
    assert a.post('/api/auth/logout',json={},headers={'X-CSRFToken':token}).status_code==200
    assert a.get('/api/me/account').status_code==401
    assert b.get('/api/me/account').json['data']['account']['account_id']==account['id']
    assert rows(app,'accounts')==before
    out.write_text(json.dumps({'tests':tests,'same_account_other_session_retained':True,
        'database_accounts_unchanged':True,'test_mode':app.config['APP_MODE'],
        'csrf_enabled':app.config['WTF_CSRF_ENABLED'],'mail_transport':app.config['MAIL_TRANSPORT'],
        'scope':'两个独立客户端登录同一真实注册的虚构账号；拒绝不切身份；退出只清当前客户端。',
        'real_mail_attempts':0,'human_acceptance':None},ensure_ascii=False,indent=2),encoding='utf-8')
    print(out.read_text(encoding='utf-8'))
finally:
    app.extensions['test_directory'].cleanup()
