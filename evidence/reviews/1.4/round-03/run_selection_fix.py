"""004开发修复定向验证；仅 .analysis 隔离原API/真实CLI，另存两模式证据。"""
from datetime import datetime,timezone,timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_review_runtime import clone,inspect
from verify_bootstrap_runtime import clean_env
from verify_runtime import free_port,run,server,wait_url

output=Path(sys.argv[1]).resolve()
assert output.is_relative_to(ROOT/'evidence/reviews/1.4/round-03') and not output.exists()
output.mkdir(parents=True)
helper=ROOT/'scripts/verify_auth_edge.mjs'
prefix='const reviewPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n'+helper.read_text(encoding='utf-8').split('let a,b\n')[0].replace("text:'FictionalAuth_甲'",'text:reviewPassword')
before_fix='--expect-before' in sys.argv[2:]
probe=ROOT/'evidence/reviews/1.4/round-02/selection-probe.mjs' if before_fix else Path(__file__).with_name('selection-fix-probe.mjs')
generated=ROOT/'.analysis'/f'independent-selection-{time.time_ns()}.mjs'
generated.write_text(prefix+'\n'+probe.read_text(encoding='utf-8'),encoding='utf-8')
states=[]
for mode in ['demo','development']:
 local=output/mode;local.mkdir();env=clean_env()
 with TemporaryDirectory(prefix='review-isolated-selection-',dir=ROOT/'.analysis') as temporary:
  workspace=Path(temporary)/'review-isolated-app';clone(workspace,local);before=inspect(workspace)
  env['REVIEW_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
  port=free_port()
  with server([sys.executable,str(ROOT/'scripts/verify_review_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)],workspace,env,local/'normal.log'):
   base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
   command=[shutil.which('node'),str(generated),base,str(local/'edge'),str(workspace),sys.executable]
   if mode=='development':
    vite_port=free_port();env['BACKEND_PORT']=str(port)
    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
     command[2]=f'http://127.0.0.1:{vite_port}';wait_url(command[2]);run(command,ROOT,env,local,'edge')
   else:run(command,ROOT,env,local,'edge')
  after=inspect(workspace)
  assert before['accounts']==after['accounts'] and before['profiles']==after['profiles'] and before['head']==after['head']
  assert after['applications'][1]['version']==4 and after['applications'][1]['status']=='rejected'
  assert after['applications'][1]['proposed_platform_account']=='IndependentCorrectedPlatform14'
  assert after['applications'][1]['reason']==('独立复验：仅针对原平台资料的旧审核草稿；补正后不得自动沿用。' if before_fix else '明确虚构：已重新核对补正后的新平台及新课题组，请补充新的归属证明。')
  states.append(dict(mode=mode,before=before,after=after,third_connection_checked=True))
(output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),outcome='reproduced-before-fix' if before_fix else 'developer-check-passed',modes=states,personal_database_used=False,real_mail_attempts=0,mock_deliveries=10,independent_recheck=False,human_acceptance=None,sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in [helper,probe,Path(__file__)]}),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('两模式开发检查结束；修前为反例复现，修后为草稿版本保护与手动新核对保存。详见results.json。')
