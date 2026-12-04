"""记录实际冷环境版本；不读取用户包管理器配置。"""
from pathlib import Path
import importlib.metadata as metadata
import json
import sqlite3
import subprocess
import sys
from batch import OUT,clean_env,save

result=dict(python=sys.version,executable=sys.executable,sqlite=sqlite3.sqlite_version,
    packages={name:metadata.version(name) for name in ['Flask','Werkzeug','Flask-WTF','waitress','pytest']},
    node=subprocess.check_output(['node','--version'],env=clean_env(),text=True).strip(),
    npm=subprocess.check_output(['npm.cmd','--version'],env=clean_env(),text=True).strip(),
    uv=subprocess.check_output(['uv','--no-config','--version'],env=clean_env(),text=True).strip(),
    cold_environment=True,personal_config_used=False)
save(OUT/'cold-environment.json',result)
print(json.dumps(result,ensure_ascii=True))
