"""Apply only the six approved documentation/status changes after explicit acceptance."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
ACCEPTANCE = ROOT / 'evidence/acceptance/3.1'
STAMP = datetime.now(timezone(timedelta(hours=8))).isoformat()


def append(name, text):
    path = ROOT / name
    raw = path.read_bytes()
    newline = '\r\n' if b'\r\n' in raw else '\n'
    path.write_bytes(raw + (newline * 2 + text.strip().replace('\n', newline) + newline).encode('utf-8'))


if __name__ == '__main__':
    assert (OUT / 'preflight.json').is_file()
    assert not (ACCEPTANCE / 'acceptance-decision.json').exists()
    assert not re.search(r'^## D-215\b', (ROOT / 'decision-log.md').read_text(encoding='utf-8'), re.M)
    common = ('A在逐AC最终验收汇总后明确“接受故事3.1”（D-215）。原首评“需修改”保持，R31-01已由原评审round-02独立关闭，新增待修产品问题0项；'
              '新版虚构隔离环境M01—M15及必要澄清/补查实际反馈齐备。原生/规格done，本故事8点，累计18条136点；第二轮已接受8条68点，剩3.2/3.3两条26点。'
              'Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及正式降级/交接/E1-R4余段/完整F7/最终全系统义务继续。'
              '实验A仍观察至2026-12-07T19:56:03+08:00，不提前结算。原误用主管窗口、登记编号归属差异和证据断言失败/重新核对历史保留。'
              '甲ID2当前登记7、主管ID1当前登记6，副本已停止、数据库保留；只同步文档状态，源码/构建/规则/迁移/锁/Git索引保持。'
              '不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始3.2，不自动关闭史诗/冲刺/回顾。')
    readme = ROOT / 'README.md'
    prefix = '# 当前：故事3.1已明确接受并done，累计18条136点\n\n' + common + '\n\n' + (
        '[接受收口](evidence/acceptance/3.1/closeout.md)、[接受决定](evidence/acceptance/3.1/acceptance-decision.json)、'
        '[最终逐AC汇总原件](evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)、'
        '[本人过程/差异/补查](evidence/acceptance/3.1/manual-session-01/manual-results.md)、'
        '[原评审独立复验](evidence/reviews/3.1/round-02/report.md)、'
        '[完整源码差异及修复增量](evidence/reviews/3.1/fix-001/delivery/manifest.json)、'
        '[接受材料指纹](evidence/acceptance/3.1/accepted-manifest.json)。'
        '本轮收口未执行后端935全量；原932+3分批覆盖、最终/首评90子集及复验前端555/两模式Edge沿原口径，不重复累加。'
        '下方旧“当前”、review/待复验/等待接受与旧点数均为阶段历史，不覆盖本次明确接受；原人工汇总及human_acceptance=null原件不回写。\n\n')
    readme.write_bytes(prefix.replace('\n', '\r\n').encode('utf-8') + readme.read_bytes())
    sprint = ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml'
    raw = sprint.read_bytes()
    old = '3-1-任命有效成员为管理员并分担管理工作: review'.encode('utf-8')
    assert raw.count(old) == 1
    raw = raw.replace(old, '3-1-任命有效成员为管理员并分担管理工作: done'.encode('utf-8'), 1)
    raw, count = re.subn(rb'(?m)^last_updated: "[^"]+"', ('last_updated: "' + datetime.fromisoformat(STAMP).strftime('%m-%d-%Y %H:%M') + '"').encode(), raw)
    assert count == 1
    sprint.write_bytes(raw)
    append(sprint.relative_to(ROOT).as_posix(), '''# 2026-12-04 D-215：A在最终逐AC汇总后明确接受3.1，原生/规格done，累计18条136点；第二轮8条68点，余2条26点。
# 原评审round-02关闭R31-01，新增待修产品问题0；新版人工15/15及窗口/编号差异和补查历史保持。
# Git六项/D22-01、O26-01、R1—R3及未来降级/交接/E1-R4/全系统义务保持，实验A原截止不变。
# 不开始3.2，不暂存提交推送，不自动关闭史诗/冲刺/回顾；原review注释为历史。
# 证据：evidence/acceptance/3.1/acceptance-decision.json、closeout.md。''')
    spec_path = ROOT / '_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md'
    raw = spec_path.read_bytes()
    assert raw.count(b"status: 'in-review'") == 1
    spec_path.write_bytes(raw.replace(b"status: 'in-review'", b"status: 'done'", 1))
    append(spec_path.relative_to(ROOT).as_posix(), '''## 2026-12-04正式接受接续（D-215）

在完整冻结规格不变的前提下，原评审round-02已独立关闭R31-01、无新增待修产品问题；A在新版虚构隔离副本完成15项本人检查及必要补查，并在最终逐AC汇总后明确“接受故事3.1”。本规格与原生状态同步done，累计18条136点，余3.2/3.3两条26点；先前review/open/人工空的段落是原阶段历史，不回改原失败或等待接受汇总。

接受依据：[接受决定](../../evidence/acceptance/3.1/acceptance-decision.json)、[收口](../../evidence/acceptance/3.1/closeout.md)、[逐AC汇总](../../evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)、[本人差异及补查](../../evidence/acceptance/3.1/manual-session-01/manual-results.md)、[独立复验](../../evidence/reviews/3.1/round-02/report.md)。正常选择/任命/取消/纠错焦点由本人操作，精确晚响应与焦点竞争引独立实际DOM证据。源码/构建不变，不重新跑同字节产品测试，不把935收集写为全量通过。

Git六项未执行、D22-01 medium/defer/open、O26-01 root-cause-unknown、R1—R3及未来正式降级/交接/E1-R4/F7/全系统义务保持。实验A观察至2026-12-07T19:56:03+08:00不提前结算；不开始3.2或Git暂存提交推送，不自动关闭史诗/冲刺。''')
    append('_bmad-output/implementation-artifacts/epic-3-context.md', '''## 当前接受状态（2026-12-04，D-215）

3.1已在原评审round-02关闭R31-01、新版本人15项及补查完成、A明确“接受故事3.1”后同步done。本故事8点，累计18条136点，余3.2/3.3两条26点；本史诗仍in-progress，后两条backlog，没有开始3.2。原Goal进入史诗前的17条128点及“本次只授权3.1”为历史起点，不覆盖当前接受。

真实任命段完成：甲原member会话取得admin并实际审核/清单管理、保留本人登记边界；head仍原唯一ID1/version1。人工误用主管窗口/全局登记编号口述反向及补查原样保留，最终甲登记7、主管登记6，虚构副本停止。正式降级/交接、真实角色/归属周期、E1-R4余段及完整F7/全系统义务仍后续；Git六项/D22-01、O26-01、R1—R3和实验A原观察截止保持。

当前入口：[接受收口](../../evidence/acceptance/3.1/closeout.md)、[接受决定](../../evidence/acceptance/3.1/acceptance-decision.json)、[原最终汇总](../../evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)。''')
    append('decision-log.md', '''## D-215 2026-12-04 A明确接受故事3.1

- **用户原话**：“接受故事3.1”；在15项本人检查及必要补查、逐AC最终验收汇总后明确接受，未另述理由。
- **时刻**：接受后首次显式工具时钟观测`2026-12-04T14:59:40+08:00`，为接受记录代理，不是准确消息/点击时刻或个人工时。
- **结果及边界**：''' + common + '''
- **证据**：[接受决定](evidence/acceptance/3.1/acceptance-decision.json)、[接受收口](evidence/acceptance/3.1/closeout.md)、[逐AC最终汇总原件](evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md)、[本人结果及差异](evidence/acceptance/3.1/manual-session-01/manual-results.md)、[原评审独立复验](evidence/reviews/3.1/round-02/report.md)。原首评需修改/open、修前/中间失败、等待接受/human_acceptance=null及人工差异原件保持，当前决定另存。
- **真实性**：本次仅文档收口和指纹/状态核对，未重跑后端935全量或前端套件；原932+3分批覆盖与最终/首评90重跑子集不累加，复验555/两模式Edge沿原独立证据。本人实际正常交互与精确并发/晚响应技术证据分开，未提供的CSS尺寸/缩放/工时不补造；接受不等同全系统、教师门禁或现实外部价值。''')
    append('evidence/sprints/sprint-2/progress.md', '''## 2026-12-04 故事3.1明确接受并done（D-215）

''' + common + '''

第二轮10条94点中已接受8条68点，剩3.2（13点）和3.3（13点），共2条26点；首轮十条68点不重算。不据点数推个人工时或容量保证；史诗/冲刺/回顾不自动关闭。R1—R3具体三项一批指导、版本/角色预检和必要补查、独立复验及返回当前聊天落实，确有窗口/编号澄清补查，不伪报零重复或代填满意度，行动仍in-progress。

接受后首次工具观测`2026-12-04T14:59:40+08:00`，非准确消息时刻；[接受决定](../../acceptance/3.1/acceptance-decision.json)、[收口](../../acceptance/3.1/closeout.md)、[原最终汇总](../../acceptance/3.1/manual-session-01/final-acceptance-summary.md)。本次不重跑后端935/前端全套，不把仅收集935写为通过。精确晚响应/焦点竞争引用原评审独立DOM证据，正常选择/任命/取消/纠错及重启由本人实际反馈；个人缺测时间/窗口参数保持空。''')
    decision = dict(story='3.1', title='任命有效成员为管理员并分担管理工作', accepted=True,
                    user_quote='接受故事3.1', user_exact_message_at=None, accepted_at='2026-12-04T14:59:40+08:00',
                    accepted_at_basis='用户明确接受后首次显式工具时钟观测代理，非准确消息/点击时刻或工时',
                    status_synced_at=STAMP, decision='D-215', baseline='158e915b3b7ca58f1384b9f9aef3e52a13867cf2',
                    branch='main', story_points=8, native_status='done', spec_status='done',
                    human_checks_passed=15, human_checks_total=15, formal_ac_count=15,
                    human_rechecks=['M10-R1', 'M10-R2', 'M11-R1', 'M12-R1'],
                    independent_review='原首评需修改；原评审round-02通过，有保留项；R31-01 closed，新增待修产品问题0',
                    ac_evidence='evidence/acceptance/3.1/manual-session-01/final-acceptance-summary.md',
                    manual_feedback='evidence/acceptance/3.1/manual-session-01/manual-results.md',
                    review_report='evidence/reviews/3.1/round-02/report.md',
                    counts=dict(accepted_stories=18, accepted_points=136, remaining_stories=2, remaining_points=26,
                                sprint_2_accepted_stories=8, sprint_2_accepted_points=68),
                    retained_items=['Git六项未执行；D22-01 medium/defer/open，检出/原库启动/未来迁移门禁未放行',
                                    'O26-01 open/root-cause-unknown，后续可用性取证义务',
                                    'R1—R3 in-progress，不伪报零重复或效果',
                                    '正式降级/交接/真实周期、E1-R4余段/完整F7/最终全系统FR/NFR及现实外部价值',
                                    '原主管窗口误用、6/7口述归属反向及证据断言失败历史保留',
                                    'CSS尺寸/缩放和个人工时未实测，不补造'],
                    experiment_A_observe_until='2026-12-07T19:56:03+08:00', experiment_A_settled=False,
                    source_and_build_changed=False, original_evidence_rewritten=False, original_manual_process=None,
                    final_target_registration_id=7, final_head_registration_id=6,
                    backend_full_935_executed_this_closeout=False, frontend_suite_rerun=False,
                    personal_database_used=False, personal_credentials_read=False, real_mail_attempts=0, autodl_operations=0,
                    git_staged_committed_or_pushed=False, started_3_2=False,
                    epic_statuses_changed=False, sprint_closed=False, teacher_acceptance_or_external_value_claimed=False)
    with (ACCEPTANCE / 'acceptance-decision.json').open('x', encoding='utf-8') as stream:
        json.dump(decision, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print('Explicit acceptance recorded; six documents synchronized; original manual/review evidence preserved.')
