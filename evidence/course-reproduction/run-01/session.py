"""本轮开发取证器；不作为评审机器运行入口。"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
SCRATCH = ROOT.parent / '_codex-course-reproduction-20261205-01'
CHECKOUT = SCRATCH / 'checkout'


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('SMTP_', 'PYTHON', 'NPM_CONFIG_'))
           and k.upper() not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','COOKIE_SECURE',
                               'DB_BUSY_TIMEOUT_MS','UV_PROJECT_ENVIRONMENT','VIRTUAL_ENV'}}
    env.update(PYTHONIOENCODING='utf-8', PYTHONNOUSERSITE='1', UV_LINK_MODE='copy',
               NPM_CONFIG_USERCONFIG=str(SCRATCH/'empty-user.npmrc'),
               NPM_CONFIG_GLOBALCONFIG=str(SCRATCH/'empty-global.npmrc'), NPM_CONFIG_CACHE=str(SCRATCH/'npm-cache'))
    return env


def run(label, command, cwd=CHECKOUT, expected=0, env=None):
    if (OUT/f'{label}-command.json').exists():
        raise RuntimeError('取证标签已存在，换新标签保留失败。')
    command = [str(c) for c in command]
    start = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=cwd, env=env or clean_env(), capture_output=True,
                            text=True, encoding='utf-8', errors='replace', timeout=300)
    (OUT/f'{label}.log').write_text(result.stdout+result.stderr, encoding='utf-8')
    save(f'{label}-command.json', dict(command=command,cwd=str(cwd),started_at_utc=start,
         ended_at_utc=datetime.now(timezone.utc).isoformat(),returncode=result.returncode,expected=expected))
    print(label, result.returncode, flush=True)
    if result.returncode != expected:
        raise RuntimeError(f'{label}失败；查看原日志，不覆盖重跑。')
    return result


def cold():
    SCRATCH.mkdir(exist_ok=False)
    for name in ['empty-user.npmrc','empty-global.npmrc']:
        (SCRATCH/name).write_text('',encoding='utf-8')
    base=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
    run('clone-01',['git','-c','core.autocrlf=false','-c','core.longpaths=true','clone','--no-hardlinks','--no-checkout',ROOT,CHECKOUT],SCRATCH)
    run('checkout-01',['git','-c','core.autocrlf=false','-c','core.longpaths=true','checkout','--detach',base['head']])
    status=subprocess.check_output(['git','status','--porcelain=v1'],cwd=CHECKOUT).decode('utf-8')
    assert not status
    assert not (CHECKOUT/'.venv').exists() and not (CHECKOUT/'frontend/node_modules').exists()
    overlay=['scripts/course_demo.py','backend/tests/test_course_demo.py','docs/course-demo.md','README.md']
    for name in overlay:
        dest=CHECKOUT/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    save('checkout-overlay.json',dict(head=base['head'],clean_before_overlay=True,
        overlay={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in overlay},
        status_after_overlay=subprocess.check_output(['git','status','--porcelain=v1'],cwd=CHECKOUT).decode('utf-8'),
        new_commit=False,main_index_used=False))
    run('install-python-01',[shutil.which('uv'),'--no-config','sync','--frozen','--group','dev'])
    run('install-node-01',[shutil.which('npm.cmd'),'--prefix','frontend','ci'])
    run('build-01',[shutil.which('npm.cmd'),'--prefix','frontend','run','build'])
    python=CHECKOUT/'.venv/Scripts/python.exe'
    run('cold-targeted-01',[python,'-B','-m','pytest','backend/tests/test_course_demo.py','-vv','--junitxml='+str(OUT/'cold-targeted-01.xml')])
    run('prepare-01',[python,'-B','scripts/course_demo.py','prepare','--directory','../演示 data'])
    save('cold-stage.json',dict(passed=True,checkout=str(CHECKOUT),runtime=str(SCRATCH/'演示 data'),
         new_python_environment=True,new_node_modules=True,personal_materials_used=False,
         real_mail_attempts=0,product_full_suites_rerun=False,independent_review=None,human_acceptance=None))


if __name__=='__main__':
    cold()
