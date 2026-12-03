"""准备2.5精确Git交付和只读验证；不建立任何索引、不暂存/提交/推送。"""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True
from verify_git_delivery import (ROOT, HERE, CACHE_ROOT, META, EXPECTED_HEAD, SCOPE_DOCUMENTS,
                                 accepted, diagnostics, digest, git, names, oid, safe_path)

HISTORY = HERE / 'git-delivery-preparation-history.json'


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def ranges(numbers):
    result = []
    for number in sorted(set(numbers)):
        if result and number == result[-1][1] + 1:
            result[-1][1] = number
        else:
            result.append([number, number])
    return ', '.join(str(a) if a == b else f'{a}—{b}' for a, b in result)


def guide(record):
    stats, whitespace, endings = record['statistics'], record['whitespace'], record['line_endings']
    groups = defaultdict(list)
    for row in whitespace['diagnostics']:
        groups[(row['path'], row['message'])].append(row['line'])
    table = '\n'.join(f'| `{path}` | {ranges(lines)} | {message} | {len(lines)} |'
                      for (path, message), lines in sorted(groups.items()))
    count = record['version_counts']
    return f'''# 故事2.5 Git交付准备

本次只准备。助手未暂存、提交、推送、写入主对象库或改变Git配置。故事2.5已明确接受并done（D-205），累计14条102点，剩6条60点；第二轮已接受4条34点，不开始2.6，不宣布史诗或冲刺结束。

## 基线、范围与统计

PowerShell工作目录：`D:\\UserData\\Documents\\ChatGPT\\软件工程项目`。真实HEAD/提交父基线：`{EXPECTED_HEAD}`，分支`main`，标题`feat: end own registration and preserve original record`。当前暂存为空，索引SHA-256 `{record['index_sha256_before']}`。本地已有`origin`及上游`origin/main`；本轮未联网验证远端，不预填推送成功。

[commit-paths.txt](commit-paths.txt)使用UTF-8无BOM、LF，每行一个精确的文件路径，不含目录或通配符。包含19项源码/测试/运行工具、9项当前规格/决策/度量/问题/冲刺文档，以及故事2.5全部开发、首评、修前失败和源码快照、R25-01修复/重测、独立复验、逐批人工反馈、接受收口及本次交付资料。清单内新增文件均逐文件列出，不用整个evidence目录暂存。

| 当前工作区原始字节统计（包含交付元数据自身） | 实际值 |
| --- | --- |
| 文件总数 | {stats['file_count']} |
| 总大小 | {stats['total_bytes']}字节（{stats['total_bytes'] / 1048576:.3f} MiB） |
| 最大单文件 | `{stats['largest_file_path']}`，{stats['largest_file_bytes']}字节 |
| 源码/测试/运行工具 | {record['categories']['source_test_tool']}项 |
| 规格/决策/度量/问题/冲刺 | {record['categories']['scope_status_decision_metrics']}项 |
| 开发/修复/人工/接受/交付目录 | {record['categories']['acceptance_evidence']}项 |
| 独立首评及复验目录 | {record['categories']['independent_review_evidence']}项 |

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小、SHA-256、原始Git blob OID、原始空白诊断、换行影响路径、历史及版本核对、精确排除项。本JSON自身不自哈希，避免递归；统计包含它，暂存后/提交后依然逐字节比较它的blob与工作区。其余清单文件（含清单、指南及验证器）全部有摘要。完成准备时JSON的SHA-256另输出到当前聊天，可用于外部核对。修改任一文件或改变交付范围后停止，不混用旧清单。

## 版本、原件与排除项

已实际核对{count['source_files']}源码/依赖、{count['build_files']}本机构建、{count['protected']}保护文件，与独立round-02及accepted-manifest匹配；{count['historical_unique_files']}份去重历史文件和{count['closeout_documents']}份当前收口文档指纹一致。R25-01由原评审round-02独立关闭，首轮“需修改”及全部失败/修复/重测保留。首轮材料与评审聊天旧可见记录来源差异继续披露，关闭依据仍为round-02实际独立执行，不回写首轮统计归属。

完整1693行源码差异和410行修复增量仍引用`repair-01/delivery/source.patch`、`source-increment.patch`，原件不改。本次不复制旧故事材料、不生成ZIP、不递归封存；修前`repair-01/before`的6份源码/文档是复现必需原件，不是个人数据库或运行备份。早期“等待接受”材料保留展示时点，最新状态以D-205接受决定及closeout为准。

排除个人配置/凭据、数据库/备份、`.analysis`隔离副本及浏览器资料、依赖/缓存和`frontend/dist`。3项构建只本机核对，不入Git。2.5两轮评审的4份0字节`empty-npm-config/*.npmrc`是空测试配置证据，保留；不会交付个人npm配置。既有`{CACHE_ROOT}`的4份npm缓存继续本机保留排除（共{sum(r['size'] for r in record['excluded'])}字节，逐项见JSON），不重复询问。工具生成的`__pycache__`也被既有忽略规则排除；忽略配置、缓存、秘密目录只核对边界，不打开内容。

## 换行转换及封存原字节

当前有效`core.autocrlf=true`。已对全部清单路径实际执行Git clean/checkout过滤探针：默认clean改变{len(endings['default_clean_changed_paths'])}项，默认checkout过滤改变{len(endings['default_checkout_changed_paths'])}项；单次`-c core.autocrlf=false`下clean改变{len(endings['preserved_clean_changed_paths'])}项、checkout过滤改变{len(endings['preserved_checkout_changed_paths'])}项。逐路径结果在JSON；最终指南/元数据/准备历史另按最终字节补核，未使用占位稿冒称最终结果。属性检查没有交付路径启用自定义filter或working-tree-encoding。

clean使用不带`-w`的hash-object；checkout过滤只在系统临时对象目录写入探针对象，用cat-file --filters读取，不建任何索引，不执行add/checkout-index，不改主对象库，临时目录结束后清理。这不是Git原六项或独立clone/checkout验收。主索引和主对象目录前后保持；详见JSON的probe_scope。

下面暂存命令以单次配置保留原始字节，不改.gitattributes/全局或仓库配置。不要使用普通`git add .`、`git add -A`、renormalize、批量格式化或whitespace=fix。验证器用Python二进制管道读取`git cat-file --batch`原始blob：暂存后读取stage-0 OID，提交后读取HEAD树OID，逐文件与工作区原字节及保存摘要比较；不经PowerShell文本重定向转码。

将来在另一目录clone/checkout时也须在该次命令设置`-c core.autocrlf=false -c core.eol=lf`，否则工作区换行可能再次改变，即使提交blob正确。本次未clone/checkout，不承诺默认检出仍保留原始字节。

## 空白诊断的准确范围

以下是**当前整次交付相对真实基线**的检查，使用`core.autocrlf=false`、`core.whitespace=cr-at-eol`，包括跟踪修改和每份新增文件；共{len(groups)}组路径/类型，{len(set(r['path'] for r in whitespace['diagnostics']))}个文件、{len(whitespace['diagnostics'])}条诊断。行号为清单文件的当前行号，“a—b”含两端；JSON逐条保存未压缩的路径/行号/类型，暂存后必须完全相同，不能扩大为整个目录豁免。

| 文件 | 精确行号集合 | Git诊断类型 | 条数 |
| --- | --- | --- | --- |
{table}

历史混合CR/CRLF、日志尾空白和patch新增文本中的空白上下文前缀均保持原样，不改失败证据消除提示。工作区跟踪差异在默认配置下另有{len(whitespace['default_tracked_diagnostics'])}条诊断，默认与保留字节两组原始输出分别保存在JSON，不混计。LF将转CRLF的提醒属于转换提示，不是上述空白错误。

原开发`git-diff-check-01.log`仅记录当时`sprint-status.yaml`第39、64行两条CR相关trailing whitespace，第二次命令启用cr-at-eol后无空白诊断；它不代表当前接受收口及全部新增历史材料已零警告。当前准确范围以上表/JSON为准。diff --check预期可返回非零，不能将它表述为零警告通过；验证器最终比较精确集合，任何新增/减少均停止。

## 第一批：工作区只读预检

在项目根PowerShell窗口执行，无需应用服务、账号登录或管理员权限；以下命令供A之后使用，本次助手仅实际执行worktree模式。每一步不符就停止，反馈命令和完整报错，不提供凭据。

```powershell
Set-Location -LiteralPath 'D:\\UserData\\Documents\\ChatGPT\\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '无法读取HEAD，停止。' }}
Get-Content -LiteralPath 'evidence/acceptance/2.5/commit-paths.txt' -Encoding UTF8
.venv\\Scripts\\python.exe evidence/acceptance/2.5/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) {{ throw '版本、范围或原始字节预检失败，停止。' }}
```

预期passed，文件数量、大小、基线与上表一致、暂存为空；如有其他变动会停止。原Git六项仍未执行。以下两批的暂存、blob模式、提交和推送本次均**未执行**。

## 第二批：按精确清单暂存并核对blob

```powershell
git --literal-pathspecs -c core.autocrlf=false add --pathspec-from-file=evidence/acceptance/2.5/commit-paths.txt
if ($LASTEXITCODE -ne 0) {{ throw '暂存失败，停止。' }}
git -c core.autocrlf=false -c core.quotepath=false diff --cached --name-only
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存路径失败，停止。' }}
git -c core.autocrlf=false diff --cached --stat
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存统计失败，停止。' }}
git -c core.autocrlf=false -c core.whitespace=cr-at-eol diff --cached --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) {{ throw '空白检查命令异常，停止。' }}
.venv\\Scripts\\python.exe evidence/acceptance/2.5/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '暂存范围、blob字节或空白范围不符，禁止提交。' }}
```

预期暂存路径恰好等于清单，全部blob逐字节等于封存原件，空白诊断恰好等于上表。检查命令允许原始非零码不等于忽略警告，最后验证器严格逐项比对。若误用了普通add，先停并反馈，不盲目提交或重置索引。

## 第三批：提交、验证后推送

```powershell
.venv\\Scripts\\python.exe evidence/acceptance/2.5/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '提交前校验失败，停止。' }}
git -c core.autocrlf=false commit -m 'feat: update own plan with required delay explanation'
if ($LASTEXITCODE -ne 0) {{ throw '提交失败，不推送。' }}
.venv\\Scripts\\python.exe evidence/acceptance/2.5/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) {{ throw '提交父基线、路径、blob或空白范围不符，不推送。' }}
git log -1 --oneline
if ($LASTEXITCODE -ne 0) {{ throw '读取提交失败，停止。' }}
git -c core.autocrlf=false status --short
if ($LASTEXITCODE -ne 0) {{ throw '读取工作区状态失败，停止。' }}
git push origin main
if ($LASTEXITCODE -ne 0) {{ throw '推送未成功，保留错误，不强制推送。' }}
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '读取提交号失败，停止。' }}
```

预期新提交只有一个父版本且等于上述完整基线，提交路径严格等于清单，全部blob保持原始字节。之后仅可能保留已明确排除的2.4缓存未跟踪；其他额外变动会停止。远端拒绝、认证失败或分支变化时保留实际错误，不force、不自动pull；新提交完整号和推送结果只能按A实际输出记录。

## 保留义务

Git六项仍未执行；D22-01 medium/defer/open，固定0006_probe重号未修。此次过滤/交付校验不自动关闭它们。未来服务器修正、停用/启用与更新两序、管理关闭原子链、角色/E1-R4、全系统NFR及完整恢复继续对应故事。R1—R3保持in-progress。实验A继续观察至北京时间2026-12-07 19:56:03，不提前结算、不改X/Y历史。未操作个人数据库、个人凭据、真实邮件或AutoDL，不开始2.6。
'''


def object_inventory():
    folder = ROOT / '.git/objects'
    values = [(p.relative_to(folder).as_posix(), p.stat().st_size, p.stat().st_mtime_ns)
              for p in sorted(folder.rglob('*')) if p.is_file()]
    return dict(count=len(values), metadata_sha256=digest(json.dumps(values, ensure_ascii=False).encode('utf-8')))


def main():
    assert git('rev-parse', 'HEAD').stdout.decode().strip() == EXPECTED_HEAD
    assert git('branch', '--show-current').stdout.strip() == b'main'
    assert not git('diff', '--cached', '--name-only', '-z').stdout
    index_before = digest((ROOT / '.git/index').read_bytes())
    assert index_before == '9191ffba65035cccd3b0ebbaf0ea78f62cdc401d1ba8ff6a5c33bd805b2b8b21'
    objects_before = object_inventory()
    version_counts = accepted()
    for name, content in [('commit-paths.txt', ''), ('git-delivery.md', '# 故事2.5 Git交付准备（生成中）\n'),
                          ('git-delivery-checks.json', '{}\n')]:
        if not (HERE / name).exists():
            (HERE / name).write_bytes(content.encode('utf-8'))
    changed = names(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout)
    excluded = [name for name in changed if name.startswith(CACHE_ROOT)]
    assert len(excluded) == 4
    paths = [name for name in changed if name not in excluded]
    for name in paths:
        safe_path(name)
    assert sum(name.startswith(('backend/', 'frontend/', 'scripts/')) for name in paths) == 19
    assert SCOPE_DOCUMENTS <= set(paths)
    assert len([p for p in paths if p in SCOPE_DOCUMENTS]) == 9
    (HERE / 'commit-paths.txt').write_bytes(('\n'.join(paths) + '\n').encode('utf-8'))
    attributes = git('check-attr', '-z', '--stdin', 'filter', 'working-tree-encoding', 'text', 'eol',
                     input=('\0'.join(paths) + '\0').encode('utf-8')).stdout.decode('utf-8').split('\0')
    attrs = [dict(path=attributes[i], attribute=attributes[i + 1], value=attributes[i + 2])
             for i in range(0, len(attributes) - 1, 3)]
    assert all(row['value'] in ['unspecified', 'unset'] for row in attrs if row['attribute'] in ['filter', 'working-tree-encoding'])
    # 所有交付文本只检查明显秘密标记，不输出匹配内容；不打开任何被排除的个人配置或数据库。
    for name in paths:
        if (ROOT / name).suffix.lower() in ['.png']:
            continue
        value = (ROOT / name).read_bytes()
        private_marker = b'-----BEGIN ' + b'PRIVATE KEY-----'
        rsa_marker = b'-----BEGIN ' + b'RSA PRIVATE KEY-----'
        assert private_marker not in value and rsa_marker not in value, '疑似私钥文件，停止：' + name
    print(f'已核对接受版本/历史原件，精确清单{len(paths)}项；开始当前交付空白检查。', flush=True)
    tracked = set(names(git('diff', '--name-only', '-z').stdout))
    check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--check', allowed=(0, 1, 2, 3))
    found = diagnostics(check.stdout)
    for i, name in enumerate(paths):
        if name not in tracked:
            result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index', '--check', '--', '/dev/null', name, allowed=(0, 1, 2, 3))
            found.extend(diagnostics(result.stdout))
        if i and i % 250 == 0:
            print(f'已核对空白{i}/{len(paths)}。', flush=True)
    found.sort(key=lambda row: (row['path'], row['line'], row['message']))
    default_check = git('diff', '--check', preserve=False, allowed=(0, 1, 2, 3))
    print(f'准确空白诊断{len(found)}条；开始clean/checkout过滤探针，不建索引。', flush=True)
    raw = {name: (ROOT / name).read_bytes() for name in paths}
    path_input = ('\n'.join(paths) + '\n').encode('utf-8')
    raw_oids = {name: oid(value) for name, value in raw.items()}
    default_clean = git('hash-object', '--stdin-paths', preserve=False, input=path_input).stdout.decode().splitlines()
    preserved_clean = git('hash-object', '--stdin-paths', input=path_input).stdout.decode().splitlines()
    assert len(default_clean) == len(preserved_clean) == len(paths)
    endings = dict(default_clean_changed_paths=[name for name, h in zip(paths, default_clean) if h != raw_oids[name]],
                   preserved_clean_changed_paths=[name for name, h in zip(paths, preserved_clean) if h != raw_oids[name]],
                   default_checkout_changed_paths=[], preserved_checkout_changed_paths=[])
    with tempfile.TemporaryDirectory(prefix='s25-delivery-objects-') as temporary:
        directory = Path(temporary).resolve()
        assert directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(ROOT)
        env = {'GIT_OBJECT_DIRECTORY': str(directory)}
        hashes = git('hash-object', '--no-filters', '-w', '--stdin-paths', input=path_input, env=env).stdout.decode().splitlines()
        assert hashes == [raw_oids[name] for name in paths]
        for i, name in enumerate(paths):
            for preserve, field in [(False, 'default_checkout_changed_paths'), (True, 'preserved_checkout_changed_paths')]:
                value = git('cat-file', '--filters', '--path=' + name, raw_oids[name], preserve=preserve, env=env).stdout
                if value != raw[name]:
                    endings[field].append(name)
            if i and i % 250 == 0:
                print(f'已核对过滤{i}/{len(paths)}。', flush=True)
    assert not endings['preserved_clean_changed_paths'] and not endings['preserved_checkout_changed_paths']
    assert digest((ROOT / '.git/index').read_bytes()) == index_before
    assert object_inventory() == objects_before
    record = dict(observed_at=now(), baseline_commit=EXPECTED_HEAD, branch='main',
                  index_sha256_before=index_before, index_sha256_after=index_before,
                  main_index_unchanged=True, main_object_database_written=False,
                  probe_scope='hash-object clean不带-w；仅系统临时对象目录写探针blob及cat-file --filters；不建索引、不add/checkout-index；不等同原Git六项',
                  main_object_inventory_before=objects_before, main_object_inventory_after=objects_before,
                  statistics=dict(file_count=len(paths), total_bytes=0, largest_file_path='', largest_file_bytes=0),
                  categories=dict(Counter('source_test_tool' if p.startswith(('backend/', 'frontend/', 'scripts/')) else
                       'acceptance_evidence' if p.startswith('evidence/acceptance/2.5/') else
                       'independent_review_evidence' if p.startswith('evidence/reviews/2.5/') else
                       'scope_status_decision_metrics' for p in paths)),
                  version_counts=version_counts,
                  excluded=[dict(path=name, size=(ROOT / name).stat().st_size, reason='既有2.4 npm缓存，本机保留、排除；不打开缓存内容') for name in excluded],
                  excluded_roots=['.analysis/', 'instance/', 'frontend/dist/', '.venv/', 'node_modules/', '__pycache__/', '.pytest_cache/'],
                  attribute_paths_checked=len(paths), nondefault_attributes=[row for row in attrs if row['value'] != 'unspecified'],
                  credentials_scope='未读取个人配置、凭据、数据库或缓存内容；4份空npmrc为测试证据',
                  private_credentials_read=False, personal_database_used=False, real_mail_attempts=0, autodl_operations=0,
                  git_stage_commit_push_executed=False, original_git_six_executed=False,
                  **{'D22-01': 'medium/defer/open'},
                  experiment_a_observation_until='2026-12-07T19:56:03+08:00', experiment_a_settled=False,
                  whitespace=dict(settings=['core.autocrlf=false', 'core.whitespace=cr-at-eol'], diagnostics=found,
                      tracked_preserved_stdout=check.stdout.decode('utf-8'), tracked_preserved_stderr=check.stderr.decode('utf-8'),
                      tracked_preserved_exit_code=check.returncode,
                      default_tracked_diagnostics=diagnostics(default_check.stdout), default_tracked_stdout=default_check.stdout.decode('utf-8'),
                      default_tracked_stderr=default_check.stderr.decode('utf-8'), default_tracked_exit_code=default_check.returncode,
                      policy='逐条匹配准确路径/行号/类型；不修改原件消除警告'),
                  line_endings=endings, self_hash_exclusion=[META], fingerprints=[],
                  worktree_verification=None, staged_blob_verification='not-executed; verifier prepared',
                  commit_verification='not-executed', push_status='not-executed', clone_checkout_verification='not-executed')
    # 记录只读解析器的真实执行：读取既有已提交文件的原始blob，不创建测试索引/提交。
    from verify_git_delivery import compare_blobs
    sample = ['evidence/acceptance/2.4/verify_git_delivery.py', 'evidence/acceptance/2.4/commit-paths.txt']
    sample_mapping = {name: git('rev-parse', 'HEAD:' + name).stdout.decode().strip() for name in sample}
    compare_blobs(sample, sample_mapping)
    record['binary_blob_reader_check'] = dict(result='passed', scope='仅对两个既有HEAD blob实际执行二进制batch解析和原字节比较，不是暂存后/本次提交验证', paths=sample)
    history = json.loads(HISTORY.read_text(encoding='utf-8'))
    history['attempts'][-1].update(result='passed', completed_at=now(), failures_in_attempt=0,
                                  scope='仅交付准备及只读核对；未暂存/提交/推送')
    HISTORY.write_bytes((json.dumps(history, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))

    def finish():
        for _ in range(40):
            (HERE / 'git-delivery.md').write_bytes(guide(record).encode('utf-8'))
            record['fingerprints'] = [dict(path=name, size=(ROOT / name).stat().st_size,
                 sha256=digest((ROOT / name).read_bytes()), raw_git_oid=oid((ROOT / name).read_bytes())) for name in paths if name != META]
            sizes = {name: (ROOT / name).stat().st_size for name in paths}
            largest = max(paths, key=lambda name: (sizes[name], name))
            record['statistics'] = dict(file_count=len(paths), total_bytes=sum(sizes.values()), largest_file_path=largest, largest_file_bytes=sizes[largest])
            (ROOT / META).write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
            after = {name: (ROOT / name).stat().st_size for name in paths}
            if sizes == after and (HERE / 'git-delivery.md').read_bytes() == guide(record).encode('utf-8'):
                return
        raise RuntimeError('交付自含大小未收敛')

    finish()
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0')
    result = subprocess.run([sys.executable, str(HERE / 'verify_git_delivery.py'), '--worktree'], cwd=ROOT, env=env, capture_output=True)
    assert result.returncode == 0, result.stderr.decode('utf-8', errors='replace')
    record['worktree_verification'] = dict(result='passed', actual_mode='worktree',
          execution_scope='助手实际执行；未执行staged/commit/push，也未执行原Git六项')
    finish()
    # 不用初始占位文件推断最终转换；对所有后来变动的元文件重测。
    mutable = ['evidence/acceptance/2.5/git-delivery.md', META, HISTORY.relative_to(ROOT).as_posix()]
    with tempfile.TemporaryDirectory(prefix='s25-delivery-final-') as temporary:
        directory = Path(temporary).resolve()
        assert directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(ROOT)
        env = {'GIT_OBJECT_DIRECTORY': str(directory)}
        for name in mutable:
            value = (ROOT / name).read_bytes()
            for preserve, field in [(False, 'default_clean_changed_paths'), (True, 'preserved_clean_changed_paths')]:
                filtered = git('hash-object', '--stdin', '--path=' + name, input=value, preserve=preserve).stdout.decode().strip()
                assert (filtered != oid(value)) == (name in endings[field])
            h = git('hash-object', '--no-filters', '-w', '--stdin', input=value, env=env).stdout.decode().strip()
            for preserve, field in [(False, 'default_checkout_changed_paths'), (True, 'preserved_checkout_changed_paths')]:
                actual = git('cat-file', '--filters', '--path=' + name, h, preserve=preserve, env=env).stdout
                assert (actual != value) == (name in endings[field])
            assert not diagnostics(git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index', '--check', '--', '/dev/null', name, allowed=(0, 1, 2, 3)).stdout)
    result = subprocess.run([sys.executable, str(HERE / 'verify_git_delivery.py'), '--worktree'], cwd=ROOT,
                            env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0'), capture_output=True)
    assert result.returncode == 0, result.stderr.decode('utf-8', errors='replace')
    assert digest((ROOT / '.git/index').read_bytes()) == index_before and object_inventory() == objects_before
    print(result.stdout.decode('utf-8'), flush=True)
    print(json.dumps(dict(statistics=record['statistics'], whitespace_files=len({row['path'] for row in found}),
                          whitespace_diagnostics=len(found), default_clean_changed=len(endings['default_clean_changed_paths']),
                          default_checkout_changed=len(endings['default_checkout_changed_paths']),
                          checks_sha256=digest((ROOT / META).read_bytes()),
                          git_stage_commit_push_executed=False), ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    history = json.loads(HISTORY.read_text(encoding='utf-8')) if HISTORY.exists() else {'attempts': []}
    history['attempts'].append(dict(number=len(history['attempts']) + 1, started_at=now(), result='running'))
    HISTORY.write_bytes((json.dumps(history, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    try:
        main()
    except BaseException:
        history = json.loads(HISTORY.read_text(encoding='utf-8'))
        history['attempts'][-1].update(result='failed', failed_at=now(), traceback=traceback.format_exc(),
                                      scope='准备工具失败，未暂存提交推送；未覆盖产品/历史证据')
        HISTORY.write_bytes((json.dumps(history, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        raise
