"""Independent round-03 real HTTP, exact integer/ISO boundary and third connection evidence."""
from pathlib import Path
import argparse, http.cookiejar, json, re, secrets, sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from urllib.request import Request, build_opener, HTTPCookieProcessor, ProxyHandler
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'review-output/round-03'; RUNTIME=ROOT/'runtime'
parser=argparse.ArgumentParser(); parser.add_argument('phase',choices=['pre','demo','development','restart']); parser.add_argument('--expected-ms',type=int); args=parser.parse_args()
base='http://127.0.0.1:'+('5141' if args.phase=='development' else '8041')
private=json.loads((RUNTIME/'private-login.json').read_text(encoding='utf-8')); assert private['fictional'] is True
class Client:
 def __init__(self): self.opener=build_opener(ProxyHandler({}),HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def request(self,path,body=None):
  headers={'Accept':'application/json'}
  if body is not None: headers|={'Content-Type':'application/json','X-CSRFToken':self.request('/api/auth/csrf')[1]['data']['csrf_token']}
  request=Request(base+path,headers=headers,data=None if body is None else json.dumps(body).encode())
  try: response=self.opener.open(request,timeout=12)
  except HTTPError as error: response=error
  with response:return response.status,json.load(response)
def actor(index):
 c=Client();assert c.request('/api/auth/login',{'identifier':private['accounts'][index]['login_name'],'password':private['password']})[0]==200;return c
head,member=actor(0),actor(1)
path=RUNTIME/('pre.sqlite3' if args.phase=='pre' else 'baseline.sqlite3')
def rows():
 with closing(sqlite3.connect(path)) as db:
  db.row_factory=sqlite3.Row; return [dict(r) for r in db.execute('SELECT * FROM servers ORDER BY id')]
def schema():
 with closing(sqlite3.connect(path)) as db:return db.execute('SELECT * FROM schema_migrations ORDER BY version').fetchall()
def iso(ms):return (datetime(1970,1,1,tzinfo=timezone.utc)+timedelta(milliseconds=ms)).isoformat(timespec='milliseconds').replace('+00:00','Z')
def decode(value):return (datetime.fromisoformat(value)-datetime(1970,1,1,tzinfo=timezone.utc))//timedelta(milliseconds=1)
before=rows(); migrations=schema(); name='独立复验HTTP '+args.phase+' '+secrets.token_hex(5); body={'name':name,'description':'虚构说明 A  B'}
status,created=head.request('/api/management/servers',body);assert status==201
saved=created['data']['server']; ms=next(r['updated_at'] for r in rows() if r['id']==saved['id']); reads=[]
for label,c in [('member',member),('management',head)]:
 code,response=c.request('/api/servers');assert code==200; selected=next(r for r in response['data']['servers'] if r['id']==saved['id']);reads.append({'actor':label,'status':code,'server':selected});assert selected==saved
stored=next(r for r in rows() if r['id']==saved['id']); duplicate=head.request('/api/management/servers',body|{'description':'不得覆盖'});assert duplicate[0]==409
for _ in range(3):assert member.request('/api/servers')[0]==200
assert rows()==before+[stored] and migrations==schema()
checks={'status_201':True,'two_200_equal':True,'db_integer':type(ms)is int,'duplicate_409_no_write':True,'reads_no_write':True,'other_objects_unchanged':True,'schema_history_unchanged':True}
contract=isinstance(saved['updated_at'],str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z',saved['updated_at']) is not None and decode(saved['updated_at'])==ms and saved['updated_at']==iso(ms)
checks['expected_contract_result']=contract==(args.phase!='pre')
if args.expected_ms is not None: checks['fixed_fictional_ms_exact']=ms==args.expected_ms
preserved=[]
if args.phase!='pre':
 for file in sorted(OUT.glob('http-*.json')):
  prior=json.loads(file.read_text());
  if prior['phase']=='pre':continue
  original=prior['third_connection'];current=next(r for r in before if r['id']==original['id']);assert current==original
  preserved.append({'prior_report':file.name,'id':current['id'],'unchanged':True,'stored_ms':current['updated_at']})
report={'at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'phase':args.phase,'fixed_fictional_ms':args.expected_ms,'actual_cross_day_execution':False,'code_source':'submission-fix-02/delivery-fix-02/source-before' if args.phase=='pre' else 'root fix-02','finding_id':'Y21-F03','event_id':'Y21-E03','request':{'method':'POST','path':'/api/management/servers','body':body},'create_response':{'status':status,'body':created},'reads':reads,'third_connection':stored,'database_path':str(path.relative_to(ROOT)),'schema_migrations':migrations,'expected_iso':iso(ms),'actual_type':type(saved['updated_at']).__name__,'iso_contract_satisfied':bool(contract),'duplicate':{'status':duplicate[0],'body':duplicate[1]},'preserved_previous_records':preserved,'checks':checks,'failed_checks':sum(not v for v in checks.values()),'human_acceptance':None}
file=OUT/('http-'+args.phase+'-'+secrets.token_hex(4)+'.json');file.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'phase':args.phase,'contract':bool(contract),'type':report['actual_type'],'failed':report['failed_checks'],'report':file.name}))
assert all(checks.values())
