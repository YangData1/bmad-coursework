"""修复交付审计，不运行产品或写Git索引；旧评审/开发快照不改写。"""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import re
import socket
import subprocess
import tempfile
import tomllib
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
SCRATCH=ROOT.parent/'_codex-course-reproduction-20261205-fix01'
CHECKOUT=SCRATCH/'checkout'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def delta(p,old):
    name=p.relative_to(ROOT).as_posix()
    return ''.join(difflib.unified_diff([l+'\n' for l in old.decode('utf-8-sig').splitlines()],
        [l+'\n' for l in p.read_text(encoding='utf-8-sig').splitlines()],fromfile='a/'+name if old else '/dev/null',tofile='b/'+name))


base=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==base['head']
assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip()==base['branch']
index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
index=index if index.is_absolute() else ROOT/index
assert sha(index)==base['index_sha256']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()
changed=[p for p,h in base['protected'].items() if sha(ROOT/p)!=h]
assert not changed,changed

code=['scripts/course_demo.py','scripts/build_frontend.mjs','frontend/package.json','backend/tests/test_course_demo.py']
for name in code:assert sha(ROOT/name)==sha(CHECKOUT/name),name
for p in [ROOT/'scripts/course_demo.py',ROOT/'backend/tests/test_course_demo.py',OUT/'session.py',Path(__file__)]:
    ast.parse(p.read_text(encoding='utf-8'))
for label in ['targeted-01','cold-targeted-01']:
    cases=list(ET.parse(OUT/f'{label}.xml').getroot().iter('testcase'))
    assert len(cases)==20 and all(not any(c.find(n)is not None for n in ['failure','error','skipped']) for c in cases)
for label in ['clone-01','checkout-01','install-python-01','install-node-01','cold-build-01','cold-targeted-01','cold-prepare-01',
              'RCD-01-rebuild-01','RCD-01-rebuilt-prepare','RCD-01-rebuilt-edge','final-canonical-build','final-canonical-prepare','final-normal-edge','final-restart-edge']:
    assert json.loads((OUT/f'{label}-command.json').read_text(encoding='utf-8'))['returncode']==0,label
for label in ['RCD-01-after-stale-serve','RCD-01-after-stale-prepare','final-port-conflict']:
    assert json.loads((OUT/f'{label}-command.json').read_text(encoding='utf-8'))['returncode']==1,label
for label in ['final-normal-edge','final-restart-edge']:
    v=json.loads((OUT/label/'results.json').read_text(encoding='utf-8'));assert v['passed'] and len(v['checks'])==4
assert json.loads((OUT/'rebuilt-edge/results.json').read_text(encoding='utf-8'))['visible_rebuilt_heading']=='修复回归新版登录页'
for port in [18561,18562]:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1);s.bind(('127.0.0.1',port))
runtime=SCRATCH/'最终 演示'
start=json.loads((OUT/'final-normal-start.json').read_text(encoding='utf-8'))
assert sha(runtime/'instance/app.sqlite3')==start['db_sha256']
stamp=json.loads((ROOT/'frontend/dist/course-build.json').read_text(encoding='utf-8'))
assert all(sha(ROOT/p)==h for p,h in stamp['inputs'].items())
assert all(sha(ROOT/p)==h for p,h in stamp['outputs'].items())
dist={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'frontend/dist').rglob('*') if p.is_file()}
assert len(dist)==4 and all(sha(CHECKOUT/p)==h for p,h in dist.items())
# 三个原业务产物仍与修前接受字节相同；第四文件仅为新来源记录。
old=json.loads((ROOT/'evidence/course-reproduction/run-01/delivery-manifest.json').read_text(encoding='utf-8'))
assert all(dist[p]==h for p,h in old['build_matches_accepted'].items())
spec=ROOT/'_bmad-output/implementation-artifacts/spec-portable-course-demo.md'
text=spec.read_text(encoding='utf-8')
before=(OUT/'before'/spec.relative_to(ROOT)).read_text(encoding='utf-8')
assert text.split('<frozen-after-approval',1)[1].split('</frozen-after-approval>',1)[0]==before.split('<frozen-after-approval',1)[1].split('</frozen-after-approval>',1)[0]
assert '\nstatus: in-review\n' in text

primary=code+['README.md','docs/course-demo.md',spec.relative_to(ROOT).as_posix(),
    'retrospective.md','evidence/course-delivery-audit/2026-12-05/requirements-checklist.md',
    'evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md']
fix='';full=''
for name in primary:
    p=ROOT/name;oldp=OUT/'before'/name
    fix+=delta(p,oldp.read_bytes() if oldp.exists() else b'')
    tracked=subprocess.run(['git','cat-file','-e',f'{base["head"]}:{name}'],cwd=ROOT,capture_output=True).returncode==0
    full+=delta(p,subprocess.check_output(['git','show',f'{base["head"]}:{name}'],cwd=ROOT) if tracked else b'')
(OUT/'fix-only.patch').write_text(fix,encoding='utf-8',newline='\n')
(OUT/'candidate-full.patch').write_text(full,encoding='utf-8',newline='\n')
with tempfile.NamedTemporaryFile(prefix='course-demo-fix-candidate-',suffix='.patch',delete=False,mode='w',encoding='utf-8',newline='\n') as f:
    f.write(full);temp=f.name
tracked=subprocess.check_output(['git','diff',base['head'],'--'],cwd=ROOT)
(OUT/'tracked-since-head.patch').write_bytes(tracked)

broken=[]
docs=[ROOT/'README.md',ROOT/'docs/course-demo.md',ROOT/'retrospective.md',spec,
    ROOT/'evidence/course-delivery-audit/2026-12-05/requirements-checklist.md',
    ROOT/'evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md']+list(OUT.glob('*.md'))
for p in docs:
    t=re.sub(r'^```[^\n]*\n.*?^```\s*$','',p.read_text(encoding='utf-8-sig'),flags=re.M|re.S)
    for link in re.findall(r'\]\(([^)]+)\)',t):
        value=link.split('#',1)[0].strip('<>')
        if value and '://' not in link and not(p.parent/value).exists() and value not in ['delivery-manifest.json','final-audit.json']:
            broken.append({'file':p.relative_to(ROOT).as_posix(),'link':link})
assert not broken,broken
check=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
assert check.returncode==0,check.stdout+check.stderr
secrets=[]
for folder in ['before-runtime','正常 演示','新版 演示','最终 演示']:
    path=SCRATCH/folder
    secrets.append(json.loads((path/'instance/fictional-credentials.json').read_text(encoding='utf-8'))['password'])
    cfg=tomllib.loads((path/'instance/config.toml').read_text(encoding='utf-8'))
    secrets.extend([cfg['SECRET_KEY'],cfg['OTP_HMAC_KEY']])
for p in OUT.rglob('*'):
    if p.is_file() and '__pycache__' not in p.parts and p.suffix in {'.py','.mjs','.md','.json','.log','.xml','.patch'}:
        data=p.read_text(encoding='utf-8-sig');assert not any(s in data for s in secrets),p.name
files=[ROOT/name for name in primary]+[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts
    and p.name not in ['delivery-manifest.json','final-audit.json']]
save('delivery-manifest.json',dict(head=base['head'],branch=base['branch'],status='in-review',
    files=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),size=p.stat().st_size) for p in files],
    source_files=code,build_files=dist,build_inputs=stamp['inputs'],fix_only='fix-only.patch',full_candidate='candidate-full.patch',
    full_tracked_since_head='tracked-since-head.patch',local_temp_candidate=temp,
    original_review_manifest='evidence/reviews/course-demo/round-01/reviewed-delivery-manifest.json',
    original_review_unchanged=True,issues={'RCD-01':'open;开发修复后待原评审复验','RCD-02':'open;开发修复后待原评审复验'},
    new_commit=False,independent_recheck=None,human_acceptance=None,recording_started=False,
    exclusions='全部本机虚构库/口令/配置/依赖/浏览器样本，完整本机JSONL，既有排除日志及三处缓存'))
save('final-audit.json',dict(passed=True,meaning='开发证据/保护核对，不关闭独立评审问题',
    protected_files_checked=len(base['protected']),protected_changes=changed,head_unchanged=True,index_unchanged=True,
    index_sha256=sha(index),original_review_and_run_01_unchanged=True,main_targeted=20,cold_targeted=20,counts_not_added=True,
    RCD_01_reproduced_and_development_retested=True,RCD_02_reproduced_and_development_retested=True,
    build_inputs_checked=len(stamp['inputs']),original_business_build_files_unchanged=3,new_build_record=1,
    source_and_test_match_final_cold_candidate=True,frozen_spec_unchanged=True,all_fix_services_stopped=True,
    ports_exclusive_free=[18561,18562],final_database_bytes_unchanged=True,broken_links=broken,secret_scan_passed=True,
    git_diff_check_passed=True,stage_commit_push=False,status='in-review',issues={'RCD-01':'open/P2','RCD-02':'open/P2'},
    independent_recheck=None,human_acceptance=None,recording_started=False,O26='open/root-cause-unknown',
    five_human_change_audit_unchanged=True,experiment_A='继续观察，实际共同截止及结算须待准备就绪后A明确确认；原7天方案保留'))
print(json.dumps(dict(passed=True,protected=len(base['protected']),files=len(files),main_tests=20,cold_tests=20,review='pending',temp_diff=temp),ensure_ascii=True))
