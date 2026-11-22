"""本轮评审独立页面/API/第三连接复验；复用已审查的test/MockSMTP worker。"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_runtime import free_port, server, wait_url

out = HERE / 'idna'
out.mkdir(exist_ok=False)
env = {k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
env['PYTHONIOENCODING'] = 'utf-8'
with TemporaryDirectory(prefix='s11-review-retest-audit-') as directory:
    audit = Path(directory) / 'audit.json'
    port = free_port()
    # 此worker先APP_MODE=test分配临时文件库/MockSMTP，并阻断真实SMTP构造。
    command = [sys.executable, str(ROOT / 'evidence/reviews/1.1/fix-001/verify_idna.py'), '--worker', '--port', str(port), '--audit', str(audit)]
    with server(command, ROOT, env, out / 'server.log'):
        wait_url(f'http://127.0.0.1:{port}/api/system/status')
        result = subprocess.run([shutil.which('node'), str(HERE / 'verify_idna.mjs'), f'http://127.0.0.1:{port}', str(out)], cwd=ROOT, env=env, capture_output=True, encoding='utf-8', timeout=90)
        (out / 'browser.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        assert result.returncode == 0, '独立浏览器复验失败，详见browser.log'
        isolated = json.loads(audit.read_text('utf-8'))
        database = Path(isolated.pop('database_path'))
        assert isolated['mode'] == 'test' and isolated['transport'] == 'MockSMTP'
        assert isolated['csrf_enabled'] is True and isolated['real_smtp_attempts'] == 0
        db = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, autocommit=True)
        db.row_factory = sqlite3.Row
        try:
            db.execute('BEGIN')
            accounts = [dict(r) for r in db.execute('SELECT id,email,email_key,login_key,membership_status,management_role,created_at FROM accounts ORDER BY id')]
            flows = [dict(r) for r in db.execute('SELECT id,account_id,target_email,target_email_key,closed_at,current_generation FROM email_flows ORDER BY id')]
            challenges = [dict(r) for r in db.execute('SELECT flow_id,generation,send_state,consumed_at,invalidated_at,failed_attempts FROM email_challenges ORDER BY id')]
            db.execute('ROLLBACK')
        finally:
            db.close()
        assert len(accounts) == len(flows) == len(challenges) == isolated['mock_delivery_count'] == 7
        addresses = ['Test@例子。中国','ASCII@例子.中国','Fullwidth@例子．中国','Halfwidth@例子｡中国','A。B+Tag@例子。中国','A．B+Case@例子｡中国','Mixed@sub。例子．中国']
        expected_keys = [e.split('@')[0] + '@' + ('sub.' if i == 6 else '') + 'xn--fsqu00a.xn--fiqs8s' for i,e in enumerate(addresses)]
        for account, flow, challenge, address, key in zip(accounts, flows, challenges, addresses, expected_keys):
            assert account['email'] == flow['target_email'] == address
            assert account['email_key'] == flow['target_email_key'] == key
            assert account['id'] == flow['account_id']
            assert account['membership_status'] == 'none' and account['management_role'] == 'member'
            assert account['created_at'] == flow['closed_at'] == challenge['consumed_at']
            assert challenge['send_state'] == 'accepted' and challenge['invalidated_at'] is None and challenge['failed_attempts'] == 0
        report = {'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'result':'通过','isolation':isolated,'third_connection':{'accounts':accounts,'flows':flows,'challenges':challenges},'checks':['合法7项真实页面原样提交、API200、第二步显示trim后原地址并完成注册','四种域分隔符和混合域标签IDNA键符合预期','本地部分符号/大小写/加号原样保留','6项明显非法页面拒绝无start；3项非法标签API422','第三连接仅7个账号/flow/挑战，全部消费关闭且none/member，未增加非法输入结果'],'scope':'全部虚构地址，test临时文件库/MockSMTP；无真实SMTP，无真实账号访问，无A人工接受'}
        (out / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'result':report['result'],'mode':isolated['mode'],'real_smtp_attempts':isolated['real_smtp_attempts'],'completed_accounts':len(accounts),'mock_deliveries':isolated['mock_delivery_count']},ensure_ascii=False))
