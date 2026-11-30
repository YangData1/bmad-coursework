import sys,sqlite3,json,importlib.metadata,subprocess
print(json.dumps({'python':sys.version,'sqlite':sqlite3.sqlite_version,'packages':{n:importlib.metadata.version(n) for n in ['Flask','Werkzeug','Flask-WTF','waitress','pytest','email-validator']}},ensure_ascii=False))
for c in [['node','--version'],['npm.cmd','--version'],['uv','--version']]:
 print(c[0],subprocess.check_output(c,text=True).strip())
