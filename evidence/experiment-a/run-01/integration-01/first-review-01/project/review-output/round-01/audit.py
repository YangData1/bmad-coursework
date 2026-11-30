import sys, json, hashlib, subprocess, os
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"review-output/round-01"
def now(): return datetime.now().astimezone().isoformat()
def emit(e):
    with (OUT/"commands.jsonl").open("a",encoding="utf-8") as f: f.write(json.dumps(e,ensure_ascii=False)+"\n")
def local(s):
    p=(ROOT/s).resolve()
    if not p.is_relative_to(ROOT): raise ValueError("outside project")
    return p
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="read":
        for s in sys.argv[2:]:
            p=local(s); text=p.read_text(encoding="utf-8-sig")
            emit({"at":now(),"action":"read-full","path":s,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
            print("FILE:",s)
            for i,line in enumerate(text.splitlines(),1): print(f"{i}: {line}")
    elif mode=="range":
        p=local(sys.argv[2]); a=int(sys.argv[3]); b=int(sys.argv[4]); lines=p.read_text(encoding="utf-8-sig").splitlines()
        emit({"at":now(),"action":"read-lines","path":sys.argv[2],"start":a,"end":min(b,len(lines))})
        for i in range(a-1,min(b,len(lines))): print(f"{i+1}: {lines[i]}")
    elif mode=="run":
        label=sys.argv[2]; args=sys.argv[3:]; start=now(); run_cwd=ROOT
        if args[:1]==["--cwd"]: run_cwd=local(args[1]); args=args[2:]
        env=os.environ.copy()
        env.update({"PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1","UV_NO_CONFIG":"1","UV_CACHE_DIR":str(ROOT/"runtime/review-cache/uv"),"UV_PYTHON_INSTALL_DIR":str(ROOT/"runtime/review-cache/python"),"UV_PYTHON_DOWNLOADS":"never","PIP_CONFIG_FILE":os.devnull,"NPM_CONFIG_USERCONFIG":str(ROOT/"runtime/review-cache/npmrc"),"NPM_CONFIG_GLOBALCONFIG":str(ROOT/"runtime/review-cache/npm-globalrc"),"NPM_CONFIG_CACHE":str(ROOT/"runtime/review-cache/npm"),"NPM_CONFIG_UPDATE_NOTIFIER":"false","XDG_CONFIG_HOME":str(ROOT/"runtime/review-cache/config"),"PYTEST_ADDOPTS":""})
        (ROOT/"runtime/review-cache").mkdir(parents=True,exist_ok=True)
        for f in ("npmrc","npm-globalrc"):
            q=ROOT/"runtime/review-cache"/f
            if not q.exists(): q.write_text("",encoding="utf-8")
        for k in list(env):
            if k.startswith("SMTP_") or k in {"APP_MODE","DATABASE_PATH","SECRET_KEY","OTP_HMAC_KEY","DB_BUSY_TIMEOUT_MS","COOKIE_SECURE","PYTHONPATH","PYTHONHOME"}: env.pop(k,None)
        temp=ROOT/"runtime/review-temp"; temp.mkdir(parents=True,exist_ok=True)
        env.update({"TEMP":str(temp),"TMP":str(temp),"PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1"})
        log=OUT/(label+".log")
        emit({"at":start,"action":"command-start","label":label,"cwd":str(run_cwd),"argv":args})
        with log.open("w",encoding="utf-8") as f:
            result=subprocess.run(args,cwd=run_cwd,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        emit({"at":now(),"action":"command-end","label":label,"exit_code":result.returncode,"log":str(log.relative_to(ROOT))})
        print(log.read_text(encoding="utf-8",errors="replace"))
        sys.exit(result.returncode)
