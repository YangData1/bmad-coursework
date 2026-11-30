"""整合收口两段纯文字同步，留前像/精确指纹；不更新人工运行环境或主项目。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import csv
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT.parent / 'manual-session-01'
OUT = ROOT / 'evidence/integration/copy-closeout-01'
TARGET = 'frontend/src/views/AccountView.vue'

def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def manifest_at(root, names):
    result = []
    for name in names:
        source = (root / name).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise RuntimeError('清单路径缺失或越界：' + name)
        content = source.read_bytes()
        result.append({'path': name, 'bytes': len(content), 'sha256': digest(content)})
    return result

if OUT.exists():
    raise RuntimeError('本次交付目录已存在，不覆盖')
old_manifest = json.loads((MANUAL / 'PRODUCT-MANIFEST.json').read_text(encoding='utf-8-sig'))
standards = json.loads((MANUAL / 'STANDARD-MANIFEST.json').read_text(encoding='utf-8-sig'))
before = manifest_at(ROOT, [x['path'] for x in old_manifest])
assert len(before) == 134 and before == old_manifest
for item in standards:
    assert digest((ROOT / item['path']).read_bytes()) == item['sha256'], item['path']
source = ROOT / TARGET
original = source.read_bytes()
old_text = '当前可从管理入口审核成员申请、撤销普通成员资格；服务器管理、管理员任免和主管理员交接尚未交付。'
new_text = '可从管理入口审核成员申请、核对成员关联、撤销普通成员资格和新增服务器清单项。'
assert original.count(old_text.encode('utf-8')) == 2
replacement = original.replace(old_text.encode('utf-8'), new_text.encode('utf-8'))
OUT.mkdir(parents=True)
preimage = OUT / 'before' / TARGET
preimage.parent.mkdir(parents=True)
preimage.write_bytes(original)
(OUT / 'product-before-manifest.json').write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding='utf-8')
source.write_bytes(replacement)
after = manifest_at(ROOT, [x['path'] for x in old_manifest])
changes = [b['path'] for a, b in zip(before, after) if a != b]
assert changes == [TARGET]
for item in standards:
    assert digest((ROOT / item['path']).read_bytes()) == item['sha256'], item['path']
for item in after:
    destination = OUT / 'product-snapshot' / item['path']
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / item['path'], destination)
    assert digest(destination.read_bytes()) == item['sha256']
(OUT / 'product-manifest.json').write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding='utf-8')
(OUT / 'standards-manifest.json').write_text(json.dumps(standards, ensure_ascii=False, indent=2), encoding='utf-8')
old_lines = original.decode('utf-8').replace('\r\n', '\n').splitlines(keepends=True)
new_lines = replacement.decode('utf-8').replace('\r\n', '\n').splitlines(keepends=True)
diff = ''.join(difflib.unified_diff(old_lines, new_lines, fromfile='a/' + TARGET, tofile='b/' + TARGET))
(OUT / 'copy-only.review-LF.diff').write_bytes(diff.encode('utf-8'))
with (OUT / 'code-before-after.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=['path', 'before_bytes', 'after_bytes', 'before_sha256', 'after_sha256'])
    writer.writeheader()
    for a, b in zip(before, after):
        writer.writerow({'path': a['path'], 'before_bytes': a['bytes'], 'after_bytes': b['bytes'], 'before_sha256': a['sha256'], 'after_sha256': b['sha256']})

tooling = OUT / 'tooling'; tooling.mkdir()
for filename in ['empty-user.npmrc', 'empty-global.npmrc']:
    (tooling / filename).write_text('', encoding='utf-8')
env = os.environ.copy()
for key in list(env):
    if key.upper().startswith('SMTP_') or key.upper() in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTHONHOME', 'NODE_OPTIONS', 'NODE_PATH', 'NPM_TOKEN', 'NODE_AUTH_TOKEN'}:
        env.pop(key, None)
env.update(NPM_CONFIG_USERCONFIG=str(tooling / 'empty-user.npmrc'), NPM_CONFIG_GLOBALCONFIG=str(tooling / 'empty-global.npmrc'), NPM_CONFIG_CACHE=str(tooling / 'npm-cache'), NPM_CONFIG_UPDATE_NOTIFIER='false')
commands = []
for label, command in [('frontend-test', ['npm.cmd', 'test']), ('frontend-build', ['npm.cmd', 'run', 'build'])]:
    entry = {'label': label, 'command': command, 'cwd': str(ROOT / 'frontend'), 'started_at': now()}
    with (OUT / (label + '.log')).open('xb') as stream:
        result = subprocess.run(command, cwd=ROOT / 'frontend', env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=180)
    entry.update(ended_at=now(), exit_code=result.returncode, log=label + '.log')
    commands.append(entry)
    (OUT / 'commands.json').write_text(json.dumps(commands, ensure_ascii=False, indent=2), encoding='utf-8')
    if result.returncode:
        raise RuntimeError('保留本轮失败日志，停止交付：' + label)
assert manifest_at(ROOT, [x['path'] for x in after]) == after
for item in standards:
    assert digest((ROOT / item['path']).read_bytes()) == item['sha256']
test_log = (OUT / 'frontend-test.log').read_text(encoding='utf-8', errors='replace')
test_summary = {key: int(re.search(r'^(?:#|ℹ)\s+' + key + r'\s+(\d+)\s*$', test_log, re.MULTILINE).group(1)) for key in ['tests', 'pass', 'fail', 'skipped']}
report = {'completed_at': now(), 'scope': '整合收口同步两段已有能力说明，非规则变更或新业务', 'modified_product_paths': changes, 'old_text': old_text, 'new_text': new_text, 'before_product_count': len(before), 'after_product_count': len(after), 'other_product_files_identical': 133, 'standards_count': len(standards), 'standards_unchanged': True, 'frontend_test': test_summary, 'frontend_build_exit_code': commands[-1]['exit_code'], 'backend_rerun': False, 'backend_scope_reason': '后端/迁移/依赖均原字节保持，原独立证据接续；本轮不虚称重跑后端', 'manual_environment_updated': False, 'main_project_product_updated': False, 'independent_review': None, 'human_acceptance': None, 'accepted_points': 58, 'seven_day_observation_started': False, 'git_write': False}
(OUT / 'self-check.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
