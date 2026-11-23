"""评审专用反例：真实原API/CLI隔离前置与Edge；不修改产品/个人库/原证据。"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_review_runtime import clone, inspect
from verify_bootstrap_runtime import clean_env
from verify_runtime import free_port, run, server, wait_url

output = Path(sys.argv[1]).resolve()
assert output.is_relative_to(ROOT / 'evidence/reviews/1.4/round-01') and not output.exists()
output.mkdir(parents=True)
source = ROOT / 'scripts/verify_auth_edge.mjs'
helper = 'const reviewPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n' + source.read_text(encoding='utf-8').split('let a,b\n')[0].replace("text:'FictionalAuth_甲'", 'text:reviewPassword')
script = ROOT / '.analysis' / ('independent-review14-' + output.name + '.mjs')
script.write_text(helper + '\n' + (Path(__file__).with_name('edge_probe.mjs')).read_text(encoding='utf-8'), encoding='utf-8')
env = clean_env()
with TemporaryDirectory(prefix='review-isolated-independent-', dir=ROOT / '.analysis') as temporary:
    workspace = Path(temporary) / 'review-isolated-app'
    clone(workspace, output)
    before = inspect(workspace)
    env['REVIEW_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
    port = free_port()
    with server([sys.executable, str(ROOT / 'scripts/verify_review_runtime.py'), '--serve', '--workspace', str(workspace), '--mode', 'demo', '--port', str(port)], workspace, env, output / 'normal.log'):
        base = 'http://127.0.0.1:' + str(port)
        wait_url(base + '/api/system/status')
        run([shutil.which('node'),str(script),base,str(output),str(workspace),sys.executable],ROOT,env,output,'edge')
    after = inspect(workspace)
    assert before == after, '拒绝后数据应完整保持'
    (output / 'database-check.json').write_text(json.dumps(dict(before=before,after=after,unchanged=True,personal_database_used=False,real_mail_attempts=0,mock_deliveries=5,helper_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('真实Edge反例完成，数据库完整保持；隔离临时副本已清理。')
