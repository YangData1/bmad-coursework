"""本次文档/来源/保护及交付范围审计；不运行产品、不写Git索引。"""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os
import re
import socket
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
SCRATCH = ROOT.parent / '_codex-course-reproduction-20261205-01'
CHECKOUT = SCRATCH / 'checkout'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def patch_for(path, before=None):
    name = path.relative_to(ROOT).as_posix()
    raw = path.read_bytes()
    assert b'\x00' not in raw, name
    if before is None:
        tracked = subprocess.run(['git', 'cat-file', '-e', f'{baseline["head"]}:{name}'], cwd=ROOT, capture_output=True).returncode == 0
        before = subprocess.check_output(['git', 'show', f'{baseline["head"]}:{name}'], cwd=ROOT) if tracked else b''
    old = [line+'\n' for line in before.decode('utf-8-sig').splitlines()]
    new = [line+'\n' for line in raw.decode('utf-8-sig').splitlines()]
    return ''.join(difflib.unified_diff(old, new, fromfile='a/'+name if before else '/dev/null', tofile='b/'+name))


baseline = json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert head == baseline['head']
assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip() == baseline['branch']
changed = [p for p,h in baseline['protected'].items() if sha(ROOT/p) != h]
assert not changed, changed
index = Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
index = index if index.is_absolute() else ROOT/index
assert sha(index) == baseline['index_sha256']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()

spec = ROOT/'_bmad-output/implementation-artifacts/spec-portable-course-demo.md'
content = spec.read_text(encoding='utf-8')
frozen = content.split('<frozen-after-approval',1)[1].split('</frozen-after-approval>',1)[0]
assert hashlib.sha256(frozen.encode()).hexdigest() == baseline['approved_frozen_sha256']
assert '\nstatus: in-review\n' in content
assert '- [ ]' not in content

for p in [ROOT/'scripts/course_demo.py',ROOT/'backend/tests/test_course_demo.py',OUT/'session.py',Path(__file__)]:
    ast.parse(p.read_text(encoding='utf-8'))
for stem in ['targeted-03','cold-targeted-01']:
    cases = list(ET.parse(OUT/f'{stem}.xml').getroot().iter('testcase'))
    assert len(cases) == 12
    assert all(not any(c.find(x) is not None for x in ['error','failure','skipped']) for c in cases)
overlay = json.loads((OUT/'checkout-overlay.json').read_text(encoding='utf-8'))['overlay']
for name in ['scripts/course_demo.py','backend/tests/test_course_demo.py']:
    assert sha(ROOT/name) == sha(CHECKOUT/name) == overlay[name]
dist = {p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'frontend/dist').rglob('*') if p.is_file()}
assert len(dist) == 3 and all(sha(CHECKOUT/p) == h for p,h in dist.items())
runtime = SCRATCH/'演示 data'
start = json.loads((OUT/'runtime-start-01.json').read_text(encoding='utf-8'))
assert sha(runtime/'instance/app.sqlite3') == start['database_sha256']
for port in [8000,8001]:
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        sock.bind(('127.0.0.1',port))

for name in ['clone-01','checkout-01','install-python-01','install-node-01','build-01','cold-targeted-01','prepare-01','edge-first-02','edge-restart-01']:
    assert json.loads((OUT/f'{name}-command.json').read_text(encoding='utf-8'))['returncode'] == 0
assert json.loads((OUT/'occupied-port-01-command.json').read_text(encoding='utf-8'))['returncode'] == 1
for name in ['edge-first-02','edge-restart-01']:
    data = json.loads((OUT/name/'results.json').read_text(encoding='utf-8'))
    assert data['passed'] and len(data['checks']) == 4

primary = ['scripts/course_demo.py','backend/tests/test_course_demo.py','docs/course-demo.md',
           '_bmad-output/implementation-artifacts/spec-portable-course-demo.md','README.md',
           'evidence/course-delivery-audit/2026-12-05/requirements-checklist.md']
source_patch = ''.join(patch_for(ROOT/name, (OUT/'before-README.md').read_bytes() if name=='README.md' else None) for name in primary)
(OUT/'delivery-source.patch').write_text(source_patch,encoding='utf-8',newline='\n')

docs = [ROOT/'README.md',ROOT/'docs/course-demo.md',spec] + [p for p in OUT.glob('*.md')
    if p.name not in {'before-README.md','approved-spec.md'}]
broken=[]
for p in docs:
    text = re.sub(r'^```[^\n]*\n.*?^```\s*$', '',p.read_text(encoding='utf-8-sig'),flags=re.M|re.S)
    for target in re.findall(r'\]\(([^)]+)\)',text):
        path=target.split('#',1)[0].strip('<>')
        if path and '://' not in target and not (p.parent/path).exists():
            # 生成文件在本次审计末尾写入。
            if path not in ['delivery-manifest.json','final-audit.json']:
                broken.append({'file':p.relative_to(ROOT).as_posix(),'target':target})
assert not broken,broken

# 禁止将虚构口令/配置秘密混入取证文件；只读取本轮新建的虚构配置。
import tomllib
private = json.loads((runtime/'instance/fictional-credentials.json').read_text(encoding='utf-8'))
config = tomllib.loads((runtime/'instance/config.toml').read_text(encoding='utf-8'))
secret_values = [private['password'],config['SECRET_KEY'],config['OTP_HMAC_KEY']]
for p in OUT.rglob('*'):
    if p.is_file() and '__pycache__' not in p.parts and p.suffix in {'.py','.mjs','.md','.txt','.log','.json','.xml','.patch'}:
        raw=p.read_text(encoding='utf-8-sig')
        assert not any(value in raw for value in secret_values),p.name

check = subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
assert check.returncode == 0,check.stdout+check.stderr

# 完整工作区文本差异；排除用户明确保留但不交付的原日志/三处缓存。
excluded = ['evidence/acceptance/2.7/backend-target-01.log',
    'evidence/reviews/2.4/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-02/empty-npm-config/cache/']
untracked = subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode('utf-8').split('\x00')
pending=[]
newpatch=[]
derived={f'evidence/course-reproduction/run-01/{name}' for name in
         ['delivery-source.patch','delivery-manifest.json','final-audit.json','worktree-diff-index.json']}
for name in untracked:
    if not name or any(name==x or name.startswith(x) for x in excluded):continue
    if name in derived:continue
    p=ROOT/name
    raw=p.read_bytes()
    try:
        raw.decode('utf-8-sig')
        istext = b'\x00' not in raw
    except UnicodeDecodeError:
        istext = False
    pending.append({'path':name,'sha256':sha(p),'size':len(raw),'text':istext})
    if istext:
        newpatch.append(patch_for(p,b''))
full=subprocess.check_output(['git','diff',head,'--'],cwd=ROOT).decode('utf-8')+'\n'+''.join(newpatch)
with tempfile.NamedTemporaryFile(prefix='course-demo-full-worktree-',suffix='.patch',delete=False,mode='w',encoding='utf-8',newline='\n') as temp:
    temp.write(full); tempname=temp.name
save('worktree-diff-index.json',{'full_text_diff_local_temp':tempname,'sha256':hashlib.sha256(full.encode()).hexdigest(),
    'bytes':len(full.encode()),'excluded_local_only':excluded,'all_nonexcluded_untracked':pending,
    'derived_files_not_recursively_embedded':sorted(derived),
    'binary_files':'原文件按清单哈希核对，不嵌入文本差异。','git_index_modified':False,
    'preexisting_scope':'收尾/课程审计未提交文档同时列明；不将其误称本工具新增业务。'})
deliverables=[ROOT/name for name in primary]+[p for p in OUT.rglob('*') if p.is_file()
    and '__pycache__' not in p.parts and p.suffix not in {'.pyc','.pyo'}
    and p.name not in {'delivery-manifest.json','final-audit.json'}]
save('delivery-manifest.json',{'head':head,'branch':baseline['branch'],'status':'in-review','files':[
    {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'size':p.stat().st_size} for p in deliverables],
    'main_source_changes':['scripts/course_demo.py','backend/tests/test_course_demo.py'],
    'source_and_test_identical_to_cold_run':True,'readme_docs_only_after_cold_run':True,
    'build_matches_accepted':dist,'full_worktree_diff_index':'worktree-diff-index.json',
    'independent_review':None,'human_acceptance':None,'stage_commit_push':False,
    'excluded':'隔离运行目录全部、个人材料、完整聊天JSONL、既有原日志/三处npm缓存不交付。'})
save('final-audit.json',{'passed':True,'meaning':'开发保护/来源/证据核对，不是独立评审通过。',
    'protected_files_checked':len(baseline['protected']),'protected_changes':changed,
    'index_unchanged':True,'index_sha256':sha(index),'head_unchanged':True,'frozen_spec_unchanged':True,
    'main_test_cases_passed':12,'cold_test_cases_passed':12,'counts_not_added':True,
    'runtime_edge_four_accounts_twice':True,'runtime_database_bytes_unchanged':True,'all_services_stopped':True,
    'exclusive_ports_free':[8000,8001],'source_and_test_match_cold_candidate':True,
    'accepted_build_files_match':3,'broken_links':broken,'current_virtual_secrets_absent_from_evidence_text':True,
    'git_diff_check_passed':True,'stage_commit_push':False,'status':'in-review',
    'independent_review':None,'human_acceptance':None,'recording_started':False,
    'five_human_change_scoring_fully_satisfied_claimed':False,'O26':'open/root-cause-unknown','experiment_A_closed':False})
print(json.dumps({'passed':True,'protected':len(baseline['protected']),'deliverables':len(deliverables),
                  'temp_diff':tempname,'temp_diff_bytes':len(full.encode()),'status':'in-review'},ensure_ascii=True))
