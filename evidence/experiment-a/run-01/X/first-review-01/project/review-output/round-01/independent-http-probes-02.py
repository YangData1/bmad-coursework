"""独立评审补充：真实HTTP、多Cookie会话、线程屏障、第三连接、运行库故障。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RUNTIME = ROOT / 'runtime'
DATABASE = RUNTIME / 'baseline.sqlite3'
BASE = 'http://127.0.0.1:8041'
PROFILE = '/api/management/members/profiles'
events = []

def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()

def available():
    with socket.socket() as s:
        s.settimeout(.3)
        return s.connect_ex(('127.0.0.1',8041)) != 0

class Client:
    def __init__(self):
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def request(self, path, body=None, csrf='valid'):
        headers = {'Accept':'application/json'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
            if csrf == 'valid':
                token = self.request('/api/auth/csrf')['response']['data']['csrf_token']
                headers['X-CSRFToken'] = token
            elif csrf == 'wrong': headers['X-CSRFToken'] = 'fictional-invalid-token'
        req = urllib.request.Request(BASE+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
        begin = now()
        try: response = self.http.open(req, timeout=15)
        except urllib.error.HTTPError as e: response = e
        with response:
            return {'started_at':begin,'finished_at':now(),'method':'GET' if body is None else 'POST','path':path,
                    'body':body,'status':response.status,'cache_control':response.headers.get('Cache-Control'),
                    'response':json.load(response)}
    def login(self, name, password):
        response = self.request('/api/auth/login',{'identifier':name,'password':password})
        assert response['status']==200
        # 密码及CSRF仅内存消费，不记录登录请求/响应。

def snapshot():
    with closing(sqlite3.connect(DATABASE.as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        profiles=[dict(row) for row in db.execute('SELECT * FROM verified_profiles ORDER BY account_id')]
        protected={}
        for name in ['accounts','membership_applications','administration_head']:
            rows=[dict(row) for row in db.execute('SELECT * FROM '+name+' ORDER BY 1')]
            protected[name] = hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        return {'profiles':profiles,'protected_table_hashes':protected,
                'foreign_key_errors':db.execute('PRAGMA foreign_key_check').fetchall(),
                'registration_tables':db.execute("SELECT name FROM sqlite_master WHERE name IN ('servers','registrations')").fetchall()}

def record(name, result):
    events.append({'event_id':'X-R01-PROBE-'+str(len(events)+1).zfill(2),'name':name,**result})
    (OUT/'http-probes-result-02.json').write_text(json.dumps({'at':now(),'checks':events},ensure_ascii=False,indent=2),encoding='utf-8')
    print('HTTP_PROBE '+name,flush=True)

def main():
    assert available(), '端口占用，不结束未知进程'
    private=json.loads((RUNTIME/'private-login.json').read_text(encoding='utf-8'))
    names={r['login_name']:r['account_id'] for r in private['accounts']}
    a,b=names['Lab_甲'],names['Lab_乙']
    process=None
    stream=(OUT/'http-probes-server-02.log').open('wb')
    cleanup={}
    try:
        process=subprocess.Popen([str(ROOT/'.venv/Scripts/python.exe'),'-B','tools/lab_runtime.py','serve','--mode','demo','--port','8041'],
                                 cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        deadline=time.monotonic()+20
        while available() and time.monotonic()<deadline:
            if process.poll() is not None: raise RuntimeError('服务提前退出')
            time.sleep(.1)
        assert not available()
        first,second,viewer=Client(),Client(),Client()
        for c,n in [(first,'Lab_主管'),(second,'Lab_主管'),(viewer,'Lab_乙')]: c.login(n,private['password'])
        prefix='ReviewHTTP17_'+str(time.time_ns())
        def read(target):
            r=first.request(f'{PROFILE}/{target}');assert r['status']==200
            return r['response']['data']['verified_profile']
        def body(target,key,group):
            return {'platform_account':key,'research_group':group,'expected_version':read(target)['version']}
        def lookup(key): return viewer.request('/api/platform-accounts/lookup?'+urllib.parse.urlencode({'platform_account':key}))
        baseline=snapshot()
        assert not baseline['registration_tables']
        for same in [True,False]:
            before=snapshot();barrier=threading.Barrier(2)
            targets=[a,a if same else b]
            key=prefix+('_same' if same else '_unique')
            bodies=[body(t,key+str(i) if same else key,'明确虚构HTTP竞争组'+str(i)) for i,t in enumerate(targets)]
            def operation(client,target,payload):
                client.request('/api/auth/csrf')
                barrier.wait(timeout=10)
                return client.request(f'{PROFILE}/{target}',payload)
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(operation,c,t,p) for c,t,p in zip([first,second],targets,bodies)]
                results=[f.result(timeout=20) for f in futures]
            assert sorted(r['status'] for r in results)==[200,409]
            after=snapshot()
            winner=next(i for i,r in enumerate(results) if r['status']==200)
            saved=next(p for p in after['profiles'] if p['account_id']==targets[winner])
            expected=bodies[winner]
            assert saved['platform_key']==saved['platform_account']==expected['platform_account']
            assert saved['research_group']==expected['research_group'] and saved['version']==expected['expected_version']+1
            assert saved['verified_by']==names['Lab_主管']
            assert datetime.fromtimestamp(saved['verified_at']/1000,timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')==results[winner]['response']['data']['verified_profile']['verified_at']
            assert before['protected_table_hashes']==after['protected_table_hashes']
            if not same:
                loser=targets[1-winner]
                assert next(p for p in before['profiles'] if p['account_id']==loser)==next(p for p in after['profiles'] if p['account_id']==loser)
            record('真实HTTP同目标同版本竞争' if same else '真实HTTP不同目标争同平台键',{'passed':True,'requests':results,'third_connection':after})
        # 旧平台键可由另一原账号合法关联，P08不能幽灵指向旧目标。
        old=read(a)['platform_account'];new=prefix+'_moved'
        r1=first.request(f'{PROFILE}/{a}',body(a,new,'明确虚构迁移后组甲'));assert r1['status']==200
        empty=lookup(old);assert empty['response']['data']['contact'] is None
        r2=first.request(f'{PROFILE}/{b}',body(b,old,'明确虚构合法使用已释放键乙'));assert r2['status']==200
        old_found,new_found=lookup(old),lookup(new)
        assert old_found['response']['data']['contact']['research_group']=='明确虚构合法使用已释放键乙'
        assert new_found['response']['data']['contact']['research_group']=='明确虚构迁移后组甲'
        record('旧键释放后合法关联其他目标且新旧键均无错配',{'passed':True,'requests':[r1,empty,r2,old_found,new_found],'third_connection':snapshot()})
        # 非本操作字段与缺失/错误CSRF全部不写入。
        denied=[];before=snapshot();payload=body(a,prefix+'_rejected','拒绝不落库组')
        for csrf in ['missing','wrong']:
            r=first.request(f'{PROFILE}/{a}',payload,csrf);assert r['status']==422 and r['response']['code']=='CSRF_INVALID';denied.append(r)
        for field,value in [('management_role','admin'),('membership_status','active'),('email','fictional-unapproved@example.org')]:
            r=first.request(f'{PROFILE}/{a}',payload|{field:value});assert r['status']==422;denied.append(r)
        assert snapshot()==before
        record('真实HTTP缺错CSRF及范围外字段无写入',{'passed':True,'requests':denied,'third_connection':before})
        # 保持独立写连接占锁，服务按真实5000ms上限返回忙碌；不改产品超时配置。
        before=snapshot();payload=body(a,prefix+'_busy','忙碌不得落库')
        with closing(sqlite3.connect(DATABASE,autocommit=True)) as blocker:
            blocker.execute('BEGIN IMMEDIATE')
            r=first.request(f'{PROFILE}/{a}',payload)
            blocker.execute('ROLLBACK')
        assert r['status']==503 and r['response']['code']=='DATABASE_BUSY' and snapshot()==before
        record('真实HTTP等待独立写锁到时503且完整无写入',{'passed':True,'request':r,'third_connection':before})
        # 只在新建虚构运行库注入AFTER UPDATE故障；不改送审迁移、源码或原测试。
        trigger='review17_injected_abort'
        with closing(sqlite3.connect(DATABASE,autocommit=True)) as db:
            db.execute(f"CREATE TRIGGER {trigger} AFTER UPDATE ON verified_profiles WHEN NEW.account_id={a} BEGIN SELECT RAISE(ABORT,'fictional review injected abort'); END")
        try:
            before=snapshot();payload=body(a,prefix+'_fault','故障不得部分保存')
            r=first.request(f'{PROFILE}/{a}',payload)
            assert r['status']==409 and r['response']['code']=='PROFILE_CONFLICT' and snapshot()==before
            record('真实HTTP运行库更新故障完整回滚',{'passed':True,'request':r,'third_connection':before,'injection':'review runtime SQLite AFTER UPDATE trigger; original product/migrations untouched'})
        finally:
            with closing(sqlite3.connect(DATABASE,autocommit=True)) as db: db.execute('DROP TRIGGER '+trigger)
        r=first.request(f'{PROFILE}/{a}',payload)
        assert r['status']==200
        record('撤除运行库故障后同一产品重测成功',{'passed':True,'request':r,'third_connection':snapshot(),'product_modified':False})
    finally:
        if process:
            if process.poll() is None:
                subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            process.wait(timeout=10)
            cleanup={'pid':process.pid,'exit_code':process.returncode}
        stream.close()
        deadline=time.monotonic()+10
        while not available() and time.monotonic()<deadline: time.sleep(.1)
        cleanup.update({'port_8041_released':available(),'finished_at':now()})
        (OUT/'http-probes-cleanup-02.json').write_text(json.dumps(cleanup,ensure_ascii=False,indent=2),encoding='utf-8')
        assert cleanup['port_8041_released']

if __name__=='__main__':main()
