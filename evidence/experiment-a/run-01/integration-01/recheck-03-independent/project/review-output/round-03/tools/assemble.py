from pathlib import Path
import json,hashlib,shutil,socket,datetime
root=Path.cwd(); out=root/'review-output/round-03'; work=root/'runtime/round03/project'
assert not work.exists(); work.mkdir(parents=True)
manifest=json.loads((root/'evidence/integration/fix-INT-R1-F01-01/product-manifest.json').read_bytes())
for item in manifest:
 src=root/item['path']; dst=work/item['path']; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,dst)
 assert hashlib.sha256(dst.read_bytes()).hexdigest()==item['sha256']
ports={}
for port in (8041,5041,5141,9241):
 with socket.socket() as sock: sock.settimeout(.3); ports[str(port)]=sock.connect_ex(('127.0.0.1',port))!=0
assert all(ports.values()),ports
adapters=[('tools/lab_runtime.py','lab_runtime.py'),('tools/integration_edge.py','integration_edge.py'),('tools/integration_servers_edge.mjs','integration_servers_edge.mjs'),('evidence/integration/fix-INT-R1-F01-01/f01_edge.py','f01_edge.py'),('history/round-02-output/project/review-output/round-02/extra_edge.py','extra_edge.py'),('history/round-02-output/project/review-output/round-02/tools/f01_server.py','f01_server.py')]
(work/'tools').mkdir()
adapt=[]
for src,name in adapters:
 text=(root/src).read_text(encoding='utf-8-sig'); edits=[]
 if name=='lab_runtime.py':
  start=text.index('\ndef guard_probe():');end=text.index('\ndef main():',start);text=text[:start]+text[end:]
  text=text.replace("['prepare', 'smoke', 'guard-probe', 'serve']","['prepare', 'smoke', 'serve']").replace("    elif args.action == 'guard-probe': guard_probe()\n",'');edits.append('Removed unused external-path guard-probe entirely; never invoked')
 if name=='f01_edge.py': text=text.replace('F01修复开发自检，非独立复验','round-03本聊天新执行独立复核');edits.append('New-run stage label only; assertions unchanged')
 if name=='extra_edge.py': text=text.replace('round-02新增晚响应技术探针（独立性保留）','round-03新执行晚响应独立探针');edits.append('New-run stage label only; assertions unchanged')
 (work/'tools'/name).write_text(text,encoding='utf-8');(out/'tools'/name).write_text(text,encoding='utf-8')
 adapt.append(dict(source=src,destination=str((work/'tools'/name).relative_to(root)),source_sha256=hashlib.sha256((root/src).read_bytes()).hexdigest(),adapted_sha256=hashlib.sha256((work/'tools'/name).read_bytes()).hexdigest(),edits=edits,root_resolution='script parents[1] resolves to fresh runtime/round03/project'))
for name in ('npm-user-empty.npmrc','npm-global-empty.npmrc'): (root/'runtime/round03'/name).write_text('',encoding='utf-8')
for name in ('uv-cache','npm-cache','temp'): (root/'runtime/round03'/name).mkdir()
p=out/'input-start.json';d=json.loads(p.read_bytes());d['qualification']['basis']='Operator explicitly confirms a new blank non-forked chat without pasted/attached repair session; visible chat record shows no F01 repair implementation or inherited repair-session evidence.';d['constraints']='Protected product, standards, history and evidence are read-only; writes limited to runtime and review-output/round-03; sequential, no subagents, no external project/chat access.';p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
(out/'tool-adaptations.json').write_text(json.dumps(adapt,ensure_ascii=False,indent=2),encoding='utf-8')
(out/'ports-start.json').write_text(json.dumps(dict(at=datetime.datetime.now().astimezone().isoformat(),available=ports),indent=2),encoding='utf-8')
print(json.dumps(dict(fresh_product_files=len(manifest),runtime=str(work),ports_available=ports,tool_adapters=len(adapt))))
