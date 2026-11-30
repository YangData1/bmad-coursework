from pathlib import Path
import os,json,hashlib,shutil,subprocess,datetime
root=Path.cwd();out=root/'review-output/round-03';work=root/'runtime/round03/project';runtime=work/'runtime';public=out/'artifacts';public.mkdir()
origins=[]
for folder in runtime.iterdir():
 if not folder.is_dir() or not (folder.name.startswith(('f01-edge-','extra-edge-','story17-edge-')) or folder.name=='servers-edge'):continue
 for source in folder.iterdir():
  allowed=source.is_file() and (source.name=='result.json' or source.suffix=='.png' or source.name in ['backend.log','restart-backend.log','vite.log','restart-vite.log','servers-edge.log','servers-restart-edge.log','edge.log'] or (folder.name=='servers-edge' and source.suffix=='.json'))
  if not allowed:continue
  target=public/folder.name/source.name;target.parent.mkdir(exist_ok=True);shutil.copyfile(source,target)
  origins.append(dict(source=source.relative_to(root).as_posix(),public=target.relative_to(out).as_posix(),bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),origin='New round-03 run; no historical execution artifacts copied'))
source=work/'review-output/round-03/profile-preflight-probe.json';shutil.copyfile(source,public/'original-node-counterexample.json')
origins.append(dict(source=source.relative_to(root).as_posix(),public='artifacts/original-node-counterexample.json',sha256=hashlib.sha256(source.read_bytes()).hexdigest(),origin='Original historical Node probe executed anew unchanged against new runtime product'))
(out/'artifact-origins.json').write_text(json.dumps(origins,ensure_ascii=False,indent=2),encoding='utf-8')
build=[]
for p in (work/'frontend/dist').rglob('*'):
 if p.is_file():build.append(dict(path=p.relative_to(work).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(out/'build-manifest.json').write_text(json.dumps(build,indent=2),encoding='utf-8')
py=work/'.venv/Scripts/python.exe'
program="import sys,sqlite3,json,importlib.metadata as m;print(json.dumps({'python':sys.version.split()[0],'sqlite':sqlite3.sqlite_version,'flask':m.version('flask'),'waitress':m.version('waitress'),'pytest':m.version('pytest')}))"
env=os.environ.copy();env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
versions=json.loads(subprocess.check_output([str(py),'-I','-B','-c',program],cwd=work,env=env,text=True,encoding='utf-8'))
versions['node']=subprocess.check_output(['node','--version'],cwd=work,text=True).strip();versions['uv']=subprocess.check_output(['uv','--no-config','--version'],cwd=work,text=True).strip();versions['npm']=subprocess.check_output(['npm.cmd','--userconfig',str(root/'runtime/round03/npm-user-empty.npmrc'),'--globalconfig',str(root/'runtime/round03/npm-global-empty.npmrc'),'--version'],cwd=work,text=True).strip()
(out/'versions.json').write_text(json.dumps(versions,indent=2),encoding='utf-8')
summary=[]
for p in public.rglob('*.json'):
 d=json.loads(p.read_bytes())
 if p.name!='original-node-counterexample.json': assert d.get('result')=='passed',(str(p),d.get('result'))
 summary.append(dict(path=p.relative_to(out).as_posix(),result=d.get('result','contract_met='+str(d.get('contract_met'))),steps=len(d.get('steps',[])),checks=len(d.get('checks',[])),ports_released=d.get('ports_released'),browser=d.get('browser',d.get('browser_version'))))
(out/'execution-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(public_artifacts=len(origins),build_files=len(build),versions=versions,new_execution_results=summary),ensure_ascii=False,indent=2))
