"""修复取证器；仅本轮新虚构目录，不是交付运行工具。"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
SCRATCH=ROOT.parent/'_codex-course-reproduction-20261205-fix01'
CHECKOUT=SCRATCH/'checkout'


def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def env():
    value={k:v for k,v in os.environ.items() if not k.upper().startswith(('SMTP_','PYTHON','NPM_CONFIG_'))
        and k.upper() not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','COOKIE_SECURE','DB_BUSY_TIMEOUT_MS','UV_PROJECT_ENVIRONMENT','VIRTUAL_ENV'}}
    value.update(PYTHONIOENCODING='utf-8',PYTHONNOUSERSITE='1',UV_LINK_MODE='copy',
        NPM_CONFIG_USERCONFIG=str(SCRATCH/'empty-user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(SCRATCH/'empty-global.npmrc'),NPM_CONFIG_CACHE=str(SCRATCH/'npm-cache'))
    return value


def run(label,command,cwd=CHECKOUT,expected=0):
    assert not (OUT/f'{label}-command.json').exists(),'取证标签重复'
    command=list(map(str,command));start=datetime.now(timezone.utc).isoformat()
    r=subprocess.run(command,cwd=cwd,env=env(),capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=300)
    (OUT/f'{label}.log').write_text(r.stdout+r.stderr,encoding='utf-8')
    save(f'{label}-command.json',dict(command=command,cwd=str(cwd),started_at_utc=start,ended_at_utc=datetime.now(timezone.utc).isoformat(),returncode=r.returncode,expected=expected))
    print(label,r.returncode,flush=True)
    if expected is not None and r.returncode!=expected:raise RuntimeError(label+'未符合预期，保留原日志')
    return r


def hashes(path):
    return {p.relative_to(path).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in path.rglob('*') if p.is_file() and '__pycache__' not in p.parts}


def before():
    SCRATCH.mkdir(exist_ok=False)
    for name in ['empty-user.npmrc','empty-global.npmrc']:(SCRATCH/name).write_text('',encoding='utf-8')
    source=SCRATCH/'before-source';source.mkdir()
    for folder in ['backend/app','backend/migrations','frontend/src','frontend/dist']:
        shutil.copytree(ROOT/folder,source/folder,ignore=shutil.ignore_patterns('__pycache__'))
    for name in ['backend/manage.py','scripts/course_demo.py','frontend/index.html','frontend/package.json','frontend/package-lock.json','frontend/vite.config.js']:
        dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    python=ROOT/'.venv/Scripts/python.exe';runtime=SCRATCH/'before-runtime'
    run('before-prepare',[python,'-B','scripts/course_demo.py','prepare','--directory','../before-runtime'],source)
    # 只改新隔离源码的可见标题，保留改前及改后摘要。
    page=source/'frontend/src/views/LoginView.vue';old=page.read_bytes()
    changed=old.replace('>登录</h1>'.encode(),'>修复前可见新标题</h1>'.encode())
    assert old!=changed
    page.write_bytes(changed)
    db=runtime/'instance/app.sqlite3';db_before=hashlib.sha256(db.read_bytes()).hexdigest()
    probe="import importlib.util,sys;from pathlib import Path;s=importlib.util.spec_from_file_location('demo',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);v=m.validated(Path(sys.argv[2]));print(v['state'])"
    r=run('RCD-01-before',[python,'-B','-c',probe,source/'scripts/course_demo.py',runtime],source)
    save('RCD-01-before-result.json',dict(reproduced=True,source_sha256_before=hashlib.sha256(old).hexdigest(),source_sha256_after=hashlib.sha256(changed).hexdigest(),old_build_accepted=r.returncode==0,db_unchanged=hashlib.sha256(db.read_bytes()).hexdigest()==db_before))
    for kind in ['invalid-config','damaged-db','bad-metadata']:
        target=SCRATCH/('before-'+kind);shutil.copytree(runtime,target)
        if kind=='invalid-config':
            p=target/'instance/config.toml';text=p.read_text(encoding='utf-8');import re
            p.write_text(re.sub(r'SECRET_KEY = "[^"]+"','SECRET_KEY = "short"',text),encoding='utf-8')
        elif kind=='damaged-db':(target/'instance/app.sqlite3').write_bytes(b'fictional damaged database')
        else:(target/'course-demo.json').write_text('[]',encoding='utf-8')
        original=hashes(target)
        r=run('RCD-02-before-'+kind,[python,'-B','scripts/course_demo.py','serve','--directory',target,'--port','18561'],source,1)
        assert 'Traceback' in r.stderr
        save('RCD-02-before-'+kind+'-result.json',dict(reproduced=True,traceback=True,all_original_files_unchanged=hashes(target)==original))


def cold():
    base=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
    run('clone-01',['git','-c','core.autocrlf=false','-c','core.longpaths=true','clone','--no-hardlinks','--no-checkout',ROOT,CHECKOUT],SCRATCH)
    run('checkout-01',['git','-c','core.autocrlf=false','-c','core.longpaths=true','checkout','--detach',base['head']])
    assert not subprocess.check_output(['git','status','--porcelain=v1'],cwd=CHECKOUT).strip()
    overlay=['scripts/course_demo.py','scripts/build_frontend.mjs','backend/tests/test_course_demo.py','frontend/package.json','README.md','docs/course-demo.md']
    for name in overlay:
        target=CHECKOUT/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
    save('cold-overlay.json',dict(base=base['head'],clean_before_overlay=True,files={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in overlay},main_index_used=False))
    run('install-python-01',[shutil.which('uv'),'--no-config','sync','--frozen','--group','dev'])
    run('install-node-01',[shutil.which('npm.cmd'),'--prefix','frontend','ci'])
    run('cold-build-01',[shutil.which('npm.cmd'),'--prefix','frontend','run','build'])
    run('cold-targeted-01',[CHECKOUT/'.venv/Scripts/python.exe','-B','-m','pytest','backend/tests/test_course_demo.py','-vv','--junitxml='+str(OUT/'cold-targeted-01.xml')])
    run('cold-prepare-01',[CHECKOUT/'.venv/Scripts/python.exe','-B','scripts/course_demo.py','prepare','--directory','../正常 演示'])
    save('cold-result.json',dict(passed=True,scope='冷锁安装/构建/20专项/新目录prepare；非独立评审',runtime=str(SCRATCH/'正常 演示'),real_mail_attempts=0,independent_review=None))


def mutation():
    python=CHECKOUT/'.venv/Scripts/python.exe';runtime=SCRATCH/'正常 演示'
    page=CHECKOUT/'frontend/src/views/LoginView.vue';old=page.read_bytes()
    (SCRATCH/'original-login-view.bin').write_bytes(old)
    changed=old.replace('>登录</h1>'.encode(),'>修复回归新版登录页</h1>'.encode());assert changed!=old
    page.write_bytes(changed);beforehash=hashes(runtime)
    r=run('RCD-01-after-stale-serve',[python,'-B','scripts/course_demo.py','serve','--directory','../正常 演示','--port','18561'],expected=1)
    assert '旧构建' in r.stderr and 'npm.cmd --prefix frontend run build' in r.stderr and 'Traceback' not in r.stderr
    r=run('RCD-01-after-stale-prepare',[python,'-B','scripts/course_demo.py','prepare','--directory','../不得创建'],expected=1)
    assert not (SCRATCH/'不得创建').exists() and hashes(runtime)==beforehash
    save('RCD-01-after-stale-result.json',dict(stale_serve_refused=True,stale_prepare_refused=True,old_runtime_all_files_unchanged=True,source_sha256_before=hashlib.sha256(old).hexdigest(),source_sha256_after=hashlib.sha256(changed).hexdigest()))
    run('RCD-01-rebuild-01',[shutil.which('npm.cmd'),'--prefix','frontend','run','build'])
    run('RCD-01-rebuilt-prepare',[python,'-B','scripts/course_demo.py','prepare','--directory','../新版 演示'])
    # 新版源码与产物保留，后续在其上HTTP/浏览器核对新标题。


def restore():
    # 只恢复本轮隔离检出中的故障注入输入；原样本另存，不改主项目。
    page=CHECKOUT/'frontend/src/views/LoginView.vue'
    shutil.copytree(CHECKOUT/'frontend/dist',SCRATCH/'changed-build-preserved')
    (SCRATCH/'changed-login-view.bin').write_bytes(page.read_bytes())
    page.write_bytes((SCRATCH/'original-login-view.bin').read_bytes())
    run('final-canonical-build',[shutil.which('npm.cmd'),'--prefix','frontend','run','build'])
    run('final-canonical-prepare',[CHECKOUT/'.venv/Scripts/python.exe','-B','scripts/course_demo.py','prepare','--directory','../最终 演示'])
    assert hashes(ROOT/'frontend/dist')==hashes(CHECKOUT/'frontend/dist')
    save('final-build-match.json',dict(passed=True,dist_files=hashes(ROOT/'frontend/dist'),source_and_build_returned_to_main_candidate=True,changed_build_preserved_local=True))


if __name__=='__main__':
    {'before':before,'cold':cold,'mutation':mutation,'restore':restore}[sys.argv[1] if len(sys.argv)>1 else 'before']()
