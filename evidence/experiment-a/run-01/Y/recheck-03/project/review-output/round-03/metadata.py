"""Round-03 evidence metadata only; no product edits, no runtime private contents packaged."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import csv,hashlib,json,os,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-03';DEL=ROOT/'submission-fix-02/delivery-fix-02'
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(name,obj):
 p=OUT/name
 if p.exists():raise RuntimeError('Refuse to overwrite round03 evidence: '+name)
 p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
checks=load(OUT/'input-verification-final.json');assert checks['mismatch_count']==checks['mapping_mismatch_count']==0
old=load(ROOT/'previous-review/round-02/input-verification-final.json')
current_std={r['path']:r['actual'] for r in checks['records'] if r['group']=='standards'}
old_std={r['path']:r['actual'] for r in old['records'] if r['group']=='standards'}
assert current_std==old_std and len(current_std)==202
write('standard-continuity.json',{'at':now(),'same_202_standards_as_round02':True,'current_count':len(current_std),'method':'本副本当前完整逐文件SHA-256与previous-review/round-02独立收口记录逐path对照','old_record_sha256':sha(ROOT/'previous-review/round-02/input-verification-final.json')})
changes=load(DEL/'fix01-to-fix02-changes.json');assert sum(r['status']=='modified' for r in changes)==5 and sum(r['status']=='added' for r in changes)==6
migrations=[]
for p in sorted((ROOT/'backend/migrations').glob('*.sql')):
 prior=DEL/'source-before/backend/migrations'/p.name
 migrations.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'fix01_same_bytes':p.read_bytes()==prior.read_bytes(),'first_delivery_same_bytes':p.read_bytes()==(ROOT/'first-delivery/backend/migrations'/p.name).read_bytes() if (ROOT/'first-delivery/backend/migrations'/p.name).exists() else None})
assert len(migrations)==7 and all(r['fix01_same_bytes'] for r in migrations)
write('migration-protection.json',{'at':now(),'migrations':migrations,'no_new_migration_in_fix02':not any(r['path'].startswith('backend/migrations/') for r in changes),'storage_layer_and_auth_unchanged':all(sha(ROOT/p)==sha(DEL/'source-before'/p) for p in ['backend/app/data/servers.py','backend/app/services/auth.py','frontend/src/auth.js'])})
xmls=[]
for n in ['pre-contract.xml','post-targeted.xml','backend-regression.xml']:
 p=DEL/n;s=list(ET.parse(p).getroot().iter('testsuite'));xmls.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'counts':{k:sum(int(x.attrib.get(k,0)) for x in s) for k in ['tests','failures','errors','skipped']},'classification':'开发自检输入，不作为独立通过'})
write('developer-history-inspection.json',{'at':now(),'xml':xmls,'failed_http_log_read':'submission-fix-02/delivery-fix-02/command-output/20261129-222356-194-7220a3b1.log','retest_log_read':'submission-fix-02/delivery-fix-02/command-output/20261129-222521-857-f2a57ae2.log','commands_log_read':True,'historical_tool_limits':'previous-review/round-02原冻结稿、report-integrity及追加补记均保持；旧日志覆盖不补造；本轮唯一日志另存'})
paths=[('AGENTS.md','全文'),('_bmad-output/project-context.md','全文含PC-01—16及DOD'),('RECHECK-STATUS.md','全文'),('RECHECK-INPUTS.json','完整JSON解析及全部文件SHA256'),('RECHECK-STANDARDS-MANIFEST.json','完整JSON解析及202文件SHA256'),('previous-review/round-02/report.md','全文含追加工具补记'),('previous-review/round-02/finding-resolution.json','全文'),('previous-review/round-02/timestamp-contract.json','全文'),('previous-review/round-02/report-integrity.json','全文'),('previous-review/round-02/report-frozen-before-tool-addendum.md','全文'),('previous-review/round-02/read-scope.json','全文仅追溯'),('evidence/metrics-protocol.md','全文'),('RUN-BASELINE.txt','全文于累计diff'),('_bmad-output/planning-artifacts/epics.md','仅完整故事2.1第2383—2518行'),*[(f'_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/{n}','相关完整契约回查；架构AD-1—AD-7及时间/旧页/运行边界') for n in ['ARCHITECTURE-SPINE.md','technical-contract.md','verification-plan.md','local-runbook.md']],*[(f'_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/{n}','本轮全文') for n in ['DESIGN.md','EXPERIENCE.md']]]
paths += [(f'submission-fix-02/delivery-fix-02/{n}','全文或完整结构解析；原件保持') for n in ['README.md','finding-fix.json','INPUTS-AND-SCOPE.md','session.json','USER-AUTHORIZATION.txt','SELF-CHECK.md','commands.log','source-before.json','source-after.json','fix01-to-fix02-changes.json','first-delivery-to-fixed-changes.json','baseline-to-fixed-changes.json']]
paths += [(f'submission-fix-02/delivery-fix-02/{n}',extent) for n,extent in [('fix01-to-fix02.diff','完整11文件增量全文分段读取，5修改/6新增'),('first-delivery-to-fixed.diff','全部19文件差异独立逐块重建；产品/测试增量全文，重复新增工具在本次增量及累计全文读取'),('baseline-to-fixed.diff','全部41文件块独立重建；源码/测试/工具语义分段回查，BASELINE-FILES.csv全部声明以结构解析及111原字节摘要核对，未把哈希校验冒称文本语义评审'),('baseline-auxiliary-to-fixed.diff','全文及独立重建')]]
paths += [(p,'全文或完整差异中的当前实现') for p in ['backend/app/services/servers.py','backend/app/data/servers.py','backend/tests/test_servers_fix02.py','frontend/src/servers.js','frontend/src/views/ServersView.vue','frontend/tests/servers-fix02.test.js','tools/lab_runtime.py','tools/y_fix02_runtime.py','tools/y_fix02_http.py','tools/y_fix02_edge.mjs','tools/y_fix02_evidence.py']]
write('read-scope.json',{'at':now(),'basis':'实际本聊天工具读取及本轮脚本解析；不是OS全部文件访问审计','paths':[{'path':p,'extent':e,'sha256':sha(ROOT/p)} for p,e in paths],'all_input_hashes':'input-verification.json及input-verification-final.json','prior_full_sources':'原首评/round02已读PRD及生效修订等依据由本副本历史read-scope追溯，202同版原字节独立核验；不声称本轮又逐字重读全部202份。','boundary':'只读本副本内部，不跟随旧绝对路径外读，不加载项目外技能'})
write('io-summary.json',{'at':now(),'cwd':str(ROOT),'settings_source':'操作者本轮正式授权：6.1sol / High / Full access，同电脑同Codex宿主','backend_model':None,'chat_id':None,'chat_count_increment':0,'personal_active_minutes':None,'personal_wait_minutes':None,'tools':['exec_command：PowerShell login=false，每条命令显式本副本workdir','write_stdin：仅轮询本轮显式workdir进程','view_image：仅本副本两张截图','clock.curr_time：UTC转+08:00','functions.exec：顺序编排'],'external_programs_only':{'uv':'C:/Users/A/.local/bin/uv.exe','python':'D:/experiments/python3145/python.exe','node':'D:/nodejs/node.exe','npm':'D:/nodejs/npm.cmd','Edge':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'},'sources':'仅本副本项目输入；没有读取外部项目/个人配置/既有凭据','writes':['review-output/round-03/辅助器、请求证据、日志、截图、报告及摘要','runtime/新虚构库/备份/MockSMTP、私有配置/登录/收件箱、Python环境、工具缓存、测试临时资料、构建、Edge专用profile/cache','frontend/node_modules/依赖及工具缓存'],'generated_manifest':'generated-files.json仅路径/大小，不为归档读取私有内容','readonly':['根源码/测试/迁移/锁/声明/规格/202标准','submission-fix-02','first-delivery','first-review','previous-review','baseline'],'isolation':'uv --no-config及runtime缓存/凭据路径；npm空user/global配置及runtime缓存；Python -I/-B，无用户site及pytest插件自动加载；应用配置根置runtime空目录，虚构账户新建，MockSMTP；HTTP显式ProxyHandler({})；Edge全新runtime profile，CDP隔离context。不是操作系统级全量沙箱证明。','network':'仅按锁安装依赖及本机HTTP/CDP；无网络项目检索、真实邮件、AutoDL或Git操作','processes':'processes.jsonl/stops.jsonl/services-stopped.json；Start-Process仅本组PID及明确workdir；专用Edge经9241 Browser.close','logs':'commands.jsonl含执行命令/cwd/start/end/唯一日志SHA256。直接读取/脚本写入及进程编排另见本聊天和本摘要；不伪称每个系统调用均有审计。','subagents':0,'product_edits':0,'human_acceptance':None,'accepted_points':58,'post_acceptance_observation_started':False})
write('tool-events.json',{'at':now(),'unexpected_tool_failure':[load(OUT/'tool-failure-empty-log.json')],'administrative_nonzero':['首个pre HTTP完成并停服后，Wait-Process查询已退出PID使外层命令退出1；原HTTP报告为预期反例；随后端口0监听核对并重新采样来源明确的pre反例','Get-NetTCPConnection零监听的只读查询可能以1退出，无业务失败'],'expected_negatives':['两次fix01真实HTTP updated_at整数反例','本轮重新加载原首交付前端的F02两个反例仅追溯，不新增事件','故障/锁忙注入503、越权401/403、重名409','Edge通过CDP注入网络失败/晚响应及合成pagehide，预期拒绝/隐藏'],'retests':'empty-log修正仅评审日志辅助器；后端/前端独立探针随后另名执行。未修产品，同一fix02封存件全部验证；旧轮次失败及冻结稿不改写。','no_overwritten_existing_log':True})
generated=[]
for scope in ['runtime','frontend/node_modules']:
 for base,dirs,files in os.walk(ROOT/scope,followlinks=False):
  dirs[:]=sorted(d for d in dirs if not (Path(base)/d).is_symlink() and not (Path(base)/d).is_junction())
  for n in sorted(files):
   p=Path(base)/n
   if p.is_symlink():continue
   generated.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':None,'classification':'新授权生成物；仅列元数据，不读私有/缓存内容用于归档'})
write('generated-files.json',{'at':now(),'count':len(generated),'bytes':sum(r['bytes'] for r in generated),'files':generated,'note':'数据库/口令/OTP/Cookie/浏览器profile及工具认证缓存不复制入证据；不枚举父/兄弟目录'})
print(json.dumps({'metadata_saved':True,'generated_count':len(generated),'standard_continuity':True,'developer_xml':xmls},ensure_ascii=False))
