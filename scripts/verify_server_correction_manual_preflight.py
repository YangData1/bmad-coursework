"""本人验收前机器预检：新虚构环境、角色登录及启动/停止/重启；不代填人工。"""
import argparse
from http.cookiejar import CookieJar
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
from verify_runtime import ROOT,flags
from verify_bootstrap_runtime import clean_env
from verify_server_correction_runtime import state
from server_correction_manual import LOCATION,fingerprint,own_process


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    def command(action):
        r=subprocess.run([sys.executable,'scripts/server_correction_manual.py',action],cwd=ROOT,env=clean_env(),capture_output=True,text=True,encoding='utf-8',**flags())
        with (output/'commands.log').open('a',encoding='utf-8') as stream:stream.write(action+' exit='+str(r.returncode)+'\n'+r.stdout+r.stderr+'\n')
        assert r.returncode==0,action
    command('prepare');path=Path(json.loads(LOCATION.read_text(encoding='utf-8'))['workspace'])
    credentials=json.loads((path/'private-login.json').read_text(encoding='utf-8'));password=credentials['password']
    before=state(path);checks=[]
    def login(name,management):
        opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        def request(route,body=None):
            headers={}
            if body is not None:
                csrf=json.load(opener.open('http://127.0.0.1:8026/api/auth/csrf'))['data']['csrf_token']
                headers={'Content-Type':'application/json','X-CSRFToken':csrf}
            req=urllib.request.Request('http://127.0.0.1:8026/api/'+route,data=json.dumps(body).encode() if body is not None else None,headers=headers)
            with opener.open(req) as response:return json.load(response)['data']
        result=request('auth/login',dict(identifier=name,password=password))
        context=request('auth/context');assert context['permissions']['management'] is management
        assert context['permissions']['shared'] is True
        rows=request('management/servers' if management else 'servers')['servers'];assert len(rows)==4
        checks.append(dict(login_name=name,management=management,account_id=result['account']['account_id'],server_count=len(rows)))
    try:
        command('start')
        for name,management in [('Review_主管',True),('Review_甲',False),('Review_长资料',False),('Review_普通管理员',False)]:login(name,management)
        command('stop');assert own_process(path) is None
        command('start');login('Review_主管',True);assert state(path)==before
    finally:
        command('stop')
    assert own_process(path) is None
    for folder in ['backend/app','backend/migrations','frontend/dist']:assert fingerprint(ROOT,folder)==fingerprint(path,folder)
    (output/'result.json').write_text(json.dumps(dict(passed=True,workspace=str(path),checks=checks,source_and_build_match=True,
        restart_exact=True,process=None,before=before,after=state(path),human_checks=[],human_acceptance=None,real_mail_attempts=0,autodl_operations=0),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('2.6本人环境机器预检通过：4角色/两次启动、停止、重启与当前源码/构建匹配；服务已停止，人工结果空。')


if __name__=='__main__':main()
