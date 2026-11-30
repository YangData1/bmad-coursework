import sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tools'))
import lab_runtime as lab
from waitress import serve
serve(lab.application('demo','counterexample.sqlite3','counterexample-inbox.json'),host='127.0.0.1',port=8041)
