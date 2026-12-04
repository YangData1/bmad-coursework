"""One actual reset via original API and MockSMTP in a newly-created technical library."""
import json
from pathlib import Path
import re
import secrets
import sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_review_runtime import checked_workspace,isolated_app
workspace=checked_workspace(Path(sys.argv[1]))
app=isolated_app(workspace,'development')
client=app.test_client()
def post(action,body):
    csrf=client.get('/api/auth/csrf').json['data']['csrf_token']
    r=client.post('/api/auth/password-reset/'+action,json=body,headers={'X-CSRFToken':csrf})
    assert r.status_code==200,r.json['code']
    return r.json
flow=post('start',{'email':'review-fictional-1@example.org'})['data']
code=re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)
grant=post('verify',{k:flow[k] for k in ('flow_id','flow_token','generation','submission_version','email')}|{'code':code})['data']
result=post('complete',{'reset_grant':grant['reset_grant'],'password':secrets.token_urlsafe(24)})
assert result['code']=='PASSWORD_RESET'
print(json.dumps({'actual_reset':True,'mock_smtp':True,'real_mail_attempts':0}))
