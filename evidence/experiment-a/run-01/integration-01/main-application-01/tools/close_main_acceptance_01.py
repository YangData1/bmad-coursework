"""回归通过后登记真实接受、done及68点；保留旧规格/首评/实验记录。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import csv
import hashlib
import json
import re
import shutil
import subprocess

LAB=Path(__file__).resolve().parent.parent
MAIN=Path('D:/UserData/Documents/ChatGPT/软件工程项目')
PUBLIC=MAIN/'evidence/experiment-a/run-01/integration-01/main-application-01'
AREA=LAB/'main-application-01'
PRODUCT=LAB/'coordinator/main-application-proposal-01/product-manifest.json'
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def copy(src,dst):
    assert not dst.exists(),str(dst)
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);assert dst.read_bytes()==src.read_bytes()
def git(*args):return subprocess.run(['git',*args],cwd=MAIN,capture_output=True,text=True,encoding='utf-8',check=True).stdout.strip()
assert not (PUBLIC/'completion.json').exists(),'不重复登记完成'
authorization=load(PUBLIC/'authorization.json')
regression=load(PUBLIC/'regression/regression-result.json')
http=load(PUBLIC/'regression/http-restart-result.json')
assert regression['backend']=={'tests':541,'errors':0,'failures':0,'skipped':0}
assert regression['frontend']['pass']==292 and regression['build_exit_code']==0
assert http['result']=='passed' and http['check_count']==15 and http['server_stopped'] and http['port_free_after']
products=load(PRODUCT)
for x in products:
    for root in [MAIN,AREA/'validation/project']:
        p=(root/x['path']).resolve();assert p.is_relative_to(root.resolve())
        b=p.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
protected=load(AREA/'protected-before.json')
for x in protected:assert sha((MAIN/x['path']).read_bytes())==x['sha256']
assert git('rev-parse','HEAD')==authorization.get('baseline_commit','7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5')
assert git('diff','--cached','--name-only')==''
for story in ['1.7','2.1']:assert not (MAIN/'evidence/acceptance'/story).exists()
done_at=now();accepted_at=authorization['first_clock_observed_after_acceptance']
decision_text=(MAIN/'decision-log.md').read_text(encoding='utf-8-sig')
assert max(map(int,re.findall(r'^## D-(\d+)',decision_text,re.M)))==188
summary_base='evidence/experiment-a/run-01/integration-01'
summary_file=summary_base+'/final-acceptance-preparation-01/final-acceptance-summary.md'
main_file=summary_base+'/main-application-01/report.md'
observation=dict(status='ongoing_not_a_zero_result',days=7,
    accepted_observed_at=accepted_at,accepted_exact_user_message_at=None,done_recorded_at=done_at,
    operational_window_start=accepted_at,operational_window_end='2026-12-07T19:56:03+08:00',
    window_basis='原批准各故事正式接受后7个日历日；消息精确时刻缺测，以接受后首次显式时钟观测作登记代理',
    actual_rework_observed_until=None,post_done_rework_story_count=None,
    pre_done_interval_excluded_from_post_done_rework=True,new_requirements_tracked_separately=True)
write(PUBLIC/'observation-windows.json',{'1.7':observation,'2.1':observation})

for story,title,key in [
    ('1.7','核对并更新成员的平台账号或课题组关联','1-7-核对并更新成员的平台账号或课题组关联'),
    ('2.1','新增服务器并让有效成员在清单中找到','2-1-新增服务器并让有效成员在清单中找到')]:
    root=MAIN/'evidence/acceptance'/story;root.mkdir(parents=True)
    copy(PRODUCT,root/'accepted-manifest.json')
    record=dict(story_id=story,title=title,story_points=5,status='done',decision_id='D-190',completion_record='D-191',
      user_quote='接受故事'+story+'。',full_user_quote=authorization['user_quote'],
      accepted_at=accepted_at,accepted_at_is_first_tool_observation=True,accepted_exact_message_at=None,done_at=done_at,
      acceptance_summary=summary_file,main_application_evidence=main_file,main_product_files=134,
      original_first_review='通过' if story=='1.7' else '需修改',original_first_review_unchanged=True,
      human_pass_records_shared=68,original_ambiguous_attempts_preserved=3,
      independent_findings_open=0,post_done_observation=observation,accepted_points_project=68,
      git_stage_commit_push_executed=False,personal_database_used=False,real_mail_sent_this_phase=0,
      session_id=None,active_minutes=None,waiting_minutes=None)
    write(root/'acceptance-decision.json',record)
    close=f'''# 故事{story}接受收口：{title}

A已在[完整22项AC/DOD汇总](../../experiment-a/run-01/integration-01/final-acceptance-preparation-01/final-acceptance-summary.md)及68项本人通过记录后明确“接受故事{story}”。接受后首次工具时钟观测{accepted_at}，不是准确消息/点击时刻；主线备份应用和虚构回归通过后，于{done_at}登记done。本故事5点，两故事共同累计68点。

[接受决定](acceptance-decision.json)、[134项已接受产品指纹](accepted-manifest.json)、[主线应用与新回归](../../experiment-a/run-01/integration-01/main-application-01/report.md)。43产品写入路径（40内容增量+3仅换行）及README按已展示方案采用，主线与已评审/本人版本134项原字节一致，旧迁移/依赖锁/批准规则保持，备份在主项目外保留。

本轮新虚构副本后端541通过、指定1项deselect并ignore Git测试模块，前端292通过、构建及15项真实HTTP/进程重启通过；不称全量后端，不重复完整Edge/并发矩阵，也不把历史证据当本次执行。原X/Y首评、Y修复/复验、整合首评/有保留复验/新独立关闭和文案独立复核原件保持。M-10—12原次版本差异原因未知，受控复查另列；65项旧指纹人工+新文字后的3项补查不冒称新版本全量68次重做。

当前适用断言证据支持完成。未来真实登记归属及终态、清单后续维护、真实任免/交接及完整NFR仍按原故事/AC接续，现实跨组采用未验证。1.8/1.9原真实QQ历史保留，本阶段MockSMTP/真实发信0，未操作个人数据库或凭据。

每故事接受后7日观察：代理登记窗口{accepted_at}至2026-12-07T19:56:03+08:00。准确消息时刻缺测；done时刻另记，done前阶段不算done后返工。观察仍进行中，返工计数/实际观测截止空，不提前填0；新增需求另列。

仅同步本故事完成及已授权主线采用，没有Git暂存/提交/推送，HEAD仍共同基线。冲刺评审/回顾未自动完成，不宣布冲刺结束、不开始下一故事。
'''
    (root/'closeout.md').write_text(close,encoding='utf-8')
    spec_name='spec-1-7-profile-update.md' if story=='1.7' else 'spec-2-1-server-list.md'
    spec=MAIN/'_bmad-output/implementation-artifacts'/spec_name
    assert not spec.exists()
    spec.write_text(f'''---
title: '故事{story}：{title}'
type: feature
document_role: post-experiment-mainline-closeout
created: '2026-11-30'
status: done
story_key: '{key}'
baseline_commit: '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
accepted_observed_at: '{accepted_at}'
done_recorded_at: '{done_at}'
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

# 实验后主线故事记录

本文件在实验完成并获得明确接受、主线应用/必要回归通过后建立；不是原开发聊天的输入，不回填Y口头条件或X原冻结规格。正式范围/验收唯一来源仍为planning-artifacts/epics.md故事{story}及其批准索引，本记录不重写或降低契约。

原生状态done，本故事5点；两故事共同累计68点。完整[接受及剩余义务](../../evidence/acceptance/{story}/closeout.md)、[决定](../../evidence/acceptance/{story}/acceptance-decision.json)、[逐AC汇总](../../{summary_file})、[主线采用回归](../../{main_file})。原首评和全部失败/修复历史保持，个人投入/等待/准确聊天ID缺测留空。

AGENTS/project-context中的旧冻结/进度按其历史时点理解，当前状态以原生sprint-status.yaml和以上接受证据接续，规则原文未修改。

真实登记/终态/任免/完整NFR及各自7日观察继续按原合同接续。未授权下一故事或Git暂存提交推送，不自动宣布冲刺结束。
''',encoding='utf-8')

# 仅修改已有两个故事键及更新时间，史诗和回顾字段保持。
status=MAIN/'_bmad-output/implementation-artifacts/sprint-status.yaml'
s=status.read_text(encoding='utf-8-sig')
for key in ['1-7-核对并更新成员的平台账号或课题组关联','2-1-新增服务器并让有效成员在清单中找到']:
    s,count=re.subn(r'(?m)^(  '+re.escape(key)+r': )review\s*$',r'\g<1>done',s)
    assert count==1,key
s=re.sub(r'(?m)^last_updated:.*$',f'last_updated: "{done_at}"',s,count=1)
s+='\n# 2026-11-30 D-190/D-191：A分别明确接受1.7/2.1；43路径主线采用和新虚构回归通过，两个故事done，各5点，累计68点。\n# 原首评/修复/人工差异历史保持。观察截至2026-12-07T19:56:03+08:00（接受后首次工具时钟代理），结果尚空。\n# 10条done、10条backlog；史诗/回顾字段保持，不据此宣布冲刺结束，不启动2.2或其他故事，无Git暂存提交推送。\n# 证据：evidence/acceptance/1.7/closeout.md；evidence/acceptance/2.1/closeout.md；evidence/experiment-a/run-01/integration-01/main-application-01/report.md\n'
status.write_text(s,encoding='utf-8')
assert len(re.findall(r'^  [123]-\d+-.*: done$',s,re.M))==10
assert len(re.findall(r'^  [123]-\d+-.*: backlog$',s,re.M))==10

# 既有指标保留首评与PC/ADR，追加本阶段事实；缺测不补0。
metrics=MAIN/'evidence/metrics.csv'
with metrics.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
for row in rows:
    if row['story_id'] in ['1.7','2.1']:
        assert row['accepted_at']==''
        row['accepted_at']=accepted_at
        row['evidence_paths']+=';evidence/acceptance/'+row['story_id']+'/closeout.md;'+main_file
        row['notes']+=f' 2026-11-30 D-189/D-190/D-191：68项本人通过，M10—12原次差异和复查分列；两段文案经新独立复核292/构建通过并本人补查。A逐项正式接受，accepted_at为接受后首次工具观测代理而非消息精确时刻。主线43路径（40内容+3仅换行）应用且134项同字节，新的虚构回归541后端/指定1排除/另ignore Git模块、292前端/构建及15实际HTTP重启通过。{done_at}登记done，各5点，累计68。原实验首评/PC/ADR保持，不将整合事件回填本行；7日观察至2026-12-07T19:56:03+08:00仍进行中，done前阶段不算done后返工，返工/观测截止及准确聊天ID/个人分钟等待缺测空。无Git暂存提交推送或下一故事/冲刺结束。'
        assert row['post_done_rework']=='' and row['rework_observed_until']==''
with metrics.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

sessions=MAIN/'evidence/work-sessions.csv'
with sessions.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);sfields=r.fieldnames;srows=list(r)
new_sessions=[
 ('E-A-INTEGRATION-MANUAL-01','1.7+2.1','协调聊天内两故事68项本人检查及证据收口','人工验收后续阶段',summary_file,'同一协调聊天的后续阶段，不新增不同聊天数；消息/准确聊天ID/个人投入等待缺测空。真实虚构业务与MockSMTP，65旧指纹+3新文字补查、3次原不明记录不回填；具体回复及本次明确接受见授权。'),
 ('E-A-COPY-REVIEW-01','1.7+2.1','新空白聊天的两段文案独立复核','整合文案后续独立复核',summary_base+'/copy-review-round-01/report.md','操作者新建空白及6.1sol/High/Full access核实；独立292/构建通过/0产品发现；准确聊天ID/起止/消息数/个人投入等待缺测空，不能由工具时刻补造。'),
 ('E-A-MAIN-APPLICATION-01','1.7+2.1','当前协调聊天内已授权主线采用/新虚构回归/done收口','正式采用后续阶段',main_file,'同一协调聊天，不新增已知不同聊天数。工具应用/验证/done时刻分别记录，不是聊天起止或个人分钟。D190明确接受并授权43路径和README；D191验证通过后done/68点，Git索引保持空，待用户自行上传。')]
for wid,story,purpose,condition,evidence,note in new_sessions:
    assert not any(r['work_item_id']==wid for r in srows)
    srows.append(dict(zip(sfields,[wid,story,'',purpose,condition,'','','',evidence,note])))
with sessions.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=sfields);w.writeheader();w.writerows(srows)

with (MAIN/'decision-log.md').open('a',encoding='utf-8') as f:
    f.write(f'''\n\n## D-189 2026-11-30 本人68项检查及两段文案独立复核接续

- **类型/来源**：A分批真实回复；M-66原贴文含旧能力说明，外部两段文案同步后新空白评审通过/0新产品发现，292前端及构建独立通过；A最后逐项回复“M-66R：符合实际情况；M-67：符合实际情况；M-68：符合实际情况”。不把这三句当正式故事接受。
- **证据边界**：68项本人通过，65项原指纹与新版本仅1文件两段文字不同，3项为修后补查；M10—12原次版本差异原因未知不回填。当前134产品/202标准保持，完整22AC按本人/机制/历史/未来分列。首次汇总工具的字段投影/主线换行差异等原件保留，不计产品PC。见[汇总]({summary_file})。
- **历史及限制**：原X首评通过、Y首评需修改/累计PC2、整合R1需修改/R2有保留/R3独立关闭、文案新独立通过均各自保留。现实联系、真实任免、登记/完整NFR和缺测个人统计不补造。

## D-190 2026-11-30 A正式接受故事1.7/2.1并授权按展示方案应用主线

- **操作者原话**：

> 1. 接受故事1.7。
> 2. 接受故事2.1。
> 3. 授权按已展示的方案应用主项目：应用前备份，应用后核验并完成虚构环境回归，保留全部实验历史。不操作个人数据库，不暂存、提交或推送Git。
>
> 完成后请报告应用与回归结果；满足完成条件后同步故事和冲刺状态，并准备准确Git提交清单及上传说明，等待我自行执行。不开始下一故事，不自动宣布冲刺结束。

- **类型/理由/时刻**：两故事分别正式接受+限定主线应用/收口委托，不是Git执行授权；理由未另述。接受后首次显式时钟观测{accepted_at}，非准确消息/点击时刻，精确时刻/聊天ID/个人分钟等待仍空。各7日观察代理窗口至2026-12-07T19:56:03+08:00，done前阶段不算done后返工。
- **准确范围**：已展示43产品路径（40内容增量+3旧测试仅CRLF/LF）、README拟文，应用前20旧产品及README/跟踪等备份，应用后134精确指纹及新虚构回归；个人库/凭据/真实SMTP/AutoDL及Git暂存提交推送不授权。授权原件见[{main_file.rsplit('/',1)[0]}/authorization.json]({main_file.rsplit('/',1)[0]}/authorization.json)。

## D-191 2026-11-30 主线采用及新虚构回归通过，1.7/2.1同步done

- **实际结果**：20旧产品/23新增共43路径按清单采用，另README接续；无删除或新内容冲突，134产品与已评审及本人版本同字节，11项规则/锁/旧迁移保护保持，HEAD仍共同基线、索引空。外部备份和所有实验原件保留。新虚构副本按锁安装，后端541通过/1指定deselect/另ignore Git测试，前端292通过/构建成功，15实际HTTP及进程重启检查通过，回归8042服务停止/端口空闲。无个人库、真实邮件或AutoDL。
- **完成与状态**：D190明确接受、原产品发现独立关闭、68本人检查及当前适用AC/必要回归/文档齐备，于{done_at}登记两故事done、各5点、累计68点；原生10done/10backlog。史诗/回顾字段保持，不自动宣布冲刺结束或开始2.2。真实登记/角色联动/全NFR及7日观察继续，返工结果暂空。
- **交付**：两份接受决定和closeout、两份实验后主线故事记录、原生状态及度量/准备/计划按真实结果接续；准确Git提交清单和上传说明另准备，执行留给A。全过程没有暂存/提交/推送。见[主线报告]({main_file})、[1.7](evidence/acceptance/1.7/closeout.md)、[2.1](evidence/acceptance/2.1/closeout.md)。
''')

for name in ['preparation-tasks.md','sprint-plan.md']:
    p=MAIN/'_bmad-output/implementation-artifacts'/name
    with p.open('a',encoding='utf-8') as f:f.write(f'''\n\n{done_at} D-189—D-191接续：A完成68项本人通过记录并在最终22AC/DOD汇总后逐项明确接受1.7/2.1，另授权按43路径（40内容增量+3仅换行）及README应用主线。应用前备份、应用后134同字节及11规则/锁/旧迁移保护保持；从主线导出全新虚构环境回归541后端/1指定排除/另ignore Git模块、292前端/构建及15实际HTTP重启通过，回归服务停。两故事done各5点，累计68点、10done/10backlog；原68/94点批准基线不改、不换工时，不自动结束冲刺或开始2.2。各7日观察代理从{accepted_at}至2026-12-07T19:56:03+08:00，真实消息精确时刻缺测、done时刻另记，done前阶段不算done后返工，观察结果尚空。原实验/首评/修复/整合/本人差异及工具错误全部保留；未来登记/角色/完整NFR继续。主项目个人库未操作、真实邮件0、无Git暂存提交推送，准备提交清单由A自行执行。入口evidence/acceptance/1.7/closeout.md、evidence/acceptance/2.1/closeout.md及{main_file}。\n''')

report=f'''# 主线应用与新虚构回归结果

A已明确接受故事1.7和2.1，并按展示方案授权备份、采用、虚构回归与满足DOD后收口。接受后首次工具时钟观测{accepted_at}，不冒称消息准确时刻；{done_at}登记done。当前10条done/10条backlog、累计68点，未结束冲刺或开始下一故事。

## 应用

主项目D:\\UserData\\Documents\\ChatGPT\\软件工程项目；HEAD仍7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5，Git索引空、未暂存提交推送。应用前备份在D:\\CourseLabs\\ExperimentA\\run-01\\main-application-01\\backup\\main，含20个原产品、README及既有跟踪/度量/决策原字节；backup-manifest记录大小/SHA。没有数据库或私有配置备份/迁移。

按已展示43路径精确采用：17项内容修改+23项新增，另3份旧测试仅CRLF统一LF，无删除。新增0006/0007原字节，旧0001—0005、依赖锁及AGENTS/project-context保护保持。134产品与独立评审/本人使用版本逐字节一致；应用后重新核验，不重写原X/Y或整合封存。README追加展示的接续及本次正式状态，故事/原生状态/CSV/决定/准备计划按新事实登记，不以旧标准副本覆盖主项目记录。

## 本轮新执行

实际cwd为主线应用后134项逐项导出的D:\\CourseLabs\\ExperimentA\\run-01\\main-application-01\\validation\\project。全新依赖、虚构库/8账号/合法唯一head、MockSMTP、空个人配置根、独立home/cache/temp；未复用人工数据库、凭据或浏览器资料，不接个人库。完整命令、环境策略、日志和实际开始结束见regression/。

| 验证 | 实际结果 |
| --- | --- |
| 后端约定回归 | 541通过、0失败/错误；指定1项deselect，另ignore Git checkout模块，不称全量 |
| 前端 | 292/292通过，0失败/跳过 |
| 构建 | 成功，新3文件摘要留证 |
| 真实HTTP | 主管修改甲原关联→另一成员查新键/旧键无对应；普通成员管理读取/新增拒绝；新增清单/初始状态版本/三位毫秒Z/同名拒绝不覆盖/另一成员读取 |
| 实际进程重启 | 保留原Cookie，原甲关联/版本/邮箱与清单ID/版本/时间保持，第三连接公开落库逐字段一致；共15项检查通过 |
| 服务及输入 | 本轮8042服务停止、端口空闲；主线和运行副本134项及11保护文件保持 |

本轮没有重复完整Edge/并发/回滚矩阵；此前同字节独立证据按原范围接续，不把旧541/292或34专项相加，也不把本次HTTP说成A本人再次操作。68本人通过及新文案补查已在接受前完成；3次原版本差异历史保留。

指定排除：--ignore=backend/tests/test_git_checkout.py；--deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints。前者会暂存Git，后者依赖副本没有的Git历史；本阶段不为了完整数量运行它们。

## 完成及剩余义务

两故事当前适用AC证据/独立问题关闭/本人68项与明确接受、主线采用及必要回归和文档齐备；原生done、各5点、累计68点。两份evidence/acceptance/1.7及2.1接受决定/closeout和实验后主线故事记录同步。史诗与回顾字段保持，不自动宣布冲刺结束或启动2.2。

未来登记稳定归属/终态、清单修正停用启用、真实任免交接与完整NFR仍按原故事接续；现实跨组采用/真实资源事实未验证。本阶段真实邮件0、个人库/凭据及AutoDL未操作。

每故事7日观察代理窗口{accepted_at}至2026-12-07T19:56:03+08:00；准确消息时刻缺测，done时刻单列，done前区间不当done后返工。观察进行中，返工数量/实际观测截止留空，新需求另列。准确聊天ID/个人分钟/等待继续空，不能用墙钟或点数换算。

Git提交清单及上传步骤另交由A自行执行，本助手没有暂存、提交或推送。
'''
(PUBLIC/'report.md').write_text(report,encoding='utf-8')
prefix=f'''# 当前：故事1.7与2.1已接受并应用主线，累计68点

A逐项明确接受两故事并授权主线采用。应用前备份、43产品路径（40内容增量+3仅换行）应用及134同字节核验完成；新虚构环境后端541通过/1指定排除/另ignore Git模块，前端292通过、构建与15项实际HTTP/进程重启通过。于{done_at}同步两故事done、各5点、累计68点；10条done/10条backlog。

[主线应用与回归](evidence/experiment-a/run-01/integration-01/main-application-01/report.md)、[故事1.7接受](evidence/acceptance/1.7/closeout.md)、[故事2.1接受](evidence/acceptance/2.1/closeout.md)。各7日观察至2026-12-07T19:56:03+08:00（接受后首次工具时钟代理），目前未结算返工；精确消息时刻缺测、done时刻另记。

原实验首评、所有修复/有保留/独立关闭及本人差异记录保持。个人数据库未操作，新增0006/0007尚未在个人库执行。无Git暂存/提交/推送；冲刺评审/回顾与未来登记/角色/全NFR继续，不自动宣布冲刺结束或开始下一故事。以下保留各历史时点。

'''
readme=MAIN/'README.md';readme.write_bytes(prefix.encode('utf-8')+readme.read_bytes())
completion=dict(completed_at=done_at,accepted_observed_at=accepted_at,story_status={'1.7':'done','2.1':'done'},
      points_each=5,accepted_points=68,done_stories=10,backlog_stories=10,source_product_files_verified=134,
      protected_files_verified=len(protected),backend_passed=541,backend_designated_deselected=1,backend_git_module_ignored=True,
      frontend_passed=292,build_passed=True,http_restart_checks=15,observation=observation,
      main_product_applied=True,personal_database_used=False,real_mail_sent=0,git_write=False,next_story_started=False,sprint_end_declared=False)
write(PUBLIC/'completion.json',completion)
for script in ['apply_main_accepted_01.py','run_main_regression_01.py','verify_main_http_restart_01.py','close_main_acceptance_01.py']:
    copy(LAB/'coordinator'/script,PUBLIC/'tools'/script)
for x in products:
    assert sha((MAIN/x['path']).read_bytes())==x['sha256']
for x in protected:assert sha((MAIN/x['path']).read_bytes())==x['sha256']
assert git('diff','--cached','--name-only')==''
print(json.dumps(completion,ensure_ascii=False,indent=2))
