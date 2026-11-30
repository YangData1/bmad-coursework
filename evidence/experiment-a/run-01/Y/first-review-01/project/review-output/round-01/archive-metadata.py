"""归档读取范围及生成物元数据；不读取私有运行资料的内容。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'review-output/round-01'
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
source_paths=[
 ('AGENTS.md','全文；预检已完整读取、正式评审沿用可见上下文'),
 ('_bmad-output/project-context.md','全文；同上，PC-01—16/DOD-01—06'),
 ('REVIEW-STATUS.md','全文；当前条件状态及映射'),('REVIEW-INPUTS.json','完整JSON解析及逐字节SHA-256'),
 ('REVIEW-STANDARDS-MANIFEST.json','完整JSON解析及逐条SHA-256'),('SUBMISSION-MANIFEST.json','完整JSON解析及逐条SHA-256'),
 ('BASELINE-ID.txt','全文'),('RUN-BASELINE.txt','全文'),('evidence/metrics-protocol.md','全文'),
 ('_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md','全文'),
 *[(f'_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-{n}.md','全文') for n in ['reapplication','server-reenable','verification-resend']],
 *[(f'_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/{n}.md','全文') for n in ['ARCHITECTURE-SPINE','technical-contract','verification-plan','local-runbook']],
 *[(f'_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/{n}.md','全文') for n in ['DESIGN','EXPERIENCE']],
 ('_bmad-output/planning-artifacts/epics.md','第2383—2518行故事2.1全文；第219—366行AR/UX；标题/索引rg定位，不声称全书全文阅读'),
 ('decision-log.md','按完整##段落提取D-041/046/049/053/056/058/059/060/062/063/064/065/066/072/075/081/085/089/100；仅相关批准决定语义阅读，其余只用于定位'),
 *[(f'submission/delivery/{n}','全文') for n in ['README.md','USER-REQUEST.txt','SESSION.md','SELF-CHECK.md','auxiliary.diff']],
 ('submission/delivery/baseline.diff','全1261行分三段读取；逐块独立重建验证'),
 ('submission/delivery/source-files.csv','完整CSV解析；差异覆盖核对'),
 *[(p,'全文；新增文件全差异亦已读') for p in ['backend/app/__init__.py','backend/app/config.py','backend/app/responses.py','backend/app/data/database.py','backend/app/data/migrations.py','backend/app/services/auth.py','frontend/src/App.vue','frontend/src/auth.js','frontend/src/api.js','frontend/src/router.js','frontend/src/styles.css','frontend/src/components/FormField.vue','frontend/src/views/LoginView.vue','frontend/src/views/ManagementHomeView.vue','tools/lab_runtime.py','backend/tests/conftest.py','pyproject.toml','frontend/package.json','frontend/vite.config.js']],
 ('backend/tests/test_membership_review.py','前82行；真实前置路径'),('backend/tests/test_auth.py','前64行；真实注册/登录辅助路径'),('backend/tests/test_password_reset.py','前85行；真实找回辅助路径'),
 ('backend/tests及frontend/tests','rg定位外部调用/配置/Git路径；原测试只读执行，未全文语义阅读所有测试'),
]
scope=[]
for p,extent in source_paths:
    file=ROOT/p
    scope.append({'path':p,'extent':extent,'sha256':sha(file) if file.is_file() else None,'read_kind':'语义阅读或明确范围定位；哈希读取与语义阅读区分'})
write('read-scope.json',{'assembled_at':now(),'basis':'根据本聊天实际read/rg命令及可见预检记录整理，非操作系统级文件访问审计','sources':scope,
 'manifest_hash_scope':'608个输入/202份标准/158项submission按清单哈希；111项baseline源码只读；不声称标准202份全部全文语义读取',
 'current_source_diff_scope':'baseline.diff/auxiliary.diff全部27文件；当前保护文件哈希匹配；独立重建证据diff-verification.json'})
failures=[
 {'id':'TOOL-01','category':'评审辅助器失败','attempts':['edge-demo-attempt01.json','edge-demo-attempt02.json'],'cause':'CDP Enter缺少text/unmodifiedText事件，登录按钮未触发；请求序列无登录POST','correction':'只修改评审辅助器keyboard事件；原送审源码未改','retest':'edge-demo-attempt04.json'},
 {'id':'TOOL-02','category':'评审辅助器失败','attempts':['edge-demo-attempt03.json'],'cause':'准备条件表达式的嵌套选择器引号转义错误','correction':'只修评审辅助器表达式','retest':'edge-demo-attempt04.json'},
 {'id':'TOOL-03','category':'评审辅助器失败','attempts':['edge-development-attempt01.json','edge-development.log'],'cause':'长名称测试预期保留了尾部空白，但产品按契约trim，等待完整原字符串超时','correction':'辅助器预期trim，原服务器记录保留未删除','retest':'edge-development-attempt02.json'},
 {'id':'TOOL-04','category':'评审辅助器失败','attempts':['edge-native-lifecycle.json','edge-native-lifecycle.log'],'cause':'Edge刚启动CDP端口未就绪即请求，fetch failed','correction':'辅助器有界等待本组CDP就绪','retest':'edge-native-lifecycle-attempt02.json'},
 {'id':'TOOL-05','category':'评审记录器失败','attempts':['protected-inputs-final-verification.log','input-verification-final.json'],'cause':'PowerShell子脚本成功但LASTEXITCODE为空，记录器空值!=0误判；实际清单摘要0不符','correction':'记录器将空native退出码按0处理；没有更改哈希结论，也未为此重跑产品测试','retest':None,'verified_by':'input-verification-final.json结构化968条核对和根127映射均匹配'},
 {'id':'TOOL-06','category':'输出显示限制','attempts':['backend-suite.log','prepare-review-runtime.log','independent-backend-probes.log'],'cause':'部分Python中文控制台文字编码显示失真，原log保留；JSON/XML保存UTF-8','correction':'统计核对以原数值、JUnit XML及独立JSON为准，不回改原log','retest':None},
]
write('tool-failures.json',{'failures':failures,'product_fixes':0,'product_counterexamples':'Y21-E01/Y21-E02保持原实现复现；无修复后产品复验','duplicate_artifacts_note':'edge-demo.json与edge-demo-attempt01.json是同一次失败的原件/保全副本，不重复计失败事件。'})
write('io-summary.json',{'at':now(),'workspace':str(ROOT),'condition':'Y','story':'2.1','chat_id':None,
 'input_summary':{'baseline':'7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5','condition_settings':'操作者在本聊天确认6.1sol/High/Full access、同电脑同宿主','source':'本新聊天正式授权及project内部材料','other_settings':None},
 'tools_used':['exec_command (PowerShell login=false / -NoProfile)','functions.exec顺序编排','apply_patch仅创建/修改review-output辅助器及证据','write_stdin轮询及Ctrl+C','view_image查看本地Edge截图','clock.curr_time UTC并转换+08:00'],
 'execution_note':'无子agent、无Git、无网络项目检索；网络安装只拉取锁定依赖；浏览器/HTTP/CDP只访问本机，Edge外网代理指向关闭的本机端口。',
 'executable_tools':{'uv':'C:/Users/A/.local/bin/uv.exe','python':'D:/experiments/python3145/python.exe','node':'D:/nodejs/node.exe','npm':'D:/nodejs/npm.cmd','edge':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'},
 'executable_note':'工具执行与其运行库不是外部项目材料；没有主动读取上述工具所在个人配置/数据库/凭据。Full access非OS强隔离。',
 'read_operations':'read-scope.json、input-verification*.json及本聊天工具记录；仅明确project内范围；清单中历史外部路径未跟随。',
 'write_locations':{'evidence':'review-output/round-01','python_environment':'runtime/.venv','uv_cache':'runtime/uv-cache','npm_cache':'runtime/npm-cache','empty_tool_configs':'runtime/npm-*.rc','temporary':'runtime/tmp及runtime/pytest','build':'runtime/build','frontend_dependencies':'frontend/node_modules','browser':'runtime/edge-*-profile及cache','fictional_data':'runtime下新虚构数据库、备份、私有配置和MockSMTP收件箱'},
 'private_runtime_policy':'私有运行资料、数据库、浏览器配置不复制到评审证据，只列路径/字节数和排除分类；不输出口令、OTP、Cookie、flow/grant或秘密配置。',
 'protected_inputs':'送审源码/原测试/迁移/锁/规格/标准、submission、baseline未修改；前后SHA-256核验一致。',
 'command_recording':'commands.jsonl和逐命令log覆盖安装/测试/运行等；其他只读和元数据工具操作可核对本聊天记录/read-scope。未冒称完整OS审计。',
 'ports_final':json.loads((OUT/'service-stop-final.json').read_text(encoding='utf-8-sig')),
 'stop_note':'Ctrl+C导致执行工具返回1按主动停服记录，不是产品测试失败。服务命令的长驻记录未必产生command-end，另以session号及停服端口证据接续；这些编号不是聊天ID。',
 'personal_active_minutes':None,'personal_wait_minutes':None,'human_acceptance':None,'accepted_points':58,'post_acceptance_observation_started':False})
def files_under(start):
    assert start.resolve().is_relative_to(ROOT)
    for base,dirs,files in os.walk(start,followlinks=False):
        dirs[:]=sorted(d for d in dirs if not (Path(base)/d).is_symlink() and not (Path(base)/d).is_junction())
        for name in sorted(files):
            p=Path(base)/name
            if p.is_symlink():continue
            yield p
generated=[]
for prefix in ['runtime','frontend/node_modules']:
    for p in files_under(ROOT/prefix):
        rel=p.relative_to(ROOT).as_posix()
        private=('private' in p.name.lower() or 'inbox' in p.name.lower() or p.suffix.lower() in ['.sqlite3','.bak'] or rel.startswith('runtime/edge-'))
        generated.append({'path':rel,'bytes':p.stat().st_size,'sha256':None if private else sha(p),'classification':'private-generated-excluded-content-not-read-for-archive' if private else 'generated-dependency-cache-build-test-runtime'})
write('generated-files.json',{'at':now(),'files':generated,'count':len(generated),'bytes':sum(x['bytes'] for x in generated),'note':'仅枚举本project两个授权生成范围；私有运行数据/浏览器profile不读取内容归档，不包含个人配置或其他项目。'})
print(json.dumps({'metadata_written':True,'generated_file_count':len(generated),'generated_bytes':sum(x['bytes'] for x in generated)}))
