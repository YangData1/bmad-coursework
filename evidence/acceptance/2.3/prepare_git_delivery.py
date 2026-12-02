"""生成2.3精确交付清单/指南/指纹；仅临时对象过滤探针，无索引/提交/远端操作。"""
from collections import defaultdict
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_git_delivery import diagnostics, raw_oid

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BASELINE = 'dbc6d5b4e0498a600113b1c04c5bdac232155707'
CHECKS = 'evidence/acceptance/2.3/git-delivery-checks.json'


def git(*args, data=None, env=None, allowed=(0,)):
    result = subprocess.run(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, input=data, capture_output=True, env=env)
    if result.returncode not in allowed:
        raise RuntimeError('只读Git/临时对象探针失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', errors='replace'))
    return result


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def guide(record):
    stats = record['statistics']; white = record['whitespace']; filters = record['filters']
    grouped = defaultdict(list)
    for row in white['diagnostics']: grouped[(row['path'], row['message'])].append(str(row['line']))
    table = '\n'.join('| `' + p + '` | ' + ', '.join(lines) + ' | ' + message + ' |' for (p, message), lines in sorted(grouped.items()))
    return f'''# 故事2.3 Git交付准备

仅准备材料，助手未暂存、提交、推送。2.3已明确接受并done，累计12条86点；Git原六项未执行，D22-01仍medium/defer。实验A至北京时间2026-12-07T19:56:03仍在观察、未结算，不因上传关闭；不开始2.4。

## 基线与精确范围

工作目录：`D:\\UserData\\Documents\\ChatGPT\\软件工程项目`。真实HEAD/故事基线：`{BASELINE}`，分支main；索引初始暂存为空。未联网核验远端、不编造上传结果；下面由A自行向已配置origin的main推送。

[commit-paths.txt](commit-paths.txt)含本故事全部准确新增/修改路径：16项源码/测试/工具、正式实施与状态/README/决定/度量/冲刺记录、AC/NFR原始日志和结构化记录、独立评审、15项人工检查及M05/M09差异补核、接受及CSV BOM工具失败/接续、完整源码差异/新增全文和交付资料。本次没有新增迁移。失败、损坏编码首日志、修正和重测原件保留，不因空白诊断或编码损坏重写历史。

个人配置/凭据、instance数据库及运行备份、.analysis隔离库/口令/浏览器配置、缓存/依赖、frontend/dist构建产物均不入清单。没有ZIP、归档套归档或复制旧故事证据。构建3文件仅本机比指纹，不提交。

| 最终清单的工作区原字节，含交付元数据自身 | 数量 |
| --- | --- |
| 文件 | {stats['file_count']} |
| 总大小 | {stats['total_bytes']}字节（{stats['total_bytes']/1048576:.3f} MiB） |
| 最大单文件 | `{stats['largest_file_path']}`，{stats['largest_file_bytes']}字节 |
| 已评审/已接受版本 | 210源码、3本机构建、14保护文件均匹配；原332项历史证据保持 |

[git-delivery-checks.json](git-delivery-checks.json)记录每个文件原字节SHA-256、大小、原始Git blob OID及实际过滤结果。只有该JSON自身不自哈希以免递归；大小统计包含它，暂存后对它也逐字节比较。清单/指南/工具均有指纹，任何后改/新增/删除/基线变化会使校验停止。不要把旧delivery的文档指纹当接受后新文档指纹；源码/构建及其历史材料仍按原封存逐一核对。

## 换行与封存指纹

当前core.autocrlf=true。对全部清单文件实际使用Git clean/smudge过滤探针（包括二进制）：默认clean会改变{filters['default_clean_changed']}项、默认checkout过滤会改变{filters['default_checkout_changed']}项；逐项路径见JSON。`-c core.autocrlf=false`下clean与smudge均保持全部原字节。探针仅向系统临时对象目录写对象，不建立临时/主仓库索引，不执行git add/checkout-index，不算原Git六项通过；前后主索引SHA-256不变。

因此以下暂存和字节比较均使用单条命令的`-c core.autocrlf=false`。不修改.gitattributes、仓库/全局Git配置或历史文件，不批量转LF/CRLF、不renormalize。暂存后用Python二进制管道运行`git cat-file blob :路径`逐个比对工作区原始字节和封存指纹，避免PowerShell重定向转码；错误暂存导致的换行变化会被拒绝。

## 历史空白提示的准确范围

以`core.autocrlf=false`、`core.whitespace=cr-at-eol`读取实际改动：已跟踪差异和每份新增文本均实际运行Git检查。共{white['file_count']}个文件、{len(white['diagnostics'])}条诊断，准确范围如下；二进制图片按原字节核对，未伪装成文本检查。

| 文件 | 行号 | Git原诊断 |
| --- | --- | --- |
{table}

补丁作为新增文件时，其中的空白上下文前缀也会被Git提示。日志诊断尾空白按上表原样保留。普通默认`git diff --check`另报`sprint-status.yaml`第39、62行的行尾CR，共2条；其实际输出另记JSON的default_tracked_diagnostics，不与上表重复相加。LF将转CRLF的提示是换行转换提醒，与空白诊断不同。

不要用`--whitespace=fix`、改动历史证据或全局关闭检查消除提示。暂存后验证器要求空白诊断恰好等于上表；出现额外路径/行号/类型立即停止，不扩大历史例外。

## 第一批：PowerShell只读核对

打开Windows PowerShell，无需管理员。下面每条按顺序运行；任一步失败停下，不直接继续。

```powershell
Set-Location -LiteralPath 'D:\\UserData\\Documents\\ChatGPT\\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '无法读取HEAD，停止。' }}
Get-Content -LiteralPath 'evidence/acceptance/2.3/commit-paths.txt' -Encoding UTF8
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) {{ throw '清单/版本/原字节预检失败，停止。' }}
```

预期最后输出passed，文件数/大小与上表相符。此只读工作区模式已由助手实际执行，结果保存JSON；以下暂存/提交/推送/独立检出均尚未执行，不提前记通过。

## 第二批：由A按清单暂存并校验原始blob

```powershell
git --literal-pathspecs -c core.autocrlf=false add --pathspec-from-file=evidence/acceptance/2.3/commit-paths.txt
if ($LASTEXITCODE -ne 0) {{ throw '暂存失败，停止。' }}
git -c core.autocrlf=false -c core.quotepath=false diff --cached --name-only
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存路径失败，停止。' }}
git -c core.autocrlf=false diff --cached --stat
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存统计失败，停止。' }}
git -c core.autocrlf=false -c core.whitespace=cr-at-eol diff --cached --check
if ($LASTEXITCODE -gt 3) {{ throw '空白检查命令异常，停止。' }}
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '暂存范围/原始blob字节/空白范围不符，禁止提交。' }}
```

`diff --check`会对上表保留诊断返回非零；不能把它说成零警告通过。最终验证器仍严格核对所有路径、每个索引blob原始字节、工作区封存SHA-256及上表精确范围，其他错误同样停止。若误用普通add，不盲目提交或重置索引，先反馈差异。

## 第三批：由A提交、核对，再推送

```powershell
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '提交前校验失败，停止。' }}
git -c core.autocrlf=false commit -m 'feat: view shared server plans and current contacts'
if ($LASTEXITCODE -ne 0) {{ throw '提交失败，不推送。' }}
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) {{ throw '提交字节/父版本/路径核对失败，不推送。' }}
git log -1 --oneline
git -c core.autocrlf=false status --short
git push origin main
if ($LASTEXITCODE -ne 0) {{ throw '推送未成功，保留原提示；不要强制推送。' }}
git rev-parse HEAD
```

提交后应干净，HEAD父版本为本故事基线、当前提交路径恰等于清单、全部提交blob等于原文件。新提交完整号以上述实际输出为准。若远端拒绝、分支变化或登录问题，停下反馈；不force、不自动pull，不向聊天发送口令/token。

## 可选：上传后独立检出核对（未执行）

仅在确认上传成功后运行；目录已存在就停，不删除或覆盖。对新克隆单独指定保留换行，不修改主仓库配置。

```powershell
$s23ClonePath = 'D:\\UserData\\Documents\\ChatGPT\\软件工程项目-2.3-检出核对'
if (Test-Path -LiteralPath $s23ClonePath) {{ throw '检出目录已存在，停止。' }}
git clone -c core.autocrlf=false -c core.eol=lf --origin origin (git remote get-url origin) $s23ClonePath
if ($LASTEXITCODE -ne 0) {{ throw '克隆失败，停止。' }}
Set-Location -LiteralPath $s23ClonePath
uv run --frozen python evidence/acceptance/2.3/verify_git_delivery.py --checkout
if ($LASTEXITCODE -ne 0) {{ throw '独立检出字节核对失败，停止。' }}
```

checkout模式不检查未入Git的3项构建、不启动应用或建立业务库。此次交付核对仍不关闭Git原六项/D22-01，不结算实验A，也不授权2.4。
'''


def main():
    observed = datetime.now(timezone(timedelta(hours=8))).isoformat()
    assert git('rev-parse', 'HEAD').stdout.decode().strip() == BASELINE
    assert git('branch', '--show-current').stdout.strip() == b'main'
    assert git('rev-parse', '--show-object-format').stdout.strip() == b'sha1'
    assert not git('diff', '--cached', '--name-only', '-z').stdout
    index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
    if not index.is_absolute(): index = ROOT / index
    index_before = sha(index)
    accepted = read(HERE / 'accepted-manifest.json')
    for group in ['source_files', 'build_files', 'protected']:
        for item in accepted[group]: assert sha(ROOT / item['path']) == item['sha256'], item['path']
    pre = read(HERE / 'closeout-01/pre-closeout.json')
    for name, digest in pre['original_evidence'].items(): assert sha(ROOT / name) == digest
    for item in read(HERE / 'closeout-01/final-manifest.json')['files']:
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
    decision = read(HERE / 'acceptance-decision.json'); assert decision['status'] == 'done'
    for name in ['commit-paths.txt', 'git-delivery.md', 'git-delivery-checks.json']:
        if not (HERE / name).exists(): (HERE / name).write_text('', encoding='utf-8')
    paths = sorted(set(x for x in git('-c', 'core.autocrlf=false', 'ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout.decode('utf-8').split('\0') if x))
    allowed_changed = {x['path'] for x in read(HERE / 'delivery/manifest.json')['changes']} | set(pre['documents_before'])
    for name in paths:
        assert name in allowed_changed or name.startswith(('evidence/acceptance/2.3/', 'evidence/reviews/2.3/')), name
        parts = Path(name).parts
        assert not {'instance', '.analysis', '.venv', 'node_modules', '__pycache__', '.pytest_cache', 'dist', '.git'}.intersection(parts), name
        assert Path(name).suffix.lower() not in ['.sqlite3', '.sqlite', '.db', '.bak', '.zip', '.pyc', '.toml'], name
        assert not (ROOT / name).is_symlink(), name
    (HERE / 'commit-paths.txt').write_text('\n'.join(paths)+'\n', encoding='utf-8', newline='\n')
    record = dict(observed_at=observed, story_id='2.3', status='done', baseline_commit=BASELINE, branch='main',
        index_sha256_before=index_before, git_write_actions_executed=dict(stage=False, commit=False, push=False),
        accepted_version=dict(source_files_verified=210, local_build_files_verified=3, protected_verified=14,
            historical_evidence_verified=len(pre['original_evidence']), accepted_manifest_sha256=sha(HERE / 'accepted-manifest.json')),
        excluded=dict(personal_config=True, credentials=True, databases=True, backups=True, caches=True, dependencies=True, build_artifacts=True),
        original_git_six_executed=False, **{'D22-01': 'medium/defer'}, experiment_a_settled=False,
        experiment_a_observation_until='2026-12-07T19:56:03+08:00', next_story_started=False,
        self_hash_exclusion=[CHECKS], statistics=dict(file_count=len(paths), total_bytes=0, largest_file_path='', largest_file_bytes=0),
        fingerprints=[], filters={}, whitespace={})
    tracked_check = git('-c', 'core.autocrlf=false', '-c', 'core.whitespace=cr-at-eol', 'diff', '--check', allowed=(0, 1, 2, 3))
    whitespace = diagnostics(tracked_check.stdout)
    untracked = set(x for x in git('ls-files', '--others', '--exclude-standard', '-z').stdout.decode().split('\0') if x)
    # 所有旧文本实际检查；本次生成的五份工具/清单/元数据稍后单独重查。
    generated = {('evidence/acceptance/2.3/' + n) for n in ['prepare_git_delivery.py', 'verify_git_delivery.py', 'commit-paths.txt', 'git-delivery.md', 'git-delivery-checks.json']}
    for name in sorted(untracked - generated):
        if b'\0' not in (ROOT / name).read_bytes():
            whitespace += diagnostics(git('-c', 'core.autocrlf=false', '-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index', '--check', '--', os.devnull, name, allowed=(0, 1, 2, 3)).stdout)
    whitespace.sort(key=lambda x: (x['path'], x['line'], x['message']))
    record['whitespace'] = dict(file_count=len({x['path'] for x in whitespace}), diagnostics=whitespace,
        default_tracked_diagnostics=diagnostics(git('diff', '--check', allowed=(0, 1, 2, 3)).stdout), crlf_accepted_as_eol=True)
    with TemporaryDirectory(prefix='s23-git-object-probe-') as temporary:
        env = dict(os.environ, GIT_OBJECT_DIRECTORY=temporary)
        fingerprints = []
        for name in paths:
            if name in generated: continue
            raw = (ROOT / name).read_bytes(); oid = raw_oid(raw)
            actual_oid = git('hash-object', '-w', '--no-filters', '--stdin', data=raw, env=env).stdout.decode().strip()
            assert actual_oid == oid
            clean = git('hash-object', '--stdin', '--path='+name, data=raw, env=env).stdout.decode().strip()
            default_checkout = git('cat-file', '--filters', '--path='+name, oid, env=env).stdout
            preserved_clean = git('-c', 'core.autocrlf=false', 'hash-object', '--stdin', '--path='+name, data=raw, env=env).stdout.decode().strip()
            preserved_checkout = git('-c', 'core.autocrlf=false', 'cat-file', '--filters', '--path='+name, oid, env=env).stdout
            assert preserved_clean == oid and preserved_checkout == raw, name
            fingerprints.append(dict(path=name, size=len(raw), sha256=hashlib.sha256(raw).hexdigest(), raw_git_oid=oid,
                default_clean_changes_bytes=clean != oid, default_clean_git_oid=clean,
                default_checkout_changes_bytes=default_checkout != raw, default_checkout_sha256=hashlib.sha256(default_checkout).hexdigest(),
                preserve_clean_and_smudge_match=True))
        # 新工具/清单/指南均使用LF，默认clean保持、默认smudge对非空文本转CRLF；最终逐个实测确认。
        record['filters'] = dict(default_core_autocrlf='true', default_clean_changed=sum(x['default_clean_changes_bytes'] for x in fingerprints),
            default_checkout_changed=sum(x['default_checkout_changes_bytes'] for x in fingerprints) + len(generated),
            temporary_objects_only=True, index_created=False, original_checkout_index_tests_executed=False,
            command_override_preserves_all_raw_bytes=True)
        record['fingerprints'] = fingerprints
        (HERE / 'git-delivery.md').write_text(guide(record), encoding='utf-8', newline='\n')
        generated_rows = []
        for name in sorted(generated - {CHECKS}):
            raw = (ROOT / name).read_bytes(); oid = raw_oid(raw)
            assert git('hash-object', '--stdin', '--path='+name, data=raw, env=env).stdout.decode().strip() == oid
            git('hash-object', '-w', '--no-filters', '--stdin', data=raw, env=env)
            assert git('cat-file', '--filters', '--path='+name, oid, env=env).stdout != raw
            assert git('-c', 'core.autocrlf=false', 'hash-object', '--stdin', '--path='+name, data=raw, env=env).stdout.decode().strip() == oid
            assert git('-c', 'core.autocrlf=false', 'cat-file', '--filters', '--path='+name, oid, env=env).stdout == raw
            generated_rows.append(dict(path=name, size=len(raw), sha256=hashlib.sha256(raw).hexdigest(), raw_git_oid=oid,
                default_clean_changes_bytes=False, default_checkout_changes_bytes=True, preserve_clean_and_smudge_match=True))
        # 指南含总大小、JSON统计含自身大小；迭代到字节数稳定，不给JSON自身递归哈希。
        # 在实际只读验证通过后才保存结果，再收敛统计并再次验证最终文件。
        for _ in range(30):
            (HERE / 'git-delivery.md').write_text(guide(record), encoding='utf-8', newline='\n')
            for row in generated_rows:
                raw = (ROOT / row['path']).read_bytes(); row.update(size=len(raw), sha256=hashlib.sha256(raw).hexdigest(), raw_git_oid=raw_oid(raw))
            record['fingerprints'] = sorted(fingerprints + generated_rows, key=lambda x: x['path'])
            (ROOT / CHECKS).write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
            largest = max(paths, key=lambda x: ((ROOT/x).stat().st_size, x))
            stats = dict(file_count=len(paths), total_bytes=sum((ROOT/x).stat().st_size for x in paths), largest_file_path=largest, largest_file_bytes=(ROOT/largest).stat().st_size)
            if stats == record['statistics']:
                verified = subprocess.run([sys.executable, str(HERE / 'verify_git_delivery.py'), '--worktree'], cwd=ROOT, capture_output=True)
                if verified.returncode:
                    raise RuntimeError('只读预检失败：' + verified.stderr.decode('utf-8', errors='replace'))
                outcome = json.loads(verified.stdout)
                # 总字节数已单独记录在statistics，不把它再次纳入自包含结果。
                outcome.pop('bytes')
                if record.get('worktree_verification') == outcome: break
                record['worktree_verification'] = outcome
            record['statistics'] = stats
        else: raise RuntimeError('自包含大小统计未收敛')
        for name in sorted(generated):
            raw = (ROOT/name).read_bytes(); oid = raw_oid(raw)
            git('hash-object', '-w', '--no-filters', '--stdin', data=raw, env=env)
            assert git('hash-object', '--stdin', '--path='+name, data=raw, env=env).stdout.decode().strip() == oid
            assert git('cat-file', '--filters', '--path='+name, oid, env=env).stdout != raw
            assert git('-c', 'core.autocrlf=false', 'hash-object', '--stdin', '--path='+name, data=raw, env=env).stdout.decode().strip() == oid
            assert git('-c', 'core.autocrlf=false', 'cat-file', '--filters', '--path='+name, oid, env=env).stdout == raw
            check = git('-c', 'core.autocrlf=false', '-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index', '--check', '--', os.devnull, name, allowed=(0, 1, 2, 3))
            assert diagnostics(check.stdout) == [], name
    assert sha(index) == index_before and not git('diff', '--cached', '--name-only', '-z').stdout
    for name, digest in pre['original_evidence'].items(): assert sha(ROOT / name) == digest
    print(json.dumps(dict(statistics=record['statistics'], filters=record['filters'], whitespace_files=record['whitespace']['file_count'],
        whitespace_diagnostics=len(whitespace), index_unchanged=True, staged_blob_check_executed=False), ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
