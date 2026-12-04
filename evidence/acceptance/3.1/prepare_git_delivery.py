"""一次性生成3.1 Git交付材料；仅写交付证据及两份CSV追加行，不执行Git写操作。"""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone, timedelta
import io
import json
from pathlib import Path
import re
import sys

from verify_git_delivery import (ROOT, HERE, PREFIX, META, BASELINE, DOCUMENTS, EXCLUDED_LOG, CACHES,
                                 git, sha, oid, read, paths, safe_path, source_paths, check_entries,
                                 attributes, diagnostic_rows, whitespace, accepted_version, require)

NEW_NAMES = {'verify_git_delivery.py', 'prepare_git_delivery.py', 'git-delivery-before.json',
             'git-delivery-checks.json', 'git-delivery.md', 'commit-paths.txt'}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def add_csv(name, fields):
    path = ROOT / name
    before = path.read_bytes()
    rows = list(csv.DictReader(io.StringIO(before.decode('utf-8-sig'))))
    require(not any(row.get('story_id') == '3.1' for row in rows), '3.1行已存在，拒绝重复追加')
    headers = list(rows[0])
    buffer = io.StringIO(newline='')
    csv.DictWriter(buffer, fieldnames=headers, lineterminator='\r\n').writerow({key: fields.get(key, '') for key in headers})
    prefix = b'' if before.endswith(b'\n') else b'\r\n'
    after = before + prefix + buffer.getvalue().encode('utf-8')
    require(after.startswith(before), '原CSV字节发生变化')
    path.write_bytes(after)
    return dict(size=len(before), sha256=sha(before), rows=len(rows), bom=before.startswith(b'\xef\xbb\xbf'),
                appended_record=fields, appended_bytes=len(after) - len(before))


def intervals(numbers):
    result = []
    for number in sorted(set(numbers)):
        if result and result[-1][-1] + 1 == number:
            result[-1].append(number)
        else:
            result.append([number])
    return ', '.join(str(group[0]) if len(group) == 1 else f'{group[0]}—{group[-1]}' for group in result)


def guide_text(info):
    stats = info['statistics']
    table = []
    for name, items in sorted(info['whitespace']['by_file'].items()):
        table.append(f"| `{name}` | {intervals([r['line'] for r in items])} | {len(items)} |")
    white_table = '\n'.join(table) or '| 无 | 无 | 0 |'
    return f'''# 故事3.1 Git交付准备

3.1已由A明确接受并done（D-215）：累计18条136点、第二轮8条68点，剩3.2/3.3共2条26点。本轮只准备精确交付清单、字节指纹和后续操作命令，未暂存、提交或推送，不开始3.2。原首评“需修改”、R31-01修前/中间失败、修复、原评审round-02独立关闭、新版人工15项与窗口/编号澄清及补查、接受收口均保留原字节。

项目根：`D:\\UserData\\Documents\\ChatGPT\\软件工程项目`，分支main；真实HEAD/唯一提交父基线`{BASELINE}`，标题`feat: re-enable original server without restoring old registrations`。功能仍为该基线上的未提交工作区。索引SHA-256为`{info['index_sha256_before']}`，暂存为空。存在origin、上游origin/main；只读本地引用，未联网核验远端，后续推送不使用强推。

## 交付范围与规模

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM、LF，每行一个精确文件，排序去重，无目录/通配符。包含原任命源码/测试/工具、首评、R31-01修复、独立复验、脱敏新版人工准备/反馈/补查、接受收口、决策/规格/冲刺及度量。本轮只新增交付材料并追加metrics.csv和issues.csv的3.1事实行；两份CSV原字节前缀及BOM保持，不刷新原接受manifest，不复制旧故事或运行副本。

| 含本轮材料自身的实际统计 | 值 |
| --- | --- |
| 文件数量 | {stats['file_count']} |
| 原始字节总大小 | {stats['total_bytes']}字节（{stats['total_bytes'] / 1048576:.3f} MiB） |
| 最大单文件 | `{stats['largest_file_path']}` |
| 最大单文件字节 | {stats['largest_file_bytes']} |
| 源码/测试/运行工具 | {info['categories']['source_test_tools']} |
| 当前规格/决策/度量/冲刺文档 | {info['categories']['current_documents']} |
| 开发/人工/接受/本轮交付证据 | {info['categories']['acceptance_evidence']} |
| 首评/修复/独立复验证据 | {info['categories']['review_evidence']} |

当前文档八份：README、3.1规格、epic-3-context、sprint-status、decision-log、metrics.csv、issues.csv、第二轮progress。原计划/其他故事/实验X/Y记录未变，不重复列入。文档修前副本是已有精确增量证据，不是数据库备份或新复制的旧故事材料；源码修前片段和历史patch也仅保留已有修复证据，不另生成封存。

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小、SHA-256、原始Git blob OID、版本核对、换行转换路径全集、空白诊断全集、排除路径和扫描结果。该JSON自身为避免递归不自哈希，但计入总数/总大小，后续暂存/提交时仍二进制比较其blob；其最终SHA-256另由本次回复提供。清单、本指南、两个辅助脚本、准备前快照均有指纹。修改任何文件后应停止并重新生成核对结果，不能沿用旧指纹。

## 已评审/已接受版本与真实测试口径

实际核对287份源码/依赖、3份本机构建、26份故事源码/测试/工具、312份接受清单记录、49份最终人工session记录及既有保护/准备前材料，均与原记录相符。具体去重及重叠范围见JSON；不把各清单数量相加称不同文件数。六份接受文档与原接受指纹一致；新追加的两份CSV不在原接受manifest，作为本轮增量单独证明。

metrics.csv由17行追加为18行，3.1首评结果仍“需修改”，接受时间沿D-215的`2026-12-04T14:59:40+08:00`（明确接受后首次工具时钟观测代理，非准确消息/点击时刻）；起始时间沿baseline.json观测代理。R31-01在issues.csv单事件追加，68行，关闭来源为原评审round-02，不另行代关或重计两类复现。PC/ADR正式去重汇总、会话/消息、个人投入/等待、done后返工数/观察截止缺测留空；不从无待修产品问题推导0或计算实验效果。

后端开发当时全套932通过，后加3条不同用例在专项分批通过；最终935仅收集，未在某次最终全套935执行通过。最终90及首评独立90为重跑子集，不加到932/935上。R31-01仅前端焦点修复，后端未变，原评审round-02及本轮未执行后端pytest/935全量。复验实际前端555、构建、原探针两模式4组、实际DOM焦点矩阵34组、完整两模式及各自重启通过；4/34有重叠不累加成38个独立AC。本人普通点击只证明正常操作，精确晚响应/焦点竞争仍引独立技术证据。本轮交付准备不重跑同字节产品套件。

## 排除与脱敏边界

清单排除个人配置/凭据、.analysis/instance、数据库及备份实体、浏览器资料、依赖、缓存、Python字节码、frontend/dist和ZIP等封存。3份本机构建仅作版本核对，不提交；原虚构运行副本/旧人工库保留原位置，不复制入证据。路径、假账号、模拟资料与摘要属于脱敏证据；模拟测试常量不作个人凭据。文本特征扫描范围/结果见JSON；静态扫描不等于所有秘密类型识别保证，PNG只核字节指纹。

既有原日志`{EXCLUDED_LOG}`和三处npm缓存本机保留、继续排除。本轮不读取原日志正文。准确排除文件17份（原日志1、缓存16），路径见JSON，不扩为任意未跟踪文件豁免。三处缓存为：

- `evidence/reviews/2.4/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-02/empty-npm-config/cache/`

## 换行转换核对

当前core.autocrlf=true，core.safecrlf/core.eol未显式设置，属性文件仅编号SQL指定LF，本次SQL无变更。对全部交付路径实际使用不带-w的hash-object --stdin-paths，与工作区原始blob OID比较：默认clean改变{len(info['newline_conversion']['default_changed'])}份；单次core.autocrlf=false/core.eol=lf改变{len(info['newline_conversion']['preserve_changed'])}份。text/eol/filter/working-tree-encoding/ident有效属性均unspecified；验证器每次重新检查，属性变化立即停止。

下方git add只在本次命令关闭转换，保留CRLF/混合换行，不修改仓库/全局Git配置、规则或.gitattributes，不做renormalize。blob核对通过Python二进制cat-file --batch逐字节比较，避免PowerShell文本管道转码。JSON自身也核blob。未运行暂存/提交/clone/checkout/checkout-index，本次hash探针与后续blob核对不替代原Git六项或新clone安装/迁移验收。新clone不带忽略的本机构建，需另按锁构建；本验证器用于保留原验收环境的机器。

## 历史空白提示的准确范围

保留原字节并显式core.whitespace=cr-at-eol时，相对真实父基线的全部交付变化共{len(info['whitespace']['by_file'])}份文件、{len(info['whitespace']['diagnostics'])}条Git诊断。跟踪修改用diff --check，每份未跟踪新增用no-index --check；不能只看跟踪修改的结果。下表为诊断精确行号集合，范围含两端；逐条路径/行号/类型见JSON。

| 文件 | 精确行号 | 条数 |
| --- | --- | --- |
{white_table}

按原字节分类：CRCRLF或额外CR尾部{info['whitespace']['byte_class_counts'].get('extra_cr_before_lf', 0)}条，实际行尾空格/Tab {info['whitespace']['byte_class_counts'].get('space_or_tab_at_eol', 0)}条，其余{info['whitespace']['byte_class_counts'].get('other', 0)}条。普通CRLF末尾一个CR已被cr-at-eol忽略；不能把额外CR诊断统称为空格。patch中用于表示上下文空行的单个空格同样会被Git报出，保留既有patch原字节，不做目录级豁免。默认配置仅跟踪修改的诊断{len(info['whitespace']['default_tracked_diagnostics'])}条，关闭转换并cr-at-eol时仅跟踪修改{len(info['whitespace']['preserve_tracked_diagnostics'])}条；它们与全部交付全集、LF/CRLF转换stderr提醒分别保存，不能混作同一范围。

暂存/提交后验证器须精确匹配本次诊断全集，新增或缺失任一诊断均停止。直接空白命令可能非零，不能概括为可忽略；必须随后由验证器判定集合完全一致。

## 第一步：工作区核对（由A后续执行）

窗口为普通PowerShell，目录为项目根；无需应用账号。逐段执行，失败提供命令、退出码和输出并停止，勿发秘密。以下写操作本轮均未代执行。

```powershell
Set-Location -LiteralPath 'D:\\UserData\\Documents\\ChatGPT\\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '无法读取HEAD，停止。' }}
Get-Content -LiteralPath 'evidence/acceptance/3.1/commit-paths.txt' -Encoding UTF8
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) {{ throw '范围、指纹、版本、索引或空白全集不符，停止。' }}
```

预期result=passed，{stats['file_count']}份、{stats['total_bytes']}字节，main/HEAD和索引与本指南相符，暂存为空。仅允许17份指定旧本地排除项；出现新变动不能悄悄扩大清单。

## 第二步：精确暂存并校验索引blob

```powershell
git --literal-pathspecs -c core.autocrlf=false -c core.eol=lf add --pathspec-from-file=evidence/acceptance/3.1/commit-paths.txt
if ($LASTEXITCODE -ne 0) {{ throw '暂存失败，停止。' }}
git -c core.quotepath=false -c core.autocrlf=false -c core.eol=lf diff --cached --no-renames --name-only
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存范围失败，停止。' }}
git -c core.autocrlf=false -c core.eol=lf diff --cached --stat
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存统计失败，停止。' }}
git -c core.autocrlf=false -c core.eol=lf -c core.whitespace=cr-at-eol diff --cached --no-renames --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) {{ throw '空白检查命令异常，停止。' }}
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '暂存路径、blob原字节或空白集合不符，禁止提交。' }}
```

预期暂存路径恰好等于清单、普通文件/stage0，每个blob原字节与已封存工作区相同，包括checks.json本身。不要用git add .、git add -A或renormalize；不加入数据库/缓存/构建/原日志。失败保留现场，不提交/推送。

## 第三步：提交、提交后blob核对和推送

```powershell
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '提交前核对失败，停止。' }}
git -c core.autocrlf=false -c core.eol=lf commit -m 'feat: appoint active members as administrators'
if ($LASTEXITCODE -ne 0) {{ throw '提交失败，不推送。' }}
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.1/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) {{ throw '提交父版本、路径、blob或空白全集不符，不推送。' }}
git log -1 --oneline
if ($LASTEXITCODE -ne 0) {{ throw '读取提交失败，停止。' }}
git status --short
if ($LASTEXITCODE -ne 0) {{ throw '读取工作区失败，停止。' }}
git push origin main
if ($LASTEXITCODE -ne 0) {{ throw '推送失败，不强推，保留错误。' }}
$story31LocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '读取本地HEAD失败，停止。' }}
$story31RemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) {{ throw '远端未核实，不能声称上传已核对。' }}
if (($story31RemoteLine -split '\\s+')[0] -ne $story31LocalHead.Trim()) {{ throw '远端main与本地HEAD不一致，停止。' }}
```

预期提交唯一父版本为本指南基线、变更路径全集等于清单、提交树所有blob与封存原字节一致；暂存为空，仅指定17份本地项留在工作区。推送后远端main与本地HEAD相同。--staged/--commit入口仅提供给后续真实操作，本轮未执行，不预填通过；提交/推送/远端核对同样未执行。当前仅实际运行只读--worktree、hash/属性/空白及接受指纹核对。

## 保留义务

Git六项未执行、D22-01 medium/defer/open及检出/原库启动/未来迁移门禁未放行；O26-01仍open/root-cause-unknown，历史间歇核实失败的可用性风险与后续取证不消失。R1—R3 in-progress；正式降级/交接/真实角色及归属周期、E1-R4余段、完整F7和最终全系统FR/NFR、教师/现实外部价值另接续。史诗/冲刺/回顾不自动关闭，3.2/3.3仍backlog，不开始3.2。实验A继续观察至**2026年12月7日19:56:03（北京时间）**，不提前结算或改历史，不补缺测工时/返工数。没有操作个人库/凭据、真实邮件或AutoDL。
'''


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    require(not (HERE / 'git-delivery-before.json').exists(), '一次性准备已运行；保留历史，不覆盖')
    require(git('rev-parse', 'HEAD').stdout.strip().decode() == BASELINE, '基线变化')
    require(not paths(git('diff', '--cached', '--name-only', '-z').stdout), '已有暂存，停止')
    accepted = read(PREFIX + 'accepted-manifest.json')
    check_entries(accepted['files'])
    preserved = {}
    for folder in [HERE, ROOT / 'evidence/reviews/3.1']:
        for p in folder.rglob('*'):
            if p.is_file() and not (p.parent == HERE and p.name in NEW_NAMES):
                preserved[p.relative_to(ROOT).as_posix()] = sha(p.read_bytes())
    index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
    if not index.is_absolute(): index = ROOT / index
    ledgers = {name: dict(size=(ROOT / name).stat().st_size, sha256=sha((ROOT / name).read_bytes()))
               for name in ['evidence/metrics.csv', 'evidence/issues.csv']}
    capture = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), baseline=BASELINE,
                   index_sha256=sha(index.read_bytes()), preserved_files=preserved, ledgers_before=ledgers,
                   existing_accepted_manifest_sha256=sha((HERE / 'accepted-manifest.json').read_bytes()),
                   git_write_operations_executed=False)
    write_json(HERE / 'git-delivery-before.json', capture)
    decision = read(PREFIX + 'acceptance-decision.json')
    baseline = read(PREFIX + 'baseline.json')
    ledgers['evidence/metrics.csv'] = add_csv('evidence/metrics.csv', dict(story_id='3.1', condition='非实验',
        started_at=baseline['observed_at'], accepted_at=decision['accepted_at'], first_review_result='需修改',
        evidence_paths=';'.join([PREFIX + 'report.md', 'evidence/reviews/3.1/round-01/report.md',
            'evidence/reviews/3.1/fix-001/report.md', 'evidence/reviews/3.1/round-02/report.md',
            PREFIX + 'manual-session-01/manual-results.md', PREFIX + 'manual-session-01/final-acceptance-summary.md',
            PREFIX + 'acceptance-decision.json', PREFIX + 'closeout.md']),
        notes='D-215明确接受并done，8点；累计18条136点，第二轮8条68点，余2条26点。起始和接受为工具观测代理，非准确消息或工时。首评需修改，R31-01由原评审round-02独立关闭；原失败/修复/复验及人工窗口和编号差异/补查均保留。后端原全套932及后加3条分批通过；最终935仅收集，最终及首评90为重跑子集，不累加；复验前端555/两模式Edge及重启沿原证据。会话/消息/PC/ADR汇总/投入等待和done后返工观察缺测留空，不推0。Git六项/D22-01、O26-01、R1—R3和未来降级/交接/E1-R4/F7/全系统保留，不开始3.2。实验A观察至2026-12-07T19:56:03+08:00，未结算。本行在Git交付准备补登，旧17行和BOM原字节不改。'))
    closure = read('evidence/reviews/3.1/round-02/findings.json')
    ledgers['evidence/issues.csv'] = add_csv('evidence/issues.csv', dict(event_id='R31-01', story_id='3.1',
        issue_type='首轮medium/P2生命周期核实后的异步焦点缺陷',
        description='页面切回并完成新身份核对后，旧选择GET或任命POST收尾仍把焦点从当前控件移到反馈区；同一根因两分支。',
        review_id='3.1-round-01', evidence_path='evidence/reviews/3.1/round-01/report.md;evidence/reviews/3.1/round-01/findings.json',
        resolution='原评审round-02独立复验关闭，无新增待修产品问题；本次只补登记，不重新代关', resolved_at=closure['observed_at'],
        retest_evidence='evidence/reviews/3.1/fix-001/report.md;evidence/reviews/3.1/round-02/report.md;evidence/reviews/3.1/round-02/findings.json;evidence/reviews/3.1/round-02/focus-matrix/results.json',
        notes='同一R31-01只记一个事件，不重复计旧GET/POST或done后返工。首轮需修改、修前/中间失败、修复和独立关闭保持；PC/ADR正式去重未汇总不补0或自创映射。准确发现时刻缺测空；resolved_at沿原独立复验结论工具观测，非精确修复动作时刻。O26-01仍独立保留根因未知。'))
    capture['ledgers_before'] = ledgers
    write_json(HERE / 'git-delivery-before.json', capture)
    (HERE / 'git-delivery.md').write_text('交付指南生成中\n', encoding='utf-8')
    (HERE / 'git-delivery-checks.json').write_text('{}\n', encoding='utf-8')
    (HERE / 'commit-paths.txt').write_text('', encoding='utf-8')
    candidates = set(paths(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
    excluded = sorted(p for p in candidates if p == EXCLUDED_LOG or p.startswith(CACHES))
    names = sorted(candidates - set(excluded))
    for name in names:
        safe_path(name)
    require(len(excluded) == 17, '既有排除项数量变化，停止核对')
    (HERE / 'commit-paths.txt').write_text('\n'.join(names) + '\n', encoding='utf-8', newline='\n')
    version = accepted_version()
    print('Accepted versions and original evidence verified; scanning exact delivery paths.', flush=True)
    attrs = attributes(names)
    require(all(r['value'] == 'unspecified' for r in attrs), '清单路径属性须先分析')
    white = whitespace(names)
    by_file = defaultdict(list)
    byte_classes = Counter()
    for row in white:
        by_file[row['path']].append(row)
        line = (ROOT / row['path']).read_bytes().split(b'\n')[row['line'] - 1]
        without_one_cr = line[:-1] if line.endswith(b'\r') else line
        kind = 'extra_cr_before_lf' if without_one_cr.endswith(b'\r') else ('space_or_tab_at_eol' if without_one_cr.endswith((b' ', b'\t')) else 'other')
        row['byte_class'] = kind
        byte_classes[kind] += 1
    # The verified diagnostic identity is path/line/message; byte classes are explanatory only.
    diagnostic_identity = [{k: row[k] for k in ['path', 'line', 'message']} for row in white]
    default_tracked = diagnostic_rows(git('diff', '--no-renames', '--check', BASELINE, preserve=False, allowed=(0, 1, 2, 3)).stdout)
    preserve_tracked = diagnostic_rows(git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames', '--check', BASELINE, allowed=(0, 1, 2, 3)).stdout)
    payload = ('\n'.join(names) + '\n').encode('utf-8')
    default_hash = git('hash-object', '--stdin-paths', data=payload, preserve=False)
    preserve_hash = git('hash-object', '--stdin-paths', data=payload)
    default_oids = default_hash.stdout.decode('ascii').splitlines()
    preserve_oids = preserve_hash.stdout.decode('ascii').splitlines()
    require(len(default_oids) == len(names) == len(preserve_oids), 'hash探针结果数量不符')
    original_oids = [oid((ROOT / n).read_bytes()) for n in names]
    differences = lambda outputs: [dict(path=n, raw_oid=raw, cleaned_oid=clean) for n, raw, clean in zip(names, original_oids, outputs) if raw != clean]
    require(not differences(preserve_oids), '关闭转换仍有字节变化，停止')
    secret_patterns = {'scrypt_material': re.compile(rb'scrypt:\d+:\d+:\d+\$[^\s"\x27]+\$[0-9a-f]{32,}'),
                       'private_key_block': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
                       'jwt_material': re.compile(rb'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}'),
                       'literal_secret_in_json_or_log': re.compile(rb'"(?:password|csrf_token|flow_token|reset_grant|SECRET_KEY|OTP_HMAC_KEY)"\s*:\s*"[^"\r\n]{8,}"')}
    scan_hits = []
    scanned = []
    for name in names:
        if Path(name).suffix.lower() == '.png':
            continue
        raw = (ROOT / name).read_bytes()
        scanned.append(name)
        for label, pattern in secret_patterns.items():
            if label == 'literal_secret_in_json_or_log' and Path(name).suffix.lower() not in {'.json', '.log'}:
                continue
            for match in pattern.finditer(raw):
                scan_hits.append(dict(path=name, pattern=label, line=raw[:match.start()].count(b'\n') + 1))
    require(not scan_hits, '交付文本需先核对脱敏命中位置：' + json.dumps(scan_hits, ensure_ascii=False))
    categories = dict(source_test_tools=sum(n in source_paths() for n in names),
                      current_documents=sum(n in DOCUMENTS for n in names),
                      acceptance_evidence=sum(n.startswith(PREFIX) for n in names),
                      review_evidence=sum(n.startswith('evidence/reviews/3.1/') for n in names))
    require(sum(categories.values()) == len(names), '分类没有覆盖全集')
    info = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), baseline_commit=BASELINE,
                index_sha256_before=capture['index_sha256'], version_counts=version, categories=categories,
                excluded_paths=excluded, self_hash_exclusion=[META],
                attributes=dict(checked_paths=len(names), attributes=['text', 'eol', 'filter', 'working-tree-encoding', 'ident'], non_unspecified=[]),
                newline_conversion=dict(default_changed=differences(default_oids), preserve_changed=[],
                    default_stderr=default_hash.stderr.decode('utf-8', 'replace'),
                    preserve_stderr=preserve_hash.stderr.decode('utf-8', 'replace'),
                    probes_write_git_objects=False, core_autocrlf='true', core_eol=None, core_safecrlf=None),
                whitespace=dict(diagnostics=diagnostic_identity, by_file=dict(by_file), byte_class_counts=dict(byte_classes),
                                default_tracked_diagnostics=default_tracked, preserve_tracked_diagnostics=preserve_tracked,
                                scope='Actual tracked diff plus each untracked exact file against /dev/null, preserve bytes and cr-at-eol'),
                secret_scan=dict(text_files=len(scanned), png_files=len(names) - len(scanned), patterns=list(secret_patterns),
                                 hits=[], caveat='Static text patterns only; no personal files read; PNG byte fingerprints, not full secret recognition'),
                executions=dict(worktree_preflight=True, default_and_preserve_hash_probe=True, attributes=True, whitespace=True,
                                staged=False, commit=False, push=False, remote_online_check=False, original_git_six=False,
                                backend_pytest=False, frontend_test_or_build=False),
                retained=dict(D22_01='medium/defer/open', O26_01='open/root-cause-unknown', future_linkage='retained',
                              experiment_A_observe_until='2026-12-07T19:56:03+08:00', experiment_A_settled=False))
    def statistics():
        sizes = {n: (ROOT / n).stat().st_size for n in names}
        maximum = max(names, key=lambda n: (sizes[n], n))
        return dict(file_count=len(names), total_bytes=sum(sizes.values()), largest_file_path=maximum, largest_file_bytes=sizes[maximum])
    for attempt in range(12):
        info['statistics'] = statistics()
        (HERE / 'git-delivery.md').write_text(guide_text(info), encoding='utf-8', newline='\n')
        info['fingerprints'] = [dict(path=n, size=(ROOT / n).stat().st_size, sha256=sha((ROOT / n).read_bytes()),
                                     raw_git_oid=oid((ROOT / n).read_bytes())) for n in names if n != META]
        write_json(HERE / 'git-delivery-checks.json', info)
        if statistics() == info['statistics']:
            break
    else:
        raise AssertionError('自包含文件统计未收敛')
    require(sha(index.read_bytes()) == capture['index_sha256'], '准备过程索引发生变化')
    print(json.dumps(dict(statistics=info['statistics'], categories=categories, default_clean_changes=len(differences(default_oids)),
                          whitespace_files=len(by_file), whitespace_diagnostics=len(white), byte_classes=dict(byte_classes),
                          staged_commit_push_executed=False), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
