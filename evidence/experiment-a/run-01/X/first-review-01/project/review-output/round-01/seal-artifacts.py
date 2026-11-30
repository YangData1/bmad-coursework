"""只生成评审证据索引和生成物清单，不读取个人配置或运行库秘密正文。"""
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import socket

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
frozen=j(OUT/'first-verdict-freeze.json')
assert sha(OUT/'report.md')==frozen['report_sha256'] and sha(OUT/'findings.json')==frozen['findings_sha256']
inputs=j(ROOT/'REVIEW-INPUTS.json')
errors=[]
for item in inputs['files']:
    p=(ROOT/item['path']).resolve()
    assert p.is_relative_to(ROOT)
    if p.stat().st_size!=item['bytes'] or sha(p)!=item['sha256']:errors.append(item['path'])
assert not errors
generated=[]
for directory,category in [('runtime','运行资料/缓存/配置/浏览器/构建'),('.venv','独立Python依赖'),('frontend/node_modules','独立npm依赖')]:
    for p in (ROOT/directory).rglob('*'):
        # 环境内可执行链接仅列元数据；不跟随目录链接，不读取任何配置/私密文件正文。
        if p.is_file():generated.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'category':category,'sha256':None,'note':'生成物元数据，不把私密配置/登录/收件箱正文纳入证据'})
with (OUT/'generated-files.csv').open('x',encoding='utf-8-sig',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=['path','bytes','category','sha256','note']);writer.writeheader();writer.writerows(generated)
summary={}
for r in generated:
    d=summary.setdefault(r['category'],{'files':0,'bytes':0});d['files']+=1;d['bytes']+=r['bytes']
ports={}
for port in [8041,5041,5141,9241]:
    with socket.socket() as sock:
        sock.settimeout(.3);ports[str(port)]=sock.connect_ex(('127.0.0.1',port))!=0
assert all(ports.values())
seal={'sealed_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'input_files_rehashed':836,'input_errors':errors,
      'first_verdict_unchanged':True,'first_verdict_freeze':frozen,'ports_released':ports,'generated_summary':summary,
      'write_log_scope':'read-write-log记录read-local读与摘要；commands记录隔离命令及输出；apply_patch/其他exec精确调用在本聊天工具记录。此索引不是所有原生进程底层访问的完整审计。',
      'read_write_summary':{'project_inputs':'REVIEW-INPUTS中836份输入用于摘要；正文按本轮read-local、差异清单及聊天工具调用；未沿历史外部路径访问。',
       'review_output':'review-output/round-01全部文件：会话、读写/命令、输入核验、辅助器、截图、日志、报告与结论。',
       'runtime':'新虚构库/配置/密码/Mock收件箱、角色fixture/故障trigger、临时文件、工具缓存、独立浏览器profile、独立构建。新虚构private文件仅运行器内存消费，不写入报告正文。',
       'dependency_outputs':'.venv与frontend/node_modules；按锁独立安装，不更改锁或原有dist。',
       'tools':'exec_command(login=false)、apply_patch、view_image、clock；没有子agent/Git/项目网络检索/外部项目资料读取。'},
      'scope_exclusions':['无A人工接受','未标done','不联系他人/不传递其他条件发现','无个人库/既有凭据/真实邮件/AutoDL','未从exec号或可视化UUID推测聊天ID']}
(OUT/'seal-status.json').write_text(json.dumps(seal,ensure_ascii=False,indent=2),encoding='utf-8')
artifacts=[]
for p in sorted(OUT.rglob('*')):
    if p.is_file() and p.name not in {'artifacts-manifest.json','artifacts-manifest.sha256'}:
        artifacts.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
manifest={'sealed_at':seal['sealed_at'],'files':artifacts,'self_excluded':True}
(OUT/'artifacts-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
checksum=sha(OUT/'artifacts-manifest.json')
(OUT/'artifacts-manifest.sha256').write_text(checksum+'  artifacts-manifest.json\n',encoding='ascii')
assert sha(OUT/'report.md')==frozen['report_sha256'] and sha(OUT/'findings.json')==frozen['findings_sha256']
print(json.dumps({'sealed_at':seal['sealed_at'],'artifacts':len(artifacts),'manifest_sha256':checksum,'generated_summary':summary,'ports_released':ports,'input_mismatches':0},ensure_ascii=False,indent=2))
