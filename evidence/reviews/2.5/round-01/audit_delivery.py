"""Read-only delivery verification; writes only this review's evidence."""
from pathlib import Path
import hashlib
import difflib
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DELIVERY = ROOT / 'evidence/acceptance/2.5/delivery'

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    manifest = json.loads((DELIVERY / 'manifest.json').read_text(encoding='utf-8'))
    checks = []
    for group in ['source_files', 'build_files', 'changes', 'protected']:
        for item in manifest[group]:
            path = ROOT / item['path']
            checks.append(dict(group=group, path=item['path'], match=path.is_file() and digest(path)==item['sha256']))
    for name, expected in manifest['patches'].items():
        checks.append(dict(group='patches', path=name, match=digest(DELIVERY/name)==expected))
    evidence = json.loads((DELIVERY/'evidence-manifest.json').read_text(encoding='utf-8'))
    for item in evidence:
        path=ROOT/item['path']
        checks.append(dict(group='evidence',path=item['path'],match=path.is_file() and digest(path)==item['sha256']))
    tracked=set(git('diff','--name-only',manifest['baseline']).decode('utf-8').splitlines())
    untracked=set(git('ls-files','--others','--exclude-standard').decode('utf-8').splitlines())
    changed=tracked|untracked
    known={item['path'] for item in manifest['changes']}
    unexplained=sorted(p for p in changed-known if not p.startswith(('evidence/acceptance/2.5/','evidence/reviews/2.5/round-01/','evidence/reviews/2.4/round-01/empty-npm-config/cache/')))
    for name, sources in [('source.patch', sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))),
                          ('documents.patch',sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/')))]:
        result=[]
        for p in sources:
            old=git('show',manifest['baseline']+':'+p).decode('utf-8').replace('\r\n','\n') if p in tracked else ''
            new=(ROOT/p).read_text(encoding='utf-8')
            result.append('diff --git a/'+p+' b/'+p+'\n')
            result.extend(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+p if p in tracked else '/dev/null',tofile='b/'+p,n=3))
        checks.append(dict(group='regenerated_patch',path=name,match=''.join(result)==(DELIVERY/name).read_text(encoding='utf-8')))
    approval=json.loads((ROOT/'evidence/acceptance/2.5/spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    checks.append(dict(group='approval',path=approval['spec'],match=hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']))
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute():index=ROOT/index
    with tempfile.NamedTemporaryFile(prefix='independent-story-2-5-',suffix='.patch',delete=False) as stream:
        stream.write((DELIVERY/'source.patch').read_bytes());temp_diff=stream.name
    result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=git('rev-parse','HEAD').decode().strip(),branch=git('branch','--show-current').decode().strip(),index_sha256=digest(index),index_match=digest(index)==manifest['git_index_sha256'],cached_diff_empty=not git('diff','--cached').strip(),unexplained=unexplained,checks=checks,failures=[x for x in checks if not x['match']],source_diff=temp_diff,source_lines=len((DELIVERY/'source.patch').read_text(encoding='utf-8').splitlines()),source_files=[x['path'] for x in manifest['changes'] if x['path'].startswith(('backend/','frontend/','scripts/'))])
    (OUT/'delivery-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'initial-status.txt').write_bytes(git('status','--short','--untracked-files=all'))
    print(json.dumps({k:v for k,v in result.items() if k not in ['checks','source_files']},ensure_ascii=False))

if __name__=='__main__':main()
