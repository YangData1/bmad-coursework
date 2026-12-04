"""只读核对本故事实际运行结果，生成准确计数/矩阵/失败索引，不运行产品或Git写入。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'evidence/acceptance/3.2'
def read(name):return (OUT/name).read_text(encoding='utf-8')
def obj(name):return json.loads(read(name))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def command(label,expected=0):
    value=obj(label+'-command.json');assert value['returncode']==expected,label
    return {k:value[k] for k in ['command','returncode','started_at','ended_at','baseline']}|{'log':label+'.log'}

assert '995 passed' in read('backend-all-01.log')
assert '64 passed' in read('backend-final-03.log')
assert '999 tests collected' in read('backend-collect-final.log')
assert 'pass 572' in read('frontend-final-05.log') and 'fail 0' in read('frontend-final-05.log')
runtime=obj('runtime-final-07/results.json');assert len(runtime['modes'])==2
assert all(m['restart_persistent'] and m['edge']['passed'] and len(m['edge']['checks'])==16 and all(c['passed'] for c in m['edge']['checks']) for m in runtime['modes'])
focus=obj('focus-regression-01/results.json');assert focus['passed'] and not focus['failures']
assert sum(len(m['checks']) for m in focus['modes'])==34
password=obj('password-reset-regression-01/results.json');assert len(password['modes'])==2
manual=obj('manual-preflight-final-02/result.json');assert manual['passed'] and manual['stopped'] and manual['source_and_build_match'] and not manual['human_checks']
assert not manual['preflight_changed_database']
for name,digest in obj('backend-all-01-command.json')['source_fingerprints'].items():
    if name.startswith('backend/app/'):assert sha(ROOT/name)==digest,name
for label,prefixes in [('backend-final-03',['backend/app/','backend/tests/test_administration_demotion']),('frontend-final-05',['frontend/src/auth.js','frontend/src/administration.js','frontend/tests/']),('runtime-final-07',['backend/app/','frontend/src/','scripts/verify_administration_demotion'])]:
    for name,digest in obj(label+'-command.json')['source_fingerprints'].items():
        if any(name.startswith(p) for p in prefixes):assert sha(ROOT/name)==digest,(label,name)
rounds=[json.loads(line.split('NFR2 ',1)[1]) for line in read('backend-all-01.log').splitlines() if 'NFR2 {' in line]
assert len(rounds)==30 and all(r['passed'] for r in rounds)
assert {c:len([r for r in rounds if r['category']==c]) for c in ['A','B','C']}=={'A':10,'B':10,'C':10}
summary=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline='323820e704002d5b372215d0295cd0c61606a21c',branch='main',
    backend=dict(actual_full_run_passed=995,full_run='backend-all-01.log',final_demotion_subset_passed=64,subset='backend-final-03.log',only_collected=999,collection='backend-collect-final.log',
        unique_covered=999,coverage_explanation='原适用995全套实际通过；新增4项且强化专项最终64通过，后端产品同字节；去重覆盖999，不冒称一次全套999执行。',excluded_git_tests=6,nfr2_actual_rounds={'A':10,'B':10,'C':10}),
    frontend=dict(actual_final_passed=572,failed=0,skipped=0,log='frontend-final-05.log',build='build-final-05.log'),
    runtime=dict(final='runtime-final-07/results.json',modes=[dict(mode=m['mode'],checks=len(m['edge']['checks']),version=m['edge']['version']['product'],restart=True) for m in runtime['modes']],
        prior_appointment_focus='focus-regression-01/results.json',focus_checks=34,password_reset='password-reset-regression-01/results.json',password_reset_modes=2),
    manual=dict(result='manual-preflight-final-02/result.json',prepared=True,stopped=True,human_executed=0,human_total=15,accepted_at=None),
    source_scope_verified=True,commands={label:command(label) for label in ['backend-all-01','backend-final-03','backend-collect-final','frontend-final-05','build-final-05','runtime-final-07','focus-regression-01','password-reset-regression-01','manual-prepare-final-02','manual-start-final-02','manual-stop-final-02']},
    independent_review=None,human_acceptance=None,git_operations_executed=False,real_mail_attempts=0,personal_database_used=False,experiment_observation_deadline='2026-12-07T19:56:03+08:00')
write('verification-summary.json',summary)
audit=[
    dict(row='确认/取消',executed=['frontend-final-05.log:真实auth模型下确认/取消','runtime-final-07/results.json:取消及Escape无写'],passed=True),
    dict(row='无效/重复/旧周期',executed=['backend-final-03.log:test_head_invalid_and_old_snapshots_zero_writes','backend-final-03.log:test_real_cycles_old_role_requests_ack_only_seen_snapshot'],passed=True),
    dict(row='无权/伪造',executed=['backend-final-03.log:11类DEMOTION_NFR1','backend-final-03.log:test_strict_fields_and_csrf'],passed=True),
    dict(row='竞争/故障',executed=['backend-final-03.log:DEMOTION_OVERLAP四组','backend-final-03.log:DEMOTION_WRITE_ORDER二十组','backend-final-03.log:等待三类/旧任命周期及中段故障'],passed=True),
    dict(row='旧页/悬挂/晚响应',executed=['frontend-final-05.log:悬挂降级/旧ack','runtime-final-07/results.json:晚GET/POST/旧管理/旧ack/结果不明/切目标','focus-regression-01/results.json:34组实际DOM'],passed=True),
    dict(row='提醒/成员继续',executed=['backend-final-03.log:真实周期/跨账号/登录版本/未来快照','frontend-final-05.log:ack后当前身份与失败恢复','runtime-final-07/results.json:免密码P06及本人更新结束再创建/核实失败模态内重试'],passed=True)]
write('matrix-audit.json',dict(frozen_spec=obj('spec-approval.json')['spec'],rows=audit,all_rows_tested_and_passed=True,counts_are_actual_not_collection=True,independent_review=None,human_acceptance=None))
failures=[dict(id='DEV32-01',kind='测试前置加载错误',first=command('backend-target-01',1),actual='32项setup error，缺setup fixture；正文未执行，不计32通过。',
    correction='新测试显式导入依赖setup fixture；不改变产品断言。',retests=['backend-target-02.log:60通过','backend-final-03.log:64通过']),
    dict(id='DEV32-02',kind='提醒焦点边界回归',first=command('frontend-final-03',1),actual='572项中571通过/1失败，新增密码重置安全焦点探针暴露捕获操作代次过晚。',
    correction='中间曾移除探针并得到frontend-final-04的571通过，该中间状态不作完整修复结论；随后恢复同一安全焦点期望，将页面close动作的上下文捕获移到ack调用前。',
    retests=['frontend-final-05.log:恢复该断言后572通过','build-final-05.log','runtime-final-07/results.json','password-reset-regression-01/results.json']),
    dict(id='DEV32-03',kind='浏览器探针输入方式错误',first=command('runtime-final-05',1),actual='新增本人更新UI步骤使用通用CDP文本输入填写datetime-local，页面按原规则报日期不完整并拒绝，脚本等待保存超时。',
    correction='改为原登记Edge脚本已采用的datetime-local.value与input事件方式；未修改产品/校验或放宽预期。',retests=['runtime-final-07/results.json:两模式实际本人更新/结束/新建通过']),
    dict(id='DEV32-05',kind='浏览器探针异步等待遗漏',first=command('runtime-final-06',1),actual='本人更新和结束均成功；脚本在结束按钮消失后立刻读取新建单选框，未等待表单刷新完成，得到null.click。',
    correction='明确等待新建表单的unknown单选框出现再选择；产品无变更，保留实际结束成功状态与失败页面。',retests=['runtime-final-07/results.json']),
    dict(id='DEV32-04',kind='证据汇总工具计数解析错误',actual='首次seal-verification.py只识别行首NFR2，漏掉pytest点号前缀的首轮，30轮数量断言失败；原日志有完整30轮。',
    correction='按NFR2标记分割，逐条JSON核对三类各10轮及passed，不修改原日志或结果。',retests=['verification-summary.json:30轮实际逐条核对']),
    dict(id='DEV32-06',kind='新增文档换行检查',actual='首次git diff --check发现decision-log新增结尾空行和progress新增段落CR换行，未涉及源码/旧业务证据。',
    correction='保留两文件基线原字节为前缀，只规范化本次新增段落换行并去除新增结尾空行。',retests=['final-audit.json:git diff --check退出0'])]
write('failure-history.json',dict(failures=failures,deleted_failures=False,intermediate_successes=['frontend-01.log:569','frontend-02.log:571','frontend-final-04.log:571（缺恢复探针，不作最终）','runtime-01/results.json:两模式各12组','runtime-02/results.json:两模式各14组','runtime-final-03/results.json:运行期间页面/探针有补充，非最终一致状态'],
    final_evidence='verification-summary.json',notes='所有旧日志保留；最终结论仅引用核对过的源码/构建。无独立评审缺陷结论或人工结果。'))
print(json.dumps(dict(backend_actual_full=995,backend_final_subset=64,backend_only_collected=999,unique_coverage=999,frontend=572,edge_checks_per_mode=16,focus_checks=34,nfr2_rounds=30,manual_stopped=True),ensure_ascii=False))
