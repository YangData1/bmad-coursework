"""合并正式264项AC和同版本证据谱系；不把旧执行写成本轮新执行。"""
from batch import *
import collections
import re
import xml.etree.ElementTree as ET

epics=ROOT/'_bmad-output/planning-artifacts/epics.md'
formal=re.findall(r'\*\*AC-(\d+\.\d+)-(\d+)\s+([^\n]+)',epics.read_text(encoding='utf-8-sig'))
assert len(formal)==264
counts=collections.Counter(s for s,n,t in formal)
accepted=json.loads((ROOT/'evidence/acceptance/3.3/accepted-manifest.json').read_text(encoding='utf-8'))
lineage=[]
for entry in accepted['source_files']+accepted['build_files']:
    current=digest(ROOT/entry['path'])
    lineage.append(dict(path=entry['path'],accepted_sha256=entry['sha256'],current_sha256=current,same=current==entry['sha256']))
changed=[r['path'] for r in lineage if not r['same']]
assert changed==['backend/tests/test_git_checkout.py']
save(OUT/'reuse-lineage.json',dict(accepted_source_files=318,accepted_build_files=3,only_changed_file=changed,
    added_test='backend/tests/test_git_checkout_isolation.py',production_frontend_migrations_locks_same=True,files=lineage,
    reuse_basis='3.3独立1099/619及当前已接受人工；D22仅测试设施修复独立通过，正常产品字节一致；本批冷检出319源码及3新构建再次核对'))

index=[];summary_map={}
for story,n in counts.items():
    close=ROOT/f'evidence/acceptance/{story}/closeout.md'
    links=re.findall(r'\]\(([^)]+summary[^)]*\.md)\)',close.read_text(encoding='utf-8-sig'))
    summary=(close.parent/links[0]).resolve();lines=summary.read_text(encoding='utf-8-sig').splitlines()
    groups=[];group=[]
    def finish():
        if group:groups.append(list(group));group.clear()
    for i,line in enumerate(lines,1):
        if line.startswith('|'):group.append((i,line))
        else:finish()
    finish()
    candidates=[]
    for group in groups:
        rows={}
        for lineno,line in group:
            first=line.split('|')[1].strip().replace('**','')
            exact=re.match(r'AC-'+re.escape(story)+r'-(\d+)\b',first)
            numbered=re.match(r'^(\d{2})(?:\s|$)',first)
            match=exact or numbered
            if match and 1<=int(match[1])<=n:rows[int(match[1])]=dict(line=lineno,text=line)
        candidates.append(rows)
    selected=max(candidates,key=len)
    if set(selected)!=set(range(1,n+1)):raise AssertionError(f'{story}: 无法找到完整逐AC对照，实际{sorted(selected)}，不能自动填通过')
    summary_map[story]=dict(path=summary.relative_to(ROOT).as_posix(),sha256=digest(summary),ac_rows=n)
    for s,num,title in formal:
        if s!=story:continue
        record=selected[int(num)]
        index.append(dict(ac=f'AC-{story}-{num}',title=title.rstrip('*。'),story=story,
            accepted_summary=summary.relative_to(ROOT).as_posix(),line=record['line'],original_evidence_row=record['text'],
            acceptance_record=f'evidence/acceptance/{story}/acceptance-decision.json',closeout=str(close.relative_to(ROOT)).replace('\\','/'),
            status='已接受故事逐AC证据复用；后续实体义务按跨故事矩阵接续，非本批逐项新执行'))
save(OUT/'ac-index.json',dict(formal_ac_count=264,mapped_ac_count=len(index),stories=summary_map,rows=index))
markdown=['# 正式264项AC证据索引','',
    '每行连接正式AC与对应已接受汇总的原逐项证据；旧汇总中的待接受/未来未验是历史时点，由各closeout及后续故事接续。索引完整不等于本轮新做264次操作，也不替代FR/NFR/跨故事矩阵或O26风险处置。','',
    '| AC | 正式标题 | 已接受逐AC汇总与行号 |','| --- | --- | --- |']
for row in index:
    markdown.append(f'| {row["ac"]} | {row["title"]} | {row["accepted_summary"]}:{row["line"]} |')
(OUT/'ac-index.md').write_text('\n'.join(markdown)+'\n',encoding='utf-8')

logpath=ROOT/'evidence/reviews/3.3/round-01/backend-full-independent.utf8.log'
log=logpath.read_text(encoding='utf-8');shared=[];roles=[]
for line in log.splitlines():
    for marker,target in [('NFR1_23 ',shared),('HEAD_TRANSFER_NFR1 ',roles)]:
        if marker in line:target.append(json.loads(line.split(marker,1)[1]))
assert len(shared)==8 and sum(len(v['checks']) for v in shared)==96
for identity in shared:
    assert identity['positive_ids']
    for case in identity['checks']:
        assert case['shared_registrations']==case['research_groups']==case['emails']==0
        if isinstance(case['expected'],int):assert case['expected']==case['actual']
assert len(roles)==12 and all(r['unauthorized_shared_items']==0 and r['valid_shared_positive'] for r in roles)
verification=json.loads((ROOT/'evidence/reviews/3.3/round-01/verification.json').read_text(encoding='utf-8'))
rounds=verification['backend']['nfr2_rounds'];assert len(rounds)==30
assert collections.Counter(r['category'] for r in rounds)==dict(A=10,B=10,C=10)
assert all(r['passed'] and r['independent_connections']==2 for r in rounds)
junit=list(ET.parse(ROOT/'evidence/reviews/3.3/round-01/backend-full-independent.xml').iter('testcase'))
assert len(junit)==1099 and all(c.find('failure') is None and c.find('error') is None and c.find('skipped') is None for c in junit)
save(OUT/'nfr-evidence.json',dict(execution_kind='复用当前业务同字节的3.3独立执行，非本批重新运行',source=str(logpath.relative_to(ROOT)),log_sha256=digest(logpath),
    shared_identity_matrix=shared,shared_checks=96,role_matrix=roles,nfr2_rounds=rounds,
    nfr2_categories=dict(A=10,B=10,C=10),all_unauthorized_shared_fields_zero=True,
    positive_data_present=True,backend_junit_cases=1099,
    browser_evidence=['evidence/reviews/3.3/round-01/back-shared-01/results.json','evidence/reviews/3.3/round-01/navigation-race-01/results.json'],
    boundaries='API内容/实际共享正对照、浏览器缓存/旧页分别查证；合法member/admin/原H读取不算泄露；30轮不是吞吐承诺'))

modules=collections.Counter(c.attrib.get('classname','') for c in junit)
save(OUT/'latest-backend-case-index.json',dict(execution_kind='复用独立3.3实际1099通过',
    cases=[dict(module=c.attrib.get('classname'),name=c.attrib.get('name')) for c in junit],modules=modules))
print(json.dumps(dict(formal_ac=264,mapped_ac=len(index),stories=len(summary_map),nfr1_checks=96,role_identities=12,nfr2_rounds=30,only_source_change=changed)))
