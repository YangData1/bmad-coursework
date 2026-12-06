"""Finalize only the documents and decisions authorized in the reviewed proposal."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
STAMP = '2026-12-05T02:07:59+08:00'
QUOTE = '确认收口，保留O26及其他边界'

def append(name, content):
    p = ROOT / name
    if content.strip().encode('utf-8') in p.read_bytes():
        raise RuntimeError('Content already appended: ' + name)
    with p.open('ab') as stream:
        stream.write(('\n\n' + content.strip() + '\n').encode('utf-8'))

for i in [1,2,3]:
    p = ROOT / f'_bmad-output/implementation-artifacts/epic-{i}-retro-2026-12-05.md'
    text = p.read_text(encoding='utf-8-sig')
    text = text.replace('document_status: proposal-awaiting-human-confirmation', 'document_status: finalized')
    text = text.replace('proposed_verdict: accepted-with-open-items', 'verdict: accepted-with-open-items')
    text = text.replace('headless: false', "headless: false\nconfirmation_decision: D-223\nconfirmed_at: '"+STAMP+"'")
    text = text.replace('（待确认）', '（已确认）')
    # Keep the evidence analysis intact; replace the draft opening and pending-decision footer.
    start = text.index('\n\n', text.index('# 史诗'))
    next_heading = text.index('\n## 史诗概况与证据', start)
    opening = ('\n\nA在完整提案展示后明确“'+QUOTE+'”（D-223）。本史诗结论为accepted-with-open-items；'
               '原生史诗及史诗回顾均已同步done。确认后首次工具观测为'+STAMP+'，不是消息精确时间或工时。'
               '本次顺序核对已有独立评审和运行证据，无子agent；未重新进行全源码逐行审查或重做本人验收。'
               '下文保留形成建议的证据和分析，具体建议均按D-223确认范围执行；未决风险/观察不随状态收口销项。\n')
    text = text[:start] + opening + text[next_heading:]
    text = text.replace('本文件不执行，只有A确认后才写', '已按D-223由原生工具同步')
    text = text.replace('待A确认。', '已获D-223确认并同步。')
    text = text.replace('确认前不写', '已按D-223同步')
    text = text.replace('确认前不执行', '已按D-223执行')
    footer = text.index('\n## 待决定')
    text = text[:footer] + ('\n## 正式决定与后续边界\n\n'
        'A已确认[完整提案](../../evidence/sprints/sprint-2/closeout-proposal.md)，'
        '本史诗及回顾done，R1—R3均done，第二轮正式结束。原二十条故事/162点保持；'
        'O26继续open/root-cause-unknown，D22既有closed/verified保持。实验A继续观察至2026-12-07 19:56:03北京时间，'
        '未到期不结算；现实核对、SM-2及课程要求待对应证据。不修改规则或产品，不暂存/提交/推送，不宣布项目完成。'
        '正式原话、状态范围和时间口径见[收口决定](../../evidence/sprints/sprint-2/closeout-decision.json)。\n')
    p.write_text(text, encoding='utf-8')

decision = dict(decision_id='D-223', decision_type='普通收口确认，非人工否决或实质修改AI输出',
    user_quote=QUOTE, user_exact_message_at=None, confirmation_observed_at=STAMP,
    time_basis='明确确认后首次工具时钟观测代理；不是消息准确时刻、点击时间或工时',
    head='5f9d499403d66078275ed6ca05dff640e671a13b', branch='main',
    sprint_2_closed=True, sprint_2_accepted_stories=10, sprint_2_accepted_points=94,
    project_accepted_stories=20, project_accepted_points=162,
    epics={str(i):{'native_status':'done','retrospective_status':'done','verdict':'accepted-with-open-items'} for i in [1,2,3]},
    action_items={f'sprint-1-R{i}':'done' for i in [1,2,3]},
    O26_status='open/root-cause-unknown', D22_status='closed/verified',
    D222_scope='仅当前已验证版本用于本次课程交付的剩余风险接受；不是修复、生产适用或全系统无保留通过',
    experiment_A_observe_until='2026-12-07T19:56:03+08:00', experiment_A_settled=False,
    teacher_acceptance=False, external_value_SM2_verified=False, project_closed=False,
    personal_database_used=False, real_mail_attempts=0, subagents=0, product_tests_rerun=False,
    git_staged_committed_or_pushed=False,
    plan_checkpoint_gap='未定位单独命名的S2-D5综合复核记录；不补造会议或倒填日期',
    proposal='evidence/sprints/sprint-2/closeout-proposal.md')
(ROOT/'evidence/sprints/sprint-2/closeout-decision.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

closeout = '''# 第二轮冲刺正式收尾（D-223）

A在完整提案及三个史诗回顾拟文展示后明确：“确认收口，保留O26及其他边界”。第二轮据此正式结束；确认后首次工具观测2026-12-05T02:07:59+08:00，仅作结束代理，非准确消息时刻或工时。

## 已结束的范围

- 第二轮2.2—2.8、3.1—3.3共十条94点全部正式接受，无未接受故事结转；全项目二十条162点保持，不新增点数。
- 史诗1九条63点、史诗2八条65点、史诗3三条34点，原生史诗各done；三项史诗回顾各done，正式结论均accepted-with-open-items。
- R1—R3已由原生工具从in-progress同步done：有实际落实、中途检查及全轮真实评价；继续沿用指导方式，不写零重复、量化节省工时或取消必要独立评审。
- 第二轮产品评审及个人回顾讨论已完成：本人评价成果达预期，指引更清晰，准备/重复检查和目录聊天交接负担减少；过程可以适应，暂无新增调整诉求。不补造具体最佳做法、原因、次数或工时。

本次按[提案](closeout-proposal.md)复用同版本独立评审/运行/本人证据，补核接受、规格、Git历史、当前架构快照与版本关系；不冒称新增全源码独立审查或另一轮完整业务执行。S2-D5未定位独立综合复核记录，保留缺口，不补造会议。

## 版本与证据

当前main / `5f9d499403d66078275ed6ca05dff640e671a13b`，标题`test: validate system delivery and document O26 risk`。已核对与原验证候选对应，当前源码/构建保持。本次文档/状态变更仍未提交，不把它们说成已上传。

[评审](review.md)、[个人回顾](retrospective.md)、[正式决定](closeout-decision.json)、[接受审计](closeout-preparation/acceptance-and-version.json)、[状态执行记录](closeout-execution/status-update-01.json)及同目录02—04、[系统独立复核](../../reviews/system-verification-2026-12-05/round-01/report.md)分别保留其执行范围。

## 继续开放的边界

O26继续open/root-cause-unknown，D-222只接受当前已验证版本用于本次课程交付的剩余风险；身份核实失败、操作中断、未保存名称/说明草稿丢失及未知频率/范围保留，不等于修复、生产适用或全系统无保留通过。后续取证排查责任保持。D22已有独立closed/verified，不回改历史未执行与修前失败。

实验A继续观察至2026-12-07 19:56:03北京时间，未到截止不提前结算、不重做X/Y。现实管理员/接班人核对、外部价值SM-2和教师门禁仍待对应证据；课程PPT要求、真实人工修改/否决、AI声明、复现交付及10分钟录屏进入下一阶段核对，不因本次收口认定全部满足。

既有原日志与三处npm缓存本机保留排除。没有新功能、规则修改、个人库/凭据、真实邮件或AutoDL操作，没有暂存/提交/推送。史诗完成、史诗回顾完成和冲刺结束均不等于项目交付完成。
'''
(ROOT/'evidence/sprints/sprint-2/closeout.md').write_text(closeout,encoding='utf-8')

summary = ('## 2026-12-05 正式收口接续（D-223）\n\n'
    'A在完整提案展示后明确“'+QUOTE+'”，确认后首次工具观测'+STAMP+'，仅为记录代理。'
    '第二轮十条94点全部接受并正式结束；三史诗/三项史诗回顾及R1—R3均已同步done，'
    '三史诗结论accepted-with-open-items。原二十条162点保持，不重做本人验收或同版本套件。'
    'O26继续open/root-cause-unknown，D-222仅课程风险接受，D22既有closed/verified；'
    '实验A至2026-12-07 19:56:03北京时间继续观察、不提前结算。'
    'S2-D5独立综合复核记录未定位，不补造。现实核对、外部价值SM-2、课程交付/录屏仍待核对；'
    '不宣布项目完成。详见[正式收尾](closeout.md)与[决定](closeout-decision.json)。'
    '上文待确认/未关闭描述保留原时点，由本段接续。')
for name in ['review.md','retrospective.md','progress.md','closeout-proposal.md']:
    append('evidence/sprints/sprint-2/'+name, summary)

plan_summary = ('## 当前收尾入口（D-223，2026-12-05）\n\n'
    'A明确“'+QUOTE+'”；第二轮十条94点全部接受并正式结束，确认代理'+STAMP+'。'
    '三史诗/三项回顾及R1—R3均done，三史诗结论accepted-with-open-items；总二十条162点保持。'
    '原计划/历史条目不倒填，O26、D-222范围、实验A原截止、现实/课程未验证义务继续。'
    '实际记录见[第二轮正式收尾](../../evidence/sprints/sprint-2/closeout.md)。'
    '不表示项目交付完成，本次不暂存/提交/推送。')
append('_bmad-output/implementation-artifacts/sprint-plan.md',plan_summary)
for i in [1,2,3]:
    append(f'_bmad-output/implementation-artifacts/epic-{i}-context.md',
        f'## 史诗{i}正式收口接续（D-223，2026-12-05）\n\n'
        'A在完整提案展示后明确“'+QUOTE+'”；本史诗及史诗回顾均done，结论accepted-with-open-items。'
        '二十条故事162点全部正式接受；第二轮正式结束，R1—R3均done，原历史快照由本段接续。'
        'O26继续open/root-cause-unknown、D-222仅课程风险接受、D22已有独立closed/verified；'
        '实验A至2026-12-07 19:56:03北京时间继续观察，不提前结算。现实核对、SM-2及课程门禁继续待证，项目不关闭。'
        f'见[本史诗回顾](epic-{i}-retro-2026-12-05.md)及[第二轮收尾](../../evidence/sprints/sprint-2/closeout.md)。')
log=ROOT/'decision-log.md'
ids=[int(m) for m in re.findall(r'^## D-(\d+)\b',log.read_text(encoding='utf-8-sig'),re.M)]
if max(ids)!=222: raise RuntimeError('Decision-log head changed; do not overwrite or duplicate')
append('decision-log.md', '''## D-223 2026-12-05 A确认第二轮及三个史诗收口，保留O26及其他边界

- **用户原话**：“确认收口，保留O26及其他边界”。这是完整提案展示后的普通收口确认，不是人工否决/实质修改AI输出，不计入课程至少五条的相应数量。
- **时间口径**：确认后首次工具观测2026-12-05T02:07:59+08:00，非准确消息/点击时间或个人工时；不倒填为最后故事接受时刻。
- **确认范围**：第二轮十条94点全部接受并正式结束；三史诗九/八/三条、63/65/34点全部完成，原生史诗和史诗回顾均done；三个正式回顾verdict均accepted-with-open-items。R1—R3有实施、中途与全轮真实反馈，均从in-progress转done，继续沿用指导做法。二十条故事162点保持，不新增功能/点数或重做本人验收。
- **评价边界**：本人“整体达到了我的预期，基本功能都实现了”；R1更清晰，R2/R3负担减少；过程“目前感觉可以适应”，暂无调整诉求。未指定具体最佳做法，不补造理由、量化节省、零重复或缺测工时。S2-D5独立综合复核记录未定位，保留缺口不补造会议。
- **风险及接续**：O26继续open/root-cause-unknown，D-222仅当前已验证版本/本次课程交付剩余风险接受，不代表根因解决、生产适用或全系统无保留通过；D22既有独立closed/verified保持。实验A仍至2026-12-07 19:56:03北京时间，不提前结算、不重做X/Y。现实管理员/外部价值SM-2、课程原页要求/真实人工修改证据/AI声明/录屏等下一阶段核对，不宣布整个项目完成。
- **实际操作**：只按完整提案更新文档/状态并核对保护，复用已有同版本独立/运行证据；不修改项目规则或业务，不操作个人库/凭据/真实邮件/AutoDL，不启动子agent，不暂存提交推送。
- **证据**：[正式收尾](evidence/sprints/sprint-2/closeout.md)、[决定记录](evidence/sprints/sprint-2/closeout-decision.json)、[完整已确认提案](evidence/sprints/sprint-2/closeout-proposal.md)、[两批本人反馈及回顾](evidence/sprints/sprint-2/retrospective.md)与三份史诗回顾。
''')
print(json.dumps(dict(decision='D-223',sprint_2_closed=True,project_closed=False,experiment_A_settled=False,status_logs=4)))
