"""Verify delivered input bytes, old evidence, and precise before/after patch."""
from datetime import datetime, timezone, timedelta
import hashlib, json, re, subprocess, sys
from importlib.metadata import version
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
BASE='49c0d668d1ad6ad13bc99ae3f665d8616e708598'
def digest(raw): return hashlib.sha256(raw).hexdigest()
def fp(path):
    raw=(ROOT/path).read_bytes();return dict(path=path,bytes=len(raw),sha256=digest(raw))
def verify_rows(rows):
    mismatches=[]
    for row in rows:
        actual=fp(row['path'])
        if actual['bytes']!=row['bytes'] or actual['sha256']!=row['sha256']:mismatches.append({'expected':row,'actual':actual})
    assert not mismatches,mismatches
    return len(rows)
def check_patch(patch_path, before_base=None):
    patches=(ROOT/patch_path).read_text(encoding='utf-8')
    checks=[]
    for section in re.split(r'^diff --git ',patches,flags=re.M)[1:]:
        lines=section.splitlines(keepends=True);path=lines[0].rstrip('\n').split(' b/',1)[1]
        new=any(l.startswith('new file mode') for l in lines[:4])
        if new:original=[]
        elif before_base:original=(ROOT/before_base/path).read_text(encoding='utf-8').splitlines(keepends=True)
        else:original=subprocess.check_output(['git','show',f'{BASE}:{path}'],cwd=ROOT).decode('utf-8').splitlines(keepends=True)
        reconstructed=[];cursor=0;i=0;added=0;removed=0
        while i<len(lines):
            m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',lines[i])
            if not m:i+=1;continue
            target=int(m[1])-1 if int(m[2] or '1') else int(m[1])
            reconstructed.extend(original[cursor:target]);cursor=target;i+=1
            while i<len(lines) and not lines[i].startswith('@@ '):
                line=lines[i];i+=1
                if line.startswith('\\ No newline'):continue
                if line.startswith(' '):
                    assert original[cursor].rstrip('\r\n')==line[1:].rstrip('\r\n'),path
                    reconstructed.append(line[1:]);cursor+=1
                elif line.startswith('-'):
                    assert original[cursor].rstrip('\r\n')==line[1:].rstrip('\r\n'),path
                    cursor+=1;removed+=1
                elif line.startswith('+'):reconstructed.append(line[1:]);added+=1
        reconstructed.extend(original[cursor:])
        assert ''.join(reconstructed).replace('\r\n','\n')==(ROOT/path).read_text(encoding='utf-8').replace('\r\n','\n'),path
        checks.append(dict(path=path,added=added,removed=removed,matches_worktree=True))
    return checks

def main():
    baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
    delivery=json.loads((ROOT/'evidence/reviews/1.3/fix-001/delivery/manifest.json').read_text(encoding='utf-8'))
    total=verify_rows(delivery['files']+delivery['derived'])
    listed={r['path'] for r in delivery['files']+delivery['derived']}|{'evidence/reviews/1.3/fix-001/delivery/manifest.json'}
    assert set(baseline['current_changed_files'])==listed
    original=json.loads((ROOT/'evidence/reviews/1.3/round-01/baseline.json').read_text(encoding='utf-8'))
    source_changes=[r['path'] for r in original['source_fingerprints'] if fp(r['path'])['sha256']!=r['sha256']]
    assert set(source_changes)=={'frontend/src/membership.js','frontend/tests/membership.test.js'}
    originals=json.loads((ROOT/'evidence/reviews/1.3/round-01/files.json').read_text(encoding='utf-8'))
    original_count=verify_rows(originals['files'])
    before=ROOT/'evidence/reviews/1.3/fix-001/before-sources'
    before_rows=[]
    for path in source_changes:
        expected=next(r for r in original['source_fingerprints'] if r['path']==path)
        assert digest((before/path).read_bytes())==expected['sha256']
        before_rows.append(dict(path=path,before_sha256=expected['sha256'],current=fp(path)))
    preflight=json.loads((ROOT/'evidence/reviews/1.3/fix-001/preflight.json').read_text(encoding='utf-8'))
    assert all(fp(p)['sha256']==h for p,h in preflight['protected'].items())
    snapshots={p:fp(p) for p in baseline['current_changed_files']}
    inputs=['AGENTS.md','_bmad-output/project-context.md','_bmad-output/planning-artifacts/epics.md','_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md','_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md','_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md','evidence/metrics-protocol.md','evidence/acceptance/1.3/manual-acceptance.md','_bmad-output/implementation-artifacts/sprint-status.yaml','uv.lock','frontend/package-lock.json']
    result={'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'delivery_files_verified':total,'unlisted_worktree_changes':[],'original_round_01_files_verified':original_count,'all_previous_round_files_preserved':True,'compared_original_source_files':len(original['source_fingerprints']),'changed_original_sources':source_changes,'new_fix_source_paths':['scripts/verify_membership_feedback.py','scripts/verify_membership_feedback.mjs'],'before_current_sources':before_rows,'fix_only_patch':check_patch('evidence/reviews/1.3/fix-001/fix-only.patch','evidence/reviews/1.3/fix-001/before-sources'),'full_story_source_patch':check_patch('evidence/reviews/1.3/fix-001/delivery/source.patch'),'protected_count':len(preflight['protected']),'protected_fingerprints':preflight['protected'],'inputs':[fp(p) for p in inputs],'immutable_input_fingerprints':list(snapshots.values()),'environment':{'python':sys.version,'sqlite':__import__('sqlite3').sqlite_version,'packages':{p:version(p) for p in ['Flask','Werkzeug','Flask-WTF','waitress','pytest']},'node':subprocess.check_output(['node','--version'],text=True).strip(),'frontend':{p:json.loads((ROOT/'frontend/node_modules'/p/'package.json').read_text(encoding='utf-8'))['version'] for p in ['vue','vue-router','vite','@vitejs/plugin-vue']}}}
    (OUT/'input-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['delivery_files_verified','original_round_01_files_verified','changed_original_sources','protected_count']},ensure_ascii=False))
if __name__=='__main__':main()
