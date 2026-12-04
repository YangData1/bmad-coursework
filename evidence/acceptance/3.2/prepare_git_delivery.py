"""准备3.2精确清单、指纹和命令；仅写本故事材料及CSV事实追加，不执行Git写操作。"""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import re
import sys

from verify_git_delivery import (ROOT, HERE, PREFIX, META, BASELINE, DOCS, git, sha, oid, read,
    paths, safe_path, source_paths, attributes, diagnostics, whitespace, accepted_version, require)

NEW = {'verify_git_delivery.py','prepare_git_delivery.py','git-delivery-before.json',
       'git-delivery-checks.json','git-delivery.md','commit-paths.txt'}


def write_json(path, value):
    path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))


def append_csv(name, fields, snapshot):
    path=ROOT/name
    raw=path.read_bytes()
    rows=csv_rows(raw)
    old=snapshot['ledgers_before'][name]
    require(sha(raw[:old['size']])==old['sha256'],'原CSV前缀变化')
    existing=[r for r in rows if r['story_id']=='3.2']
    headers=list(rows[0])
    expected={key:fields.get(key,'') for key in headers}
    if existing:
        require(existing==[expected] and len(rows)==old['rows']+1,'已有3.2行不符，停止')
        return
    require(len(rows)==old['rows'] and len(raw)==old['size'],'CSV意外变化')
    buffer=io.StringIO(newline='')
    csv.DictWriter(buffer,fieldnames=headers,lineterminator='\r\n').writerow(expected)
    path.write_bytes(raw+(b'' if raw.endswith(b'\n') else b'\r\n')+buffer.getvalue().encode('utf-8'))


def intervals(values):
    groups=[]
    for number in sorted(set(values)):
        if groups and number==groups[-1][-1]+1: groups[-1].append(number)
        else: groups.append([number])
    return ', '.join(str(g[0]) if len(g)==1 else f'{g[0]}—{g[-1]}' for g in groups)


def guide(info):
    stats=info['statistics']
    white=info['whitespace']
    table='\n'.join(f"| `{name}` | {intervals([r['line'] for r in rows])} | {len(rows)} |"
        for name,rows in sorted(white['by_file'].items())) or '| 无 | 无 | 0 |'
    return f'''# 故事3.2 Git交付准备

3.2已由A明确接受并done（D-218），人工15/15及M13必要分段补查完成，17项正式AC证据齐备，R32-01由原评审round-02独立关闭，新增待修产品问题0项。累计19条149点，第二轮9条81点，只剩3.3/13点backlog。**本轮只准备交付，未暂存、提交、推送或核验远端，不开始3.3，不关闭史诗/冲刺/回顾。**

项目根：`D:\\UserData\\Documents\\ChatGPT\\软件工程项目`；分支main，真实HEAD/预期提交唯一父基线`{BASELINE}`，标题`feat: appoint active members as administrators`。源码仍是该基线上的未提交工作区。索引SHA-256：`{info['index_sha256_before']}`，暂存为空。仅核对本地origin与origin/main配置及引用存在，没有读取远端凭据或联网。

## 精确范围、规模与指纹

[commit-paths.txt](commit-paths.txt)为UTF-8无BOM、LF、排序去重，每行一个精确文件，无目录或通配符。包含源码/测试/运行探针、首评需修改和原反例、R32-01修前失败/修复/中间失败、原评审独立复验、新版人工及M13差异/补查、接受收口，以及当前规格/决策/度量/冲刺记录。均取本次实际材料，不复制其他故事、不生成ZIP或新源码封存。

| 本次清单（包含交付材料自身） | 实际值 |
| --- | --- |
| 文件数 | {stats['file_count']} |
| 原始字节总大小 | {stats['total_bytes']} 字节（{stats['total_bytes']/1048576:.3f} MiB） |
| 最大文件 | `{stats['largest_file_path']}` |
| 最大文件大小 | {stats['largest_file_bytes']} 字节 |
| 源码、测试、运行工具 | {info['categories']['source_test_runtime']} |
| 当前规格、决策、度量、冲刺文档 | {info['categories']['current_documents']} |
| 开发、人工、接受及本轮交付证据 | {info['categories']['acceptance_evidence']} |
| 首评、修复、独立复验证据 | {info['categories']['review_evidence']} |

[git-delivery-checks.json](git-delivery-checks.json)保存逐文件大小、SHA-256、原字节Git blob OID、属性与转换影响、逐条空白诊断、准确排除路径、版本核对和扫描结果。该JSON避免自递归而不自哈希，但计入总数/大小，暂存/提交后仍逐字节校验其blob。其最终SHA-256由本轮交付回复另给。清单、指南及两个工具脚本均被该JSON指纹覆盖。任何变动均须停下重新核对，不能沿用旧结果。

本轮新增六份交付材料并只追加`evidence/metrics.csv`和`evidence/issues.csv`各一条事实行；旧CSV的完整字节前缀及BOM保持。旧18条度量→19条；R32-01作为同一事件追加，旧68条问题→69条。首评仍需修改，独立关闭依据和接受时刻分别来自原复验及D-218。起始`2026-12-04T15:24:16.581097+08:00`和接受`2026-12-04T18:18:32+08:00`均为工具观测代理，非准确消息/点击时刻或工时；缺测会话/消息、PC/ADR去重计数、个人投入/等待、done后返工及截止留空，不推0、不结算实验。

## 已评审、已接受版本与执行边界

本轮实际重新核对302源码/依赖、3本机构建、{info['version_counts']['reviewed_story_sources']}份故事源码/测试/运行工具、{info['version_counts']['accepted_files']}份接受指纹、607评审文件及准备前保护材料。数量有重叠，不能相加当去重总数。最终源码及本机构建与fix-001交付、原评审round-02和新版人工接受版本一致；源码、原评审/人工/接受manifest原字节保持。当前接受六文档仅按接受清单核对，原交付patch中的修前文档状态仍为历史，不回写旧manifest。

开发历史是995全套实际通过＋64专项（60重跑、4新增），去重覆盖999；最终999只收集。**独立首评实际执行999项一次全量**；修复和round-02后端113文件同字节复用，未再执行/收集。独立复验实际前端583/构建、另8模型、两模式各9组ack、各1原反例、各1真实改密悬挂、完整降级各16组/各自重启及原改密两模式/重启，分列不累加。普通人工点击不冒称精确悬挂/晚响应/竞争验证。

本轮仅实际执行只读文件/属性/hash-object（无-w）/空白/工作区核对及生成交付材料、追加CSV；**未重跑产品测试、构建、Edge或应用服务**。后续`--staged`/`--commit`是待实际操作入口，本轮没有执行，不预填通过。此处blob核对也不替代Git原六项、新clone安装、旧库启动或迁移验收。

## 排除范围

排除个人配置/凭据、.analysis/instance、数据库和数据库备份实体、浏览器资料、依赖、缓存/字节码、frontend/dist及ZIP等封存。仅在本机核对3份构建，不提交；不读取个人数据库、配置或凭据，不复制运行副本。既有修前源码/文档小副本和patch是原失败/修复证据，保留交付，不是个人或数据库备份。四份空的npmrc是隔离工具配置、内容均为空，不是个人npm配置。

以下旧本地项共17个文件（原日志1、缓存16）继续原样保留并精确排除，不读取原日志正文；全路径/摘要见checks.json，不扩为任意未跟踪文件豁免：

- `evidence/acceptance/2.7/backend-target-01.log`
- `evidence/reviews/2.4/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-01/empty-npm-config/cache/`
- `evidence/reviews/2.6/round-02/empty-npm-config/cache/`

文件名/签名及高确定性秘密特征扫描结果保存于checks.json；仅扫描允许交付的文件，不输出秘密。PNG核对指纹，不把特征扫描称为完整秘密审计。没有新增真实邮件、AutoDL或现实数据库操作。

## 换行影响及保留原字节

当前core.autocrlf=true，core.eol/core.safecrlf未显式设置。仓库属性仅编号SQL指定LF，SQL本次无改动。本次全部交付文件的text/eol/filter/working-tree-encoding/ident有效属性均unspecified。对全清单实际使用无-w的hash-object --stdin-paths核对：**默认clean会改变{len(info['newline_conversion']['default_changed'])}份；单次core.autocrlf=false、core.eol=lf改变{len(info['newline_conversion']['preserve_changed'])}份。** 精确路径全集及两次探针stderr分别保留于checks.json。

后文暂存命令只在该命令关闭自动转换，保留CRLF、混合换行及历史额外CR，不修改全局/仓库配置、规则或.gitattributes，不做renormalize。验证器每次重查属性，变化即停止。暂存及提交blob通过Python二进制cat-file --batch逐份比较原始字节（包含checks.json本身），不经PowerShell文本管道转码。SHA-256和Git SHA-1 blob OID分别记录，不混称同一种摘要。

## 历史空白提示的准确范围

相对真实父基线，以保留原字节并设置core.whitespace=cr-at-eol，跟踪修改用diff --check、每份未跟踪新增用no-index --check，**全部交付共{len(white['by_file'])}份文件、{len(white['diagnostics'])}条诊断**。精确行号集合如下（范围含两端）；checks.json保留每一条路径/行号/类型，不做目录级豁免。

| 文件 | 精确行号 | 条数 |
| --- | --- | --- |
{table}

按原字节分类：额外CR（含CRCRLF）{white['byte_class_counts'].get('extra_cr_before_lf',0)}条，实际行尾空格/Tab {white['byte_class_counts'].get('space_or_tab_at_eol',0)}条，其他{white['byte_class_counts'].get('other',0)}条。cr-at-eol只忽略正常CRLF中的单个CR；额外CR不能笼统称空格。历史patch的上下文空行也可能是单个空格，保留原件，不为消除提示格式化历史材料。

默认配置仅跟踪修改的诊断为{len(white['default_tracked_diagnostics'])}条；保留原字节并cr-at-eol时仅跟踪修改为{len(white['preserve_tracked_diagnostics'])}条。这两个范围、全清单诊断及LF/CRLF转换stderr提醒分别记录，不能混用。直接空白命令可能非零；后续验证器要求诊断全集逐条相同，新增或缺失均停止，不能概括成全部可忽略。

## 第一步：工作区核对（后续由A执行）

窗口：普通PowerShell；目录：项目根；无需应用账号。按三批顺序执行，任一失败停止，反馈命令/退出码/输出，勿发送秘密。以下写操作均未代执行。

```powershell
Set-Location -LiteralPath 'D:\\UserData\\Documents\\ChatGPT\\软件工程项目'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '读取HEAD失败，停止。' }}
(Get-Content -LiteralPath 'evidence/acceptance/3.2/commit-paths.txt' -Encoding UTF8).Count
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.2/verify_git_delivery.py --worktree
if ($LASTEXITCODE -ne 0) {{ throw '范围、字节、版本、属性、索引或空白全集不符，停止。' }}
```

预期passed，{stats['file_count']}份/{stats['total_bytes']}字节，main/HEAD及索引与本指南一致，暂存为空，仅保留指定17份排除项。出现其他变动即停止，不能悄悄扩大清单。

## 第二步：精确暂存与索引blob校验

```powershell
git --literal-pathspecs -c core.autocrlf=false -c core.eol=lf add --pathspec-from-file=evidence/acceptance/3.2/commit-paths.txt
if ($LASTEXITCODE -ne 0) {{ throw '暂存失败，停止。' }}
git -c core.quotePath=false -c core.autocrlf=false -c core.eol=lf diff --cached --no-renames --name-only
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存范围失败，停止。' }}
git -c core.autocrlf=false -c core.eol=lf diff --cached --stat
if ($LASTEXITCODE -ne 0) {{ throw '读取暂存统计失败，停止。' }}
git -c core.autocrlf=false -c core.eol=lf -c core.whitespace=cr-at-eol diff --cached --no-renames --check
if ($LASTEXITCODE -notin @(0, 1, 2, 3)) {{ throw '空白检查命令异常，停止。' }}
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.2/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '暂存范围、blob或诊断全集不符，禁止提交。' }}
```

预期路径恰好等于清单、普通文件/stage0、每份blob与封存工作区原字节相同。空白检查允许0—3只是交给验证器逐条判定，不代表检查通过。不要git add .、git add -A或renormalize；失败保留现场，不提交/推送。

## 第三步：提交、提交后blob校验及推送

```powershell
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.2/verify_git_delivery.py --staged
if ($LASTEXITCODE -ne 0) {{ throw '提交前核对失败，停止。' }}
git -c core.autocrlf=false -c core.eol=lf commit -m 'feat: demote administrators while retaining member access'
if ($LASTEXITCODE -ne 0) {{ throw '提交失败，不推送。' }}
.\\.venv\\Scripts\\python.exe -X utf8 evidence/acceptance/3.2/verify_git_delivery.py --commit
if ($LASTEXITCODE -ne 0) {{ throw '提交父版本、范围、blob或空白全集不符，不推送。' }}
git log -1 --oneline
if ($LASTEXITCODE -ne 0) {{ throw '读取提交失败，停止。' }}
git status --short
if ($LASTEXITCODE -ne 0) {{ throw '读取工作区失败，停止。' }}
git push origin main
if ($LASTEXITCODE -ne 0) {{ throw '推送失败，不强推，保留错误。' }}
$story32LocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) {{ throw '读取本地HEAD失败，停止。' }}
$story32RemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) {{ throw '远端未核实，不能声称上传核对完成。' }}
if (($story32RemoteLine -split '\\s+')[0] -ne $story32LocalHead.Trim()) {{ throw '远端main与本地HEAD不一致，停止。' }}
```

预期唯一父版本为本指南基线、提交变更路径全集等于清单、全部blob原字节一致、暂存为空且仅指定17份排除项在本机。推送后远端main与本地HEAD一致；推送/远端核对本轮未执行。原始环境中的忽略构建仅用于本机验收版本核对，新clone须另按锁构建；不把本机blob核对冒称新clone或迁移验证。

## 保留义务

Git六项仍未执行；D22-01 medium/defer/open，固定0006_probe重号、真实检出/旧库启动/未来升级门禁未放行。O26-01仍open/root-cause-unknown，重现继续按context网络/HTTP/解析、request_id及生命周期取证，不记录秘密或自动重放。R1—R3 in-progress；3.2已接受的任命→降级/成员保留段有实际证据，未来3.3真实交接/归属周期、E1-R4余段、完整F7、最终全系统FR/NFR和运行交付继续，不提前计通过。

实验A继续观察至**北京时间2026年12月7日19:56:03**，不提前结算或补缺测时间/返工数。3.3保持backlog，史诗/冲刺/回顾不自动关闭；个人数据库、个人凭据、真实邮件与AutoDL均未操作。
'''


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    print('开始交付核对：不执行Git写操作。',flush=True)
    require(git('rev-parse','HEAD').stdout.decode().strip()==BASELINE,'HEAD变化')
    require(not git('diff','--cached','--name-only').stdout.strip(),'暂存非空')
    index=ROOT/git('rev-parse','--git-path','index').stdout.decode().strip()
    initial=read(PREFIX+'before-state.json')
    require(sha(index.read_bytes())==initial['index_sha256'],'索引变化')
    if not (HERE/'git-delivery-before.json').exists():
        protected_names=set()
        for folder in [HERE,ROOT/'evidence/reviews/3.2']:
            protected_names.update(p.relative_to(ROOT).as_posix() for p in folder.rglob('*') if p.is_file()
                and not (p.parent==HERE and p.name in NEW))
        protected_names.update(DOCS-{'evidence/metrics.csv','evidence/issues.csv'})
        protected_names.update(x['path'] for x in read('evidence/reviews/3.2/fix-001/delivery/manifest.json')['source_files'])
        ledgers={}
        for name in ['evidence/metrics.csv','evidence/issues.csv']:
            raw=(ROOT/name).read_bytes()
            require(not any(r['story_id']=='3.2' for r in csv_rows(raw)),'已有3.2行但无准备前快照')
            ledgers[name]=dict(size=len(raw),sha256=sha(raw),rows=len(csv_rows(raw)),bom=raw.startswith(b'\xef\xbb\xbf'))
        write_json(HERE/'git-delivery-before.json',dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
            head=BASELINE,branch='main',index_sha256=sha(index.read_bytes()),ledgers_before=ledgers,
            preserved_files={p:sha((ROOT/p).read_bytes()) for p in sorted(protected_names)},
            tool_notes=['准备时首次将metrics.csv/issues.csv及baseline.json误按根目录路径读取，均FileNotFound；只读未改文件。'
                        '改用evidence/metrics.csv、evidence/issues.csv及3.2/before-state.json核对。']))
    capture=read(PREFIX+'git-delivery-before.json')
    decision=read(PREFIX+'acceptance-decision.json')
    append_csv('evidence/metrics.csv',dict(story_id='3.2',condition='非实验',started_at=initial['observed_at'],
        accepted_at=decision['accepted_at'],first_review_result='需修改',
        evidence_paths=';'.join([PREFIX+'report.md','evidence/reviews/3.2/round-01/report.md',
            'evidence/reviews/3.2/fix-001/report.md','evidence/reviews/3.2/round-02/report.md',
            PREFIX+'manual-session-01/manual-results.md',PREFIX+'manual-session-01/final-acceptance-summary.md',
            PREFIX+'acceptance-decision.json',PREFIX+'closeout.md']),
        notes='D-218明确接受并done，13点；累计19条149点，第二轮9条81点，余3.3/13点backlog。'
            '起始/接受均工具观测代理，非准确消息/点击或工时。首评需修改，R32-01原评审round-02独立关闭；'
            '原失败、修复、中间失败、独立复验及M13差异/记不清/分段补查保留。'
            '开发995全套+64专项（60重跑/4新增）去重999，最终999仅收集；独立首评实际999全量，'
            '修复/round-02后端同字节复用，未重跑/收集。复验583前端/构建、独立模型和两模式Edge/重启分列；'
            '人工15/15，精确时序引用技术证据。会话/消息/PC/ADR正式去重、投入等待及done后返工观察缺测空，不推0。'
            'Git六项/D22-01、O26-01、R1—R3及未来交接/E1-R4/F7/全系统义务保持。'
            '实验A观察至2026-12-07T19:56:03+08:00未结算。此行在Git交付准备补登，旧18行及BOM原字节保持。'),capture)
    append_csv('evidence/issues.csv',dict(event_id='R32-01',story_id='3.2',
        issue_type='首轮medium/P2旧提醒ack悬挂阻塞新核实后确认',
        description='旧降级提醒ack持续悬挂，新context已核实当前提醒后，全局ack标记阻止新确认/关闭及免密码成员继续。',
        review_id='3.2-round-01',evidence_path='evidence/reviews/3.2/round-01/report.md;evidence/reviews/3.2/round-01/findings.json',
        resolution='原评审round-02独立复验关闭，新增待修0；本次仅补登记，不代关',
        resolved_at=read('evidence/reviews/3.2/round-02/final-scope-audit.json')['observed_at'],
        retest_evidence='evidence/reviews/3.2/fix-001/report.md;evidence/reviews/3.2/round-02/report.md;'
            'evidence/reviews/3.2/round-02/findings.json;evidence/reviews/3.2/round-02/ack-matrix-01/results.json;'
            'evidence/reviews/3.2/round-02/reset-pending-edge-01/results.json',
        notes='同一R32-01只记一个事件，模型/两模式复现不重复计缺陷或done后返工。首评需修改及修前/中间失败保持。'
            '发现精确时刻缺测空；resolved_at沿原复验最终核对观测代理，非消息或修复动作精确时刻。'
            'PC/ADR正式去重计数未汇总，不自创映射或补0；O26-01独立保留根因未知。'),capture)
    for name in NEW:
        target=HERE/name
        if not target.exists(): target.write_bytes(b'')
    names=paths(git('ls-files','--modified','--others','--exclude-standard','-z').stdout)
    names=sorted(set(names)-set(initial['existing_untracked_sha256']))
    for name in names: safe_path(name)
    (HERE/'commit-paths.txt').write_bytes(('\n'.join(names)+'\n').encode('utf-8'))
    info=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline=BASELINE,branch='main',
        index_sha256_before=sha(index.read_bytes()),excluded_paths=sorted(initial['existing_untracked_sha256']),
        self_hash_exclusion=[META],attributes=attributes(names),version_counts=accepted_version(),
        categories=dict(source_test_runtime=len(set(names)&source_paths()),current_documents=len(set(names)&DOCS),
            acceptance_evidence=sum(n.startswith(PREFIX) for n in names),
            review_evidence=sum(n.startswith('evidence/reviews/3.2/') for n in names)))
    require(not info['attributes']['non_unspecified'],'存在转换属性，停止')
    print(f'版本核对通过；{len(names)}份路径，正在逐份核对历史空白。',flush=True)
    rows=whitespace(names)
    byfile=defaultdict(list)
    classes=Counter()
    for row in rows:
        byfile[row['path']].append(row)
        line=(ROOT/row['path']).read_bytes().split(b'\n')[row['line']-1]
        if line.endswith(b'\r'): line=line[:-1]
        label='extra_cr_before_lf' if line.endswith(b'\r') else ('space_or_tab_at_eol' if line.endswith((b' ',b'\t')) else 'other')
        classes[label]+=1
    normal=git('diff','--no-renames','--check',BASELINE,preserve=False,allowed=(0,1,2,3))
    retained=git('-c','core.whitespace=cr-at-eol','diff','--no-renames','--check',BASELINE,allowed=(0,1,2,3))
    info['whitespace']=dict(diagnostics=rows,by_file=dict(byfile),byte_class_counts=dict(classes),
        default_tracked_diagnostics=diagnostics(normal.stdout),preserve_tracked_diagnostics=diagnostics(retained.stdout),
        default_tracked_stderr=normal.stderr.decode('utf-8','replace'),preserve_tracked_stderr=retained.stderr.decode('utf-8','replace'))
    npmrc=[n for n in names if n.endswith('.npmrc')]
    require(all((ROOT/n).stat().st_size==0 for n in npmrc),'隔离npmrc非空')
    findings=[]
    for name in names:
        value=(ROOT/name).read_bytes()
        if value.startswith((b'SQLite format 3\0',b'PK\x03\x04')): findings.append(dict(path=name,kind='database/archive signature'))
        if name.endswith('.png'): continue
        if re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',value): findings.append(dict(path=name,kind='private key marker'))
    require(not findings,'交付文件存在禁止签名/高确定性秘密特征')
    info['exclusion_scan']=dict(scanned_paths=len(names),forbidden_path_or_signature_findings=findings,
        isolated_empty_npmrc=npmrc,personal_configuration_read=False,scope='仅清单路径、数据库/ZIP签名和私钥标记；不把静态特征扫描当完整秘密审计')
    info['execution']=dict(product_tests_rerun=False,build_rerun=False,edge_rerun=False,git_six_executed=False,
        staged_check_executed=False,commit_check_executed=False,git_add_commit_push_executed=False,
        network_or_remote_verification=False,experiment_A_settled=False,
        experiment_A_observe_until='2026-12-07T19:56:03+08:00',D22_01='medium/defer/open',O26_01='open/root-cause-unknown')
    # 元数据不自哈希；文件规模含元数据和指南，以固定点计算，避免递归封存。
    info['newline_conversion']=dict(default_changed=[],preserve_changed=[],default_stderr='',preserve_stderr='')
    info['statistics']=dict(file_count=len(names),total_bytes=0,largest_file_path='',largest_file_bytes=0)
    info['fingerprints']=[]
    (HERE/'git-delivery.md').write_bytes(guide(info).encode('utf-8'))
    write_json(ROOT/META,info)
    payload=('\n'.join(names)+'\n').encode('utf-8')
    for attempt in range(12):
        (HERE/'git-delivery.md').write_bytes(guide(info).encode('utf-8'))
        normal=git('hash-object','--stdin-paths',data=payload,preserve=False)
        retained=git('hash-object','--stdin-paths',data=payload)
        normal_oids=normal.stdout.decode('ascii').splitlines();retained_oids=retained.stdout.decode('ascii').splitlines()
        require(len(normal_oids)==len(retained_oids)==len(names),'hash-object输出数量不符')
        rawoids={n:oid((ROOT/n).read_bytes()) for n in names}
        info['newline_conversion']=dict(default_changed=[n for n,h in zip(names,normal_oids) if rawoids[n]!=h],
            preserve_changed=[n for n,h in zip(names,retained_oids) if rawoids[n]!=h],
            default_stderr=normal.stderr.decode('utf-8','replace'),preserve_stderr=retained.stderr.decode('utf-8','replace'))
        require(not info['newline_conversion']['preserve_changed'],'单次保留方式仍改变字节，停止')
        info['fingerprints']=[dict(path=n,size=(ROOT/n).stat().st_size,sha256=sha((ROOT/n).read_bytes()),raw_git_oid=rawoids[n])
            for n in names if n!=META]
        write_json(ROOT/META,info)
        sizes={n:(ROOT/n).stat().st_size for n in names}
        largest=max(names,key=lambda n:(sizes[n],n))
        stats=dict(file_count=len(names),total_bytes=sum(sizes.values()),largest_file_path=largest,largest_file_bytes=sizes[largest])
        if stats==info['statistics']: break
        info['statistics']=stats
    else: raise AssertionError('自包含统计未收敛')
    require(sha(index.read_bytes())==initial['index_sha256'],'准备过程索引变化')
    require(not git('diff','--cached','--name-only').stdout.strip(),'准备过程出现暂存')
    accepted_version()
    print(json.dumps(dict(result='prepared',statistics=info['statistics'],categories=info['categories'],
        whitespace_files=len(byfile),whitespace_diagnostics=len(rows),default_conversion_files=len(info['newline_conversion']['default_changed']),
        preserve_conversion_files=0,checks_sha256=sha((ROOT/META).read_bytes()),index_unchanged=True),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
