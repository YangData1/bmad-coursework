"""Reconstruct cumulative and repair patches; preserve all original evidence."""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
FIX = ROOT / 'evidence/reviews/3.1/fix-001'
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
norm = lambda b: b.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    m, b = read(FIX / 'delivery/manifest.json'), read(FIX / 'before-state.json')
    e = read(FIX / 'delivery/evidence-manifest.json')
    old = read(ROOT / 'evidence/acceptance/3.1/baseline.json')
    original = read(ROOT / 'evidence/acceptance/3.1/delivery/manifest.json')
    bad = []
    for group in ['source_files', 'build_files', 'changes', 'fix_sources', 'fix_documents']:
        for x in m[group]:
            p = ROOT / x['path']
            if not p.is_file() or p.stat().st_size != x['size'] or sha(p) != x['sha256']:
                bad.append((group, x['path']))
    for x in e:
        p = ROOT / x['path']
        if not p.is_file() or p.stat().st_size != x['size'] or sha(p) != x['sha256']:
            bad.append(('fix_evidence', x['path']))
    for group, items in [('preserved', b['protected_files']), ('excluded', old['existing_untracked_sha256'])]:
        for n, h in items.items():
            if sha(ROOT / n) != h: bad.append((group, n))
    assert sha(FIX / 'before-state.json') == m['before_state_sha256']
    approval = read(ROOT / 'evidence/acceptance/3.1/spec-approval.json')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', (ROOT / approval['spec']).read_text(encoding='utf-8')).group()
    frozen_matches = hashlib.sha256(frozen.encode()).hexdigest() == approval['frozen_block_sha256']
    prefixes = read(FIX / 'before-document-prefixes.json')
    patches = {}
    for pn, entries, repair in [('source.patch', [x for x in m['changes'] if x['path'].startswith(('backend/','frontend/','scripts/'))], False),
        ('documents.patch', [x for x in m['changes'] if not x['path'].startswith(('backend/','frontend/','scripts/'))], False),
        ('fix-only.patch', m['fix_sources'], True), ('fix-documents.patch', m['fix_documents'], True)]:
        parts = []
        for x in entries:
            n = x['path']
            if repair:
                exists = n in b['source_fingerprints']
                before = FIX / 'before-source' / n
                raw = (before.read_bytes() if before.is_file() else (ROOT / n).read_bytes()[:prefixes[n]['size']]) if exists else b''
                if exists: assert hashlib.sha256(raw).hexdigest() == b['source_fingerprints'][n], n
            else:
                exists = not x['new']
                raw = git('show', m['baseline'] + ':' + n) if exists else b''
            parts.append('diff --git a/' + n + ' b/' + n + '\n')
            parts.extend(difflib.unified_diff(norm(raw).splitlines(keepends=True), norm((ROOT/n).read_bytes()).splitlines(keepends=True),
                fromfile='a/'+n if exists else '/dev/null', tofile='b/'+n, n=3))
        content = ''.join(parts)
        patches[pn] = dict(reconstructed_equal=content==(FIX/'delivery'/pn).read_text(encoding='utf-8'),
                           sha256=sha(FIX/'delivery'/pn), hash_matches=sha(FIX/'delivery'/pn)==m['patches'][pn], lines=len(content.splitlines()))
    def blocks(p):
        return {block.splitlines()[0]: block for block in re.split(r'(?=^diff --git )', p.read_text(encoding='utf-8'), flags=re.M) if block}
    original_blocks = blocks(ROOT/'evidence/acceptance/3.1/delivery/source.patch')
    current_blocks = blocks(FIX/'delivery/source.patch')
    changed_blocks = [name for name, v in current_blocks.items() if original_blocks.get(name) != v]
    source_changes = [n for n,h in b['source_fingerprints'].items() if sha(ROOT/n)!=h]
    backend_same = all(sha(ROOT/x['path'])==x['sha256'] for x in original['source_files'] if x['path'].startswith('backend/'))
    actual_sources = set(norm(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes')).splitlines())
    expected_sources = {x['path'] for x in m['source_files']}
    inventory_difference = sorted(actual_sources.symmetric_difference(expected_sources))
    index = Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute(): index = ROOT/index
    scope = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=m['baseline'],head=git('rev-parse','HEAD').decode().strip(),branch=git('branch','--show-current').decode().strip(),
        counts={k:len(m[k]) for k in ['source_files','build_files','changes','fix_sources','fix_documents']},
        preserved_prior_count=len(b['protected_files']),fix_evidence_count=len(e),excluded_file_count=len(old['existing_untracked_sha256']),
        mismatches=bad, patches=patches, frozen_matches=frozen_matches, source_changes_since_first_review=source_changes,
        source_inventory_difference=inventory_difference,
        cumulative_source_blocks_changed_since_first_review=changed_blocks, backend_same_as_first_review=backend_same,
        git_index_sha256=sha(index),git_index_unchanged=sha(index)==m['git_index_sha256'],
        staged_paths=git('diff','--cached','--name-only').decode().splitlines(),
        extra_own_paths=git('ls-files','--others','--exclude-standard','--','evidence/reviews/3.1/round-02').decode().splitlines())
    (OUT / (sys.argv[1] if len(sys.argv)>1 else 'scope-before.json')).write_text(json.dumps(scope,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in scope.items() if k!='extra_own_paths'},ensure_ascii=False,indent=2))
    assert not bad and not inventory_difference and frozen_matches and backend_same and scope['git_index_unchanged'] and not scope['staged_paths']
    assert all(x['reconstructed_equal'] and x['hash_matches'] for x in patches.values())

if __name__=='__main__':main()
