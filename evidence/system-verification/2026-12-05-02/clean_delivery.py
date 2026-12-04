"""真实完整Git检出＋已评审未提交补丁重放，再从零装锁定依赖。"""
from batch import *
from runtime_checks import verify

candidate=safe(SCRATCH/'delivery-checkout')
env=clean_env()
def candidate_git(*args):return subprocess.check_output(['git','-C',str(candidate),'-c','core.autocrlf=false','-c','core.longpaths=true',*args],env=env)
if candidate.exists():
    if sys.argv[1:]!=['--resume-longpaths'] or not (OUT/'checkout-head-01-command.json').exists():raise RuntimeError('候选目录已存在，禁止覆盖重建绕过失败')
    assert json.loads((OUT/'checkout-head-01-command.json').read_text(encoding='utf-8'))['returncode']!=0
    assert not (OUT/'checkout-patch-01-command.json').exists()
    partial=candidate_git('status','--porcelain=v1')
    save(OUT/'checkout-failure-preserved.json',dict(first_failure='checkout-head-01.log',patch_not_applied=True,
        partial_status_sha256=hashlib.sha256(partial).hexdigest(),partial_status_lines=len(partial.splitlines()),
        retry='same disposable directory, checkout --force --detach same HEAD, per-command core.longpaths=true; no database or reviewed changes present'))
    run('checkout-head-02',['git','-C',candidate,'-c','core.autocrlf=false','-c','core.longpaths=true','checkout','--force','--detach',HEAD],SCRATCH)
else:
    run('checkout-clone-01',['git','-c','core.autocrlf=false','clone','--no-hardlinks','--no-checkout',ROOT,candidate],SCRATCH)
    run('checkout-head-01',['git','-C',candidate,'-c','core.autocrlf=false','-c','core.longpaths=true','checkout','--detach',HEAD],SCRATCH)
assert candidate_git('rev-parse','HEAD').decode().strip()==HEAD
assert candidate_git('status','--porcelain=v1')==b''
save(OUT/'checkout-clean-baseline.json',dict(observed_at=now(),head=HEAD,path=str(candidate),status='',actually_checked_out=True,has_fresh_venv=(candidate/'.venv').exists(),has_node_modules=(candidate/'frontend/node_modules').exists()))
assert not (candidate/'.venv').exists() and not (candidate/'frontend/node_modules').exists()
run('checkout-patch-check-01',['git','-C',candidate,'apply','--check',PATCH],candidate)
run('checkout-patch-01',['git','-C',candidate,'apply','--whitespace=nowarn',PATCH],candidate)
manifest=json.loads((OUT/'candidate-source-manifest.json').read_text(encoding='utf-8'))
matched=[]
for entry in manifest['files']:
    if entry['path'].startswith('frontend/dist/'):continue
    assert digest(candidate/entry['path'])==entry['sha256'],entry['path']
    matched.append(entry['path'])
status=candidate_git('status','--porcelain=v1').decode('utf-8')
expected=' M backend/tests/test_git_checkout.py\n?? backend/tests/test_git_checkout_isolation.py\n'
assert status==expected,status
save(OUT/'checkout-candidate.json',dict(observed_at=now(),base_commit=HEAD,patch_sha256=PATCH_HASH,
    candidate_status=status,source_files_matched=len(matched),source_manifest_sha256=digest(OUT/'candidate-source-manifest.json'),
    new_commit_created=False,main_project_index_used=False,has_fresh_venv=False,has_node_modules=False))
run('install-python-lock-01',[shutil.which('uv'),'--no-config','sync','--frozen','--group','dev','--python',sys._base_executable,'--no-python-downloads'],candidate)
run('install-node-lock-01',[shutil.which('npm.cmd'),'--prefix','frontend','ci','--no-audit','--no-fund'],candidate)
python=candidate/'.venv/Scripts/python.exe'
run('cold-build-01',[shutil.which('npm.cmd'),'--prefix','frontend','run','build'],candidate)
for entry in manifest['files']:
    if entry['path'].startswith('frontend/dist/'):assert digest(candidate/entry['path'])==entry['sha256']
save(OUT/'cold-build-match.json',dict(build_matches_accepted=True,build_files=[entry for entry in manifest['files'] if entry['path'].startswith('frontend/dist/')]))
run('cold-test-facilities-01',[python,'-B','-m','pytest','-p','no:cacheprovider','-vv','-s',
    '--basetemp',SCRATCH/'cold-pytest','--junitxml',OUT/'cold-test-facilities.xml',
    'backend/tests/test_git_checkout.py','backend/tests/test_git_checkout_isolation.py','backend/tests/test_migrations.py','backend/tests/test_test_isolation.py'],candidate)
run('cold-configure-01',[python,'-B','backend/manage.py','configure-local'],candidate)
run('cold-init-01',[python,'-B','backend/manage.py','init-db'],candidate)
run('cold-no-head-refused-01',[python,'-B','backend/manage.py','serve','--mode','demo','--port','8048'],candidate,expected=1)
run('cold-register-01',[python,'-B',OUT/'system_worker.py','register',candidate,OUT/'cold-register.json'],candidate)
run('cold-bootstrap-01',[python,'-B','backend/manage.py','bootstrap-head','--mode','bootstrap','--login','System_Head'],candidate,
    input_text='1\nSystemPlatform0\nSystemGroup0\nFictional clean checkout validation\ny\n')
run('cold-lifecycle-01',[python,'-B',OUT/'system_worker.py','lifecycle',candidate,OUT/'cold-lifecycle.json'],candidate)
verify(candidate,python,'cold-runtime',candidate/'instance/app.sqlite3',['demo','development'],OUT/'cold-lifecycle.json')
for entry in manifest['files']:
    assert digest(candidate/entry['path'])==entry['sha256'],entry['path']
save(OUT/'clean-delivery-results.json',dict(passed=True,base_commit=HEAD,patch_sha256=PATCH_HASH,
    source_and_build_files_matched=len(manifest['files']),candidate_status=candidate_git('status','--porcelain=v1').decode('utf-8'),
    latest_patch_included=True,new_venv_used=True,new_node_modules_used=True,full_checkout=True,
    lock_files_unchanged={p:digest(candidate/p) for p in ['uv.lock','frontend/package-lock.json']},
    modes=['demo','development'],each_mode_restarted=True,real_mail_attempts=0,personal_materials_used=False,
    independent_review=False,human_acceptance=None))
print('Full checkout + reviewed D22 overlay + frozen install + two modes/restarts passed.')
