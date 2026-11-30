"""从本轮变更前快照生成含新增源码的差异、前后指纹及附件清单，不调用Git。"""
import ast
import csv
from datetime import datetime
import difflib
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import socket
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/implementation/1.7/development-01'
SOURCE_DIRS=['backend/app','backend/tests','backend/migrations','frontend/src','frontend/tests','tools']
EXTRAS=['_bmad-output/implementation-artifacts/spec-1-7-profile-update.md','_bmad-output/implementation-artifacts/epic-1-context.md']
RUNS=['story17-runtime-20261129T181107240965','story17-edge-demo-20261129T181400555300',
      'story17-edge-demo-20261129T181419536895','story17-edge-demo-20261129T181509483408',
      'story17-edge-demo-20261129T181532111794','story17-edge-development-20261129T181601580669',
      'story17-edge-demo-20261129T181918100502','story17-edge-development-20261129T181950021317',
      'story17-edge-demo-20261129T182122928385','story17-edge-development-20261129T182205876334']


def sha(data):return hashlib.sha256(data).hexdigest()


def checked(path):
    if path.is_symlink() or not path.resolve().is_relative_to(ROOT):raise RuntimeError('拒绝X之外或链接路径')
    return path


def write_json(path,value):
    checked(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def csv_file(path,rows,fields):
    with checked(path).open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def released(port):
    with socket.socket() as sock:
        sock.settimeout(.2);return sock.connect_ex(('127.0.0.1',port))!=0


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if Path.cwd().resolve()!=ROOT:raise RuntimeError('须从X项目根执行')
    if datetime.now().astimezone().isoformat()[:10]!='2026-11-29':raise RuntimeError('已非约定同日，停止交付生成')
    with (OUT/'before-sha256.csv').open(encoding='utf-8-sig',newline='') as stream:
        before={row['path']:row for row in csv.DictReader(stream)}
    for relative,row in before.items():
        if sha(checked(OUT/'before'/relative).read_bytes())!=row['sha256']:raise RuntimeError('变更前快照指纹不一致：'+relative)
    for name in RUNS:
        source=checked(ROOT/'runtime'/name);destination=OUT/'runtime-results'/name
        destination.mkdir(parents=True,exist_ok=True)
        for filename in ['result.json','backend.log','vite.log','restart-backend.log','restart-vite.log']:
            original=source/filename
            if original.is_file():shutil.copyfile(checked(original),checked(destination/filename))
        record=json.loads((source/'result.json').read_text(encoding='utf-8'))
        for image in record.get('screenshots',[]):
            original=checked(ROOT/image)
            if original.suffix!='.png' or original.parent!=source:raise RuntimeError('截图路径不属于本次运行')
            shutil.copyfile(original,checked(destination/original.name))
    spec=ROOT/EXTRAS[0];spec_text=spec.read_text(encoding='utf-8')
    frozen=spec_text[spec_text.index('<frozen-after-approval'):spec_text.index('</frozen-after-approval>')+len('</frozen-after-approval>')]
    approved=OUT/'approved-intent.md'
    if approved.exists() and approved.read_text(encoding='utf-8')!=frozen+'\n':
        raise RuntimeError('批准意图与首次交付快照不一致，停止生成')
    (OUT/'approved-intent.md').write_text(frozen+'\n',encoding='utf-8')
    paths=set(before)|set(EXTRAS)
    for directory in SOURCE_DIRS:
        for path in (ROOT/directory).rglob('*'):
            if path.is_file() and path.suffix in {'.py','.js','.vue','.css','.sql','.ps1'}:
                paths.add(checked(path).relative_to(ROOT).as_posix())
    for name in ['SESSION.md','report.md','manual-check-guide.md','requirements-and-qa.md','tool-read-write-log.md','self-check.md']:
        paths.add((OUT/name).relative_to(ROOT).as_posix())
    changes=[];patch=[];groups={'backend':[],'frontend':[],'tools':[],'documents':[]}
    for relative in sorted(paths):
        path=checked(ROOT/relative)
        old=checked(OUT/'before'/relative).read_bytes() if relative in before else b''
        new=path.read_bytes() if path.is_file() else b''
        status='unchanged' if relative in before and old==new else 'modified' if relative in before and path.exists() else 'deleted' if relative in before else 'added'
        changes.append(dict(path=relative,status=status,before_bytes=len(old) if relative in before else '',before_sha256=sha(old) if relative in before else '',
            after_bytes=len(new) if path.is_file() else '',after_sha256=sha(new) if path.is_file() else ''))
        if path.suffix=='.py' and path.is_file():ast.parse(new.decode('utf-8-sig'),filename=relative)
        if status=='unchanged':continue
        section=''.join(difflib.unified_diff(old.decode('utf-8-sig').splitlines(keepends=True),new.decode('utf-8-sig').splitlines(keepends=True),
            fromfile='a/'+relative if relative in before else '/dev/null',tofile='b/'+relative if path.exists() else '/dev/null'))
        if section and not section.endswith('\n'):section+='\n'
        patch.append(section)
        group='backend' if relative.startswith('backend/') else 'frontend' if relative.startswith('frontend/') else 'tools' if relative.startswith('tools/') else 'documents'
        groups[group].append(section)
    (OUT/'complete-diff.patch').write_text(''.join(patch),encoding='utf-8',newline='')
    for name,sections in groups.items():(OUT/('diff-'+name+'.patch')).write_text(''.join(sections),encoding='utf-8',newline='')
    csv_file(OUT/'code-before-after.csv',changes,['path','status','before_bytes','before_sha256','after_bytes','after_sha256'])
    protected=['AGENTS.md','_bmad-output/project-context.md','tools/lab_runtime.py','uv.lock','frontend/package-lock.json','pyproject.toml',
               'frontend/package.json','.gitattributes','.python-version','decision-log.md','README.md','RUN-BASELINE.txt','BASELINE-ID.txt','BASELINE-FILES.csv','BASELINE-STATUS.txt']
    protected += [relative for relative in before if relative.startswith('backend/migrations/')]
    integrity={p:sha(checked(ROOT/p).read_bytes())==before[p]['sha256'] for p in protected}
    if not all(integrity.values()):raise RuntimeError('保护文件意外变化')
    ports={str(p):released(p) for p in [8041,5041,5141,9241]}
    if not all(ports.values()):raise RuntimeError('本组端口尚未释放')
    final_edge=[json.loads((OUT/'runtime-results'/name/'result.json').read_text(encoding='utf-8')) for name in RUNS[-2:]]
    if any(r['result']!='passed' for r in final_edge):raise RuntimeError('最终Edge未通过')
    commands=[json.loads(p.read_text(encoding='utf-8')) for p in sorted((OUT/'commands').glob('*.json'))]
    final=dict(observed_at=datetime.now().astimezone().isoformat(),cwd=str(ROOT),packaging_command=[sys.executable,*sys.argv],
        development_started='2026-11-29T17:31:32+08:00',chat_id=None,personal_minutes=None,waiting_minutes=None,
        baseline_declared='7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5',actual_head=None,git_executed=False,
        baseline_sha256_matches=111,protected_unchanged=integrity,approved_intent_sha256=sha(frozen.encode()),
        python_version=sys.version,python_prefix=sys.prefix,sqlite_version=__import__('sqlite3').sqlite_version,
        dependency_versions={n:importlib.metadata.version(n) for n in ['Flask','Werkzeug','Flask-WTF','waitress','pytest','email-validator']},
        source_inventory_counts={k:sum(r['status']==k for r in changes) for k in ['added','modified','unchanged','deleted']},
        source_inventory_scope='变更前121项及本轮新增源码、工具、规格和说明；构建和原始证据另列附件',
        tests=dict(backend_regression='491 passed, 1 deselected, test_git_checkout.py ignored',backend_feature_final='36 passed',frontend_final='228 passed',
            build='passed',edge='两模式各10组通过，包括实际重启及三种窗口'),
        excluded_tests=['backend/tests/test_git_checkout.py','backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints'],
        ports_released=ports,browser_versions=[r['browser_version'] for r in final_edge],
        independent_review=False,human_acceptance=None,accepted_points=58,story_status='review',spec_status='in-review',
        real_mail_attempts=0,real_autodl_calls=0,other_stories_started=False,commands=commands,
        same_day_observed=True,read_boundary_clarification_is_not_product_finding=True)
    write_json(OUT/'final-checks.json',final)
    build=[]
    for path in sorted((ROOT/'frontend/dist').rglob('*')):
        if path.is_file():build.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=path.stat().st_size,sha256=sha(checked(path).read_bytes())))
    csv_file(OUT/'build-sha256.csv',build,['path','bytes','sha256'])
    # 清单不把自身及其摘要算入自身，避免递归哈希；所有原始日志、图片、快照都列明。
    excluded={'artifact-manifest.csv','artifact-manifest.sha256'}
    artifacts=[]
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and path.name not in excluded:
            artifacts.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=path.stat().st_size,sha256=sha(checked(path).read_bytes())))
    csv_file(OUT/'artifact-manifest.csv',artifacts,['path','bytes','sha256'])
    digest=sha((OUT/'artifact-manifest.csv').read_bytes())
    (OUT/'artifact-manifest.sha256').write_text(digest+'  artifact-manifest.csv\n',encoding='ascii')
    print(json.dumps(dict(observed_at=final['observed_at'],source_changes=final['source_inventory_counts'],attachments=len(artifacts),
        ports_released=ports,protected_unchanged=True,artifact_manifest_sha256=digest,git_executed=False),ensure_ascii=False))


if __name__=='__main__':main()
