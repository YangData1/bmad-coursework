"""只读审计送审包；在系统临时目录重建补丁，不动主仓库索引。"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).parent/'delivery-audit.json'
if OUT.exists():
    raise RuntimeError('拒绝覆盖已有审计。')
D=ROOT/'evidence/reviews/1.2/delivery-01'
M=json.loads((D/'manifest.json').read_text(encoding='utf-8'))
git=lambda *args:subprocess.check_output(['git',*args],cwd=ROOT,stderr=subprocess.PIPE)
scratch=Path(tempfile.mkdtemp(prefix='review-1.2-reconstruct-'))
tracked=set(git('ls-files','-z').decode('utf-8').split('\0'))
for name in M['files']:
    if name in tracked:
        target=scratch/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(git('show',M['baseline_commit']+':'+name))
applied=subprocess.run(['git','apply','--binary','--whitespace=nowarn',str(D/'complete.patch')],cwd=scratch,capture_output=True)
if applied.returncode:
    raise RuntimeError(applied.stderr.decode('utf-8',errors='replace'))
raw_equal=[]; eol_only=[]; mismatch=[]; file_checks=[]
with zipfile.ZipFile(D/'review-input.zip') as z:
    for name in M['files']:
        expected=z.read('current/'+name)
        actual=(scratch/name).read_bytes()
        same=actual==expected
        normalized=actual.replace(b'\r\n',b'\n')==expected.replace(b'\r\n',b'\n')
        (raw_equal if same else eol_only if normalized else mismatch).append(name)
        suffix=Path(name).suffix
        kind=('旧派生封存' if '/developer-input-01/' in name else
              '产品源码' if name.startswith(('backend/app/','frontend/src/')) else
              '测试' if name.startswith(('backend/tests/','frontend/tests/')) else
              '验证工具' if name.startswith('scripts/') else
              '截图' if suffix=='.png' else '原始日志' if suffix=='.log' else
              '执行证据' if suffix=='.json' else '文档或度量')
        file_checks.append({'path':name,'sha256':M['files'][name],'kind':kind,
                            'patch_reconstruction':'exact' if same else 'git-text-eol-only' if normalized else 'MISMATCH'})
old=ROOT/'evidence/reviews/1.2/developer-input-01'
old_manifest=json.loads((old/'manifest.json').read_text(encoding='utf-8'))
with zipfile.ZipFile(old/'review-input.zip') as z:
    old_bad=[n for n,h in old_manifest['files'].items()
             if hashlib.sha256(z.read('current/'+n)).hexdigest()!=h]
log_checks=[]; json_checks=[]
for name in M['files']:
    p=ROOT/name
    if p.suffix=='.log':
        content=p.read_text(encoding='utf-8',errors='replace')
        matches=re.findall(r'[^\r\n]*(?:\d+ passed|\d+ failed|ℹ pass |ℹ fail |退出码：|built in|Traceback|AssertionError)[^\r\n]*',content)
        log_checks.append({'path':name,'results':matches[-6:]})
    elif p.suffix=='.json' and '/developer-input-01/' not in name:
        parsed=json.loads(p.read_text(encoding='utf-8-sig'))
        json_checks.append({'path':name,'top_level_keys':list(parsed) if isinstance(parsed,dict) else ['array'],
                            'recorded_code_state':parsed.get('code_state',parsed.get('state',parsed.get('status'))) if isinstance(parsed,dict) else None})
numstat=git('apply','--numstat','-z',str(D/'complete.patch')).decode('utf-8').split('\0')
entries=[s.split('\t',2) for s in numstat if s]
report={
 'input_manifest':'evidence/reviews/1.2/delivery-01/manifest.json',
 'baseline_commit':M['baseline_commit'],'patch_files':len(entries),
 'additions_text':sum(int(e[0]) for e in entries if e[0]!='-'),
 'deletions_text':sum(int(e[1]) for e in entries if e[1]!='-'),
 'binary_entries':sum(e[0]=='-' for e in entries),
 'patch_paths_match_manifest':{e[2] for e in entries}==set(M['files']),
 'scratch':str(scratch),'patch_apply_exit':applied.returncode,
 'raw_exact_count':len(raw_equal),'git_text_eol_only':eol_only,'mismatch':mismatch,
 'category_counts':dict(Counter(f['kind'] for f in file_checks)),
 'old_snapshot_count':len(old_manifest['files']),'old_snapshot_hash_mismatch':old_bad,
 'old_patch_hash_matches':hashlib.sha256((old/'complete.patch').read_bytes()).hexdigest()==old_manifest['patch_sha256'],
 'files':file_checks,'historical_logs':log_checks,'json_evidence':json_checks,
 'scope_note':'全部149个输入纳入；二进制/旧封存以摘要、ZIP和补丁重建验证；历史报告不替代本轮实测。',
}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in {'files','historical_logs','json_evidence'}},ensure_ascii=True,indent=2))
