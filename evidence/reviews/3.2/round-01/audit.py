"""Independent read-only delivery audit; output only in this review directory."""
import difflib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DEV = ROOT / 'evidence/acceptance/3.2'
def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, stderr=subprocess.PIPE)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def normalized(raw):
    return raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
def main():
    manifest = json.loads((DEV / 'delivery/manifest.json').read_text(encoding='utf-8'))
    before = json.loads((DEV / 'before-state.json').read_text(encoding='utf-8'))
    evidence = json.loads((DEV / 'delivery/evidence-manifest.json').read_text(encoding='utf-8'))
    result = {'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
              'head': git('rev-parse', 'HEAD').decode().strip(),
              'branch': git('branch', '--show-current').decode().strip()}
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute(): index = ROOT / index
    result['index_sha256'] = sha(index)
    result['baseline_matches'] = result['head'] == manifest['baseline'] == before['baseline_commit']
    result['index_matches'] = result['index_sha256'] == before['index_sha256'] == manifest['git_index_sha256']
    result['staged_diff_empty'] = not git('diff', '--cached', '--name-only').strip()
    groups = {'source': manifest['source_files'], 'build': manifest['build_files'], 'changes': manifest['changes'], 'evidence': evidence}
    result['fingerprints'] = {}
    for name, entries in groups.items():
        bad = [e['path'] for e in entries if not (ROOT/e['path']).is_file() or sha(ROOT/e['path']) != e['sha256'] or (ROOT/e['path']).stat().st_size != e['size']]
        result['fingerprints'][name] = {'count': len(entries), 'mismatches': bad}
    for name, entries in [('protected', before['protected_files']), ('excluded_existing', before['existing_untracked_sha256'])]:
        result['fingerprints'][name] = {'count': len(entries), 'mismatches': [p for p,h in entries.items() if sha(ROOT/p) != h]}
    tracked = set(normalized(git('diff', '--name-only', manifest['baseline'])).splitlines())
    untracked = set(normalized(git('ls-files', '--others', '--exclude-standard')).splitlines())
    changed = tracked | untracked
    sources = sorted(p for p in changed if p.startswith(('backend/', 'frontend/', 'scripts/')))
    docs = sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    def patch(paths):
        chunks = []
        for p in paths:
            old = normalized(git('show', manifest['baseline']+':'+p)) if p in tracked else ''
            new = normalized((ROOT/p).read_bytes()) if (ROOT/p).exists() else ''
            chunks.append('diff --git a/'+p+' b/'+p+'\n')
            chunks.extend(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+p if p in tracked else '/dev/null',tofile='b/'+p,n=3))
        return ''.join(chunks)
    source, document = patch(sources), patch(docs)
    result['source_patch_exact'] = source == normalized((DEV/'delivery/source.patch').read_bytes())
    result['documents_patch_exact'] = document == normalized((DEV/'delivery/documents.patch').read_bytes())
    result['source_files_changed'] = sources
    result['documents_changed'] = docs
    result['change_manifest_missing'] = sorted(set(sources+docs)-{e['path'] for e in manifest['changes']})
    result['other_changes'] = sorted(changed-set(sources+docs)-set(before['existing_untracked_sha256'])-{p for p in changed if p.startswith('evidence/acceptance/3.2/') or p.startswith('evidence/reviews/3.2/round-01/')})
    result['diff_lines'] = len((source+document).splitlines())
    result['diff_additions'] = sum(l.startswith('+') and not l.startswith('+++') for l in (source+document).splitlines())
    result['diff_deletions'] = sum(l.startswith('-') and not l.startswith('---') for l in (source+document).splitlines())
    with tempfile.NamedTemporaryFile(prefix='independent-story-3-2-',suffix='.patch',delete=False) as f:
        f.write((source+document).encode('utf-8')); result['diff_file'] = f.name
    approval = json.loads((DEV/'spec-approval.json').read_text(encoding='utf-8'))
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    result['frozen_spec_matches'] = hashlib.sha256(frozen.encode()).hexdigest() == approval['frozen_block_sha256']
    output_name = sys.argv[1] if len(sys.argv) > 1 else 'scope-audit.json'
    (OUT/output_name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__ == '__main__': main()
