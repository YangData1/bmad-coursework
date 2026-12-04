"""Read-only 3.3 delivery check. Never adds, commits, pushes or writes Git objects."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'evidence/acceptance/3.3'
BASELINE = 'f67f00e97d501a09cc03d481ede99f36df998a75'


def git(*args):
    result = subprocess.run(['git', '--no-optional-locks', *args], cwd=ROOT,
                            capture_output=True)
    if result.returncode:
        raise RuntimeError('Git failed: ' + repr(args) + '\n' +
                           result.stderr.decode('utf-8', errors='replace'))
    return result.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def paths(data):
    return {p.decode('utf-8') for p in data.split(b'\0') if p}


def blobs(specs):
    result = subprocess.run(['git', 'cat-file', '--batch'], cwd=ROOT,
                            input=('\n'.join(specs) + '\n').encode('utf-8'),
                            capture_output=True, check=True)
    values = {}
    offset = 0
    for spec in specs:
        end = result.stdout.index(b'\n', offset)
        header = result.stdout[offset:end].split()
        if len(header) != 3 or header[1] != b'blob':
            raise RuntimeError('Missing/non-blob object: ' + spec)
        size = int(header[2])
        offset = end + 1
        values[spec] = result.stdout[offset:offset + size]
        offset += size + 1
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['worktree', 'index', 'commit'])
    parser.add_argument('--ref', default='HEAD')
    args = parser.parse_args()
    manifest = load('evidence/acceptance/3.3/git-delivery-manifest.json')
    listed = (BASE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    expected = set(listed)
    errors = []
    if listed != sorted(expected) or not listed:
        errors.append('path list is empty, unsorted or duplicated')
    if expected != {e['path'] for e in manifest['files']} | {manifest['self_path']}:
        errors.append('manifest/list coverage mismatch')
    for path in listed:
        p = Path(path)
        if p.is_absolute() or '..' in p.parts or (ROOT / p).is_symlink():
            errors.append('unsafe path: ' + path)
    by_path = {entry['path']: entry for entry in manifest['files']}
    accepted = load('evidence/acceptance/3.3/accepted-manifest.json')
    prefix = ':' if args.mode == 'index' else args.ref + ':'
    content = (blobs([prefix + path for path in sorted(
        expected | {e['path'] for e in accepted['source_files']})])
        if args.mode != 'worktree' else {})
    checked = 0
    for path in listed:
        raw = (ROOT / path).read_bytes()
        if path in by_path:
            entry = by_path[path]
            if sha(raw) != entry['sha256'] or len(raw) != entry['size']:
                errors.append('worktree fingerprint changed: ' + path)
        if args.mode != 'worktree':
            spec = ':' + path if args.mode == 'index' else args.ref + ':' + path
            blob = content[spec]
            if blob != raw:
                errors.append('blob differs from raw worktree: ' + path)
            if path in by_path and sha(blob) != by_path[path]['sha256']:
                errors.append('blob differs from manifest: ' + path)
        checked += 1
    # Check all accepted sources, including unchanged dependencies; builds are
    # deliberately excluded from Git, but are checked locally when available.
    source_checked = 0
    for entry in accepted['source_files']:
        path = entry['path']
        if sha((ROOT / path).read_bytes()) != entry['sha256']:
            errors.append('accepted source changed: ' + path)
        if args.mode != 'worktree':
            spec = ':' + path if args.mode == 'index' else args.ref + ':' + path
            if sha(content[spec]) != entry['sha256']:
                errors.append('accepted source blob differs: ' + path)
        source_checked += 1
    build_checked = 0
    for entry in accepted['build_files']:
        if (ROOT / entry['path']).is_file():
            if sha((ROOT / entry['path']).read_bytes()) != entry['sha256']:
                errors.append('local accepted build changed: ' + entry['path'])
            build_checked += 1
    head = git('rev-parse', 'HEAD').decode().strip()
    branch = git('branch', '--show-current').decode().strip()
    if branch != 'main':
        errors.append('unexpected branch: ' + branch)
    if args.mode in ['worktree', 'index'] and head != BASELINE:
        errors.append('HEAD is no longer the delivery baseline')
    if args.mode == 'worktree':
        if git('diff', '--cached', '--name-only', '-z'):
            errors.append('index is not empty before staging')
        tracked = paths(git('diff', '--name-only', '-z'))
        untracked = paths(git('ls-files', '--others', '--exclude-standard', '-z'))
        allowed = set(manifest['existing_local_exclusions'])
        if tracked | (untracked - allowed) != expected:
            errors.append('current changed/untracked paths differ from delivery')
        request = ('\n'.join(listed) + '\n').encode('utf-8')
        attributes = subprocess.run(
            ['git', 'check-attr', '-z', '--stdin', 'text', 'eol', 'filter',
             'working-tree-encoding', 'ident'], cwd=ROOT, input=request,
            capture_output=True, check=True).stdout.split(b'\0')
        if any(attributes[i+2] != b'unspecified'
               for i in range(0, len(attributes)-1, 3)):
            errors.append('delivery attributes changed; recheck before staging')
        else:
            simulated = subprocess.run(
                ['git', '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=true',
                 'hash-object', '--stdin-paths'], cwd=ROOT, input=request,
                capture_output=True, check=True).stdout.decode().splitlines()
            raw_oids = []
            for path in listed:
                raw = (ROOT / path).read_bytes()
                raw_oids.append(hashlib.sha1(
                    b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())
            if simulated != raw_oids:
                errors.append('staging settings would convert raw bytes')
    elif args.mode == 'index':
        delta = paths(git('diff', '--cached', '--name-only', '-z', BASELINE))
        if delta != expected:
            errors.append('staged delta differs from exact delivery list')
        for record in git('diff', '--cached', '--name-status', '-z', BASELINE).split(b'\0'):
            if record in [b'D', b'T', b'U'] or record.startswith((b'R0', b'C0')):
                errors.append('unexpected deletion/type/unmerged/rename')
    else:
        revision = git('rev-parse', '--verify', args.ref + '^{commit}').decode().strip()
        parents = git('rev-list', '--parents', '-n', '1', revision).decode().split()
        if parents != [revision, BASELINE]:
            errors.append('commit is not a single-parent direct child of baseline')
        delta = paths(git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', revision))
        if delta != expected:
            errors.append('commit delta differs from exact delivery list')
        if git('diff', '--cached', '--name-only', '-z', revision):
            errors.append('index differs from verified commit')
    result = dict(mode=args.mode, ref=args.ref if args.mode == 'commit' else None,
                  passed=not errors, delivery_files_checked=checked,
                  accepted_sources_checked=source_checked,
                  local_builds_checked=build_checked, errors=errors,
                  manifest_sha256=sha((BASE / 'git-delivery-manifest.json').read_bytes()),
                  writes_to_git=False)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(errors))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
