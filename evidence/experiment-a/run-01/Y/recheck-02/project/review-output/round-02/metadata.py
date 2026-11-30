"""本副本复验读写范围与生成物元数据；私有运行内容不进入归档。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib,os,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-02'
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
paths=[('AGENTS.md','本轮全文'),('_bmad-output/project-context.md','本轮全文；PC-01—16、DOD及来源索引'),
 ('RECHECK-STATUS.md','全文'),('RECHECK-INPUTS.json','完整JSON及逐文件SHA-256'),('RECHECK-STANDARDS-MANIFEST.json','完整JSON及逐文件SHA-256'),
 ('submission-fix-01-manifest.json','完整JSON及逐文件SHA-256；path相对submission-fix-01'),('first-delivery-manifest.json','完整JSON及逐文件SHA-256；path相对first-delivery'),
 ('first-review/round-01/report.md','全文'),('first-review/round-01/findings.json','完整JSON全文'),
 *[(f'submission-fix-01/delivery-fix-01/{n}','全文或完整JSON/CSV结构解析') for n in ['README.md','findings-fix.json','INPUTS-AND-SCOPE.md','session.json','USER-AUTHORIZATION.txt','SELF-CHECK.md','commands.log','incremental-changes.json','baseline-to-fixed-replacements.json','source-before.json','source-after.json']],
 ('submission-fix-01/delivery-fix-01/first-delivery-to-fixed.diff','全1249行分三批阅读全文'),
 ('submission-fix-01/delivery-fix-01/baseline-to-fixed.diff','所有35个差异块逐块独立重建；语义范围由首评相同原差异与本轮全文增量组成'),
 ('submission-fix-01/delivery-fix-01/baseline-auxiliary-to-fixed.diff','全部1块独立重建；沿用首评已读运行器增量'),
 ('_bmad-output/planning-artifacts/epics.md','故事2.1完整第2383—2518行；未阅读其他故事实施材料'),
 ('_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md','本轮全文'),
 ('_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md','本轮全文'),
 ('_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md','本轮读取全文；输出截断部分已补读前71行，首评相同完整文已读且摘要匹配'),
 ('_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md','本轮全文'),('evidence/metrics-protocol.md','本轮全文'),('RUN-BASELINE.txt','本轮全文'),
 *[(p,'本轮全文/完整差异及当前路径复核') for p in ['backend/app/data/servers.py','backend/app/services/servers.py','backend/app/services/auth.py','backend/migrations/0007_server_initial_state.sql','frontend/src/servers.js','frontend/src/views/ServersView.vue','frontend/src/auth.js','backend/tests/test_servers_fix01.py','frontend/tests/servers-fix01.test.js','tools/y_fix01_runtime.py']],
 ('tools/lab_runtime.py','本轮前152行配置/访问守卫/应用装配读取，后续逻辑沿首评相同全文并复核摘要；未执行目录外guard-probe'),
 ('tools/y_fix01_edge.mjs','本轮新增文件完整差异；辅助器改编后仅在round-02运行'),('tools/y_fix01_evidence.py','完整新增差异；未执行原交付打包器'),
 ('first-review/round-01/environment.ps1','全文；复制后重写为本副本绝对根与round-02输出，删除Set-Location依赖'),
 ('first-review/round-01/review_runtime.py','复制改编前已在本聊天首评阅读全文，本副本摘要匹配；新辅助器根由自身位置推导'),
 ('first-review/round-01/edge-review.mjs','同上；本轮改编为edge-extra.mjs，新增独立执行'),('first-review/round-01/stop-edge.mjs','本地专用CDP关闭，不使用历史绝对路径'),
]
write('read-scope.json',{'at':now(),'basis':'本聊天实际工具调用和本轮辅助器的文件读取；非OS全量审计','paths':[{'path':p,'extent':e,'sha256':sha(ROOT/p) if (ROOT/p).is_file() else None} for p,e in paths],
 'other_contracts':'PRD及生效修订、架构AD-1—AD-7和runbook完整内容在同一首评聊天已读取，本轮202标准同版摘要验证；本轮按上述F01/F02相关正文回查，不声称全文重读全部202份。',
 'history_boundaries':'历史文件所述原开发/主项目/其他评审绝对路径仅作来源，不跟随访问。'})
history=[]
for n in ['pre-fix-backend.xml','post-fix-targeted-backend.xml','post-fix-targeted-backend-retest.xml','backend-regression.xml']:
    p=ROOT/'submission-fix-01/delivery-fix-01'/n
    suites=list(ET.parse(p).getroot().iter('testsuite'))
    history.append({'path':p.relative_to(ROOT).as_posix(),'counts':{k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ['tests','failures','errors','skipped']},'sha256':sha(p),'source':'开发自检；不替代独立复验'})
write('developer-history-inspection.json',{'xml_records':history,'actual_original_fail_logs_read':['20261129-200655-558-98122fae.log','20261129-200704-392-308403ec.log'],'actual_retest_logs_read':['20261129-201312-512-0dee8240.log','20261129-201140-753-7fe42e54.log'],'all_history_preserved':'完整646项交付及首评98项均摘要核验；未改写失败或开发自检状态。'})
write('tool-events.json',{'actual_product_fixes_by_reviewer':0,'unexpected_tool_failures_in_round02':[],
 'expected_negative_results':['original-F01-v6.json的原缺字段反例','frontend-probes.json两个原缺context反例','timestamp-contract.json新时间表示契约反例','故障/忙碌注入产生预期503日志'],
 'execution_notes':['Ctrl+C服务退出1是主动停服，不算产品失败。','最初根映射129项未含BASELINE-ID/BASELINE-FILES/RUN-BASELINE；扩大后独立核验132项。1355输入摘要两次均核对全部文件。','21:06初次核验的工具输出保留在本聊天；input-verification.json在21:24扩大映射时被更新，未伪装为最初时间；收口input-verification-final.json另存。','轮次新增辅助器的重写和新增断言均发生在review-output，不修改产品；本轮无产品修后重测轮次，只有同一封存件上的独立验证。']})
write('io-summary.json',{'at':now(),'cwd':str(ROOT),'same_original_Y_review_chat':True,'chat_id':None,'chat_count_increment':0,'chat_count_total':None,
 'settings_source':'操作者本轮正式授权消息：6.1sol / High / Full access，同电脑同Codex宿主；不推测后端型号',
 'tools':['exec_command / PowerShell login=false，每条显式workdir为本副本','apply_patch仅review-output/round-02绝对路径','write_stdin仅本轮启动的会话轮询/停服','view_image仅本副本截图','clock.curr_time UTC转+08:00'],
 'workdir_guard':'environment.ps1对每条记录命令断言cwd，未用一次Set-Location假定后续工具cwd；write_stdin继承已明确workdir的本轮进程。',
 'program_paths':{'uv':'C:/Users/A/.local/bin/uv.exe','python':'D:/experiments/python3145/python.exe','node':'D:/nodejs/node.exe','npm':'D:/nodejs/npm.cmd','edge':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'},
 'program_note':'仅执行所需程序及运行库；没有主动读取个人配置/数据库/凭据。网络只用于按锁下载依赖；未做项目网络或Git检索。',
 'sources':'全部项目材料仅本副本，包括first-delivery/submission-fix-01/first-review/baseline及根202标准；清单路径按各自相对语义解析。',
 'writes':['review-output/round-02新辅助器、报告、日志、截图及摘要','runtime下新虚构库/配置/MockSMTP收件箱/备份、.venv、工具缓存、测试临时资料、build、独立Edge profile/cache','frontend/node_modules及其工具生成缓存'],
 'read_only_preserved':['根送审源码/原测试/迁移/锁/规则/标准','first-delivery','submission-fix-01','first-review','baseline'],
 'private_data_policy':'口令、OTP、Cookie、flow/grant、秘密配置仅本轮runtime使用，不输出或复制为证据；数据库及浏览器profile归档时只列路径和大小，内容摘要不读取。',
 'runtime_origin':'全部本轮新建；旧v6库通过本轮新库中的虚构账号数据及原v6迁移/原应用产生，不借用开发/首评业务库，不在first-delivery写运行资料。',
 'browser':'Edge158.0.4370.45 headless=new/CDP真实键盘与DOM；故障注入及合成事件单列，另有原生历史后退；非A人工操作，非OS强隔离声明。',
 'network':'应用/HTTP/CDP只监听127.0.0.1；Edge默认外网代理关闭本机端口；真实邮件0、AutoDL操作0、Git操作0、子agent0。',
 'commands':'commands.jsonl逐命令含cwd/start/end/输出摘要，长驻服务可能无end，以service-stop-final接续；只读工具操作另见本聊天/read-scope，不冒称OS全量审计。',
 'personal_active_minutes':None,'personal_wait_minutes':None,'human_acceptance':None,'accepted_points':58,'post_acceptance_7_day_observation_started':False})
generated=[]
for scope in ['runtime','frontend/node_modules']:
    for base,dirs,files in os.walk(ROOT/scope,followlinks=False):
        dirs[:]=sorted(d for d in dirs if not (Path(base)/d).is_symlink() and not (Path(base)/d).is_junction())
        for n in sorted(files):
            p=Path(base)/n
            if p.is_symlink():continue
            rel=p.relative_to(ROOT).as_posix()
            private='private' in n.lower() or 'inbox' in n.lower() or p.suffix.lower() in ['.sqlite3','.bak'] or rel.startswith('runtime/edge-')
            generated.append({'path':rel,'bytes':p.stat().st_size,'sha256':None if private else sha(p),'classification':'private-generated-content-excluded-from-archive' if private else 'dependency-cache-build-test-runtime-generated'})
write('generated-files.json',{'at':now(),'files':generated,'count':len(generated),'bytes':sum(x['bytes'] for x in generated),'scope':'只枚举本副本授权生成目录；不遍历父/兄弟目录。'})
print(json.dumps({'metadata_saved':True,'generated_files':len(generated),'developer_xml_history_read':len(history)}))
