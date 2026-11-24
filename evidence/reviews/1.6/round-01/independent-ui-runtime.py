"""复用隔离生命周期；仅替换本轮浏览器探针，不修改产品或开发工具原件。"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_revocation_runtime as runtime

original_run = runtime.run
def reviewed_run(args, *rest, **kwargs):
    if len(args) > 1 and args[1] == 'scripts/verify_revocation_edge.mjs':
        args = [args[0], str(Path(__file__).with_name('independent-ui-driver.mjs')), *args[2:]]
    return original_run(args, *rest, **kwargs)

runtime.run = reviewed_run
runtime.verify(Path(__file__).with_name('runtime-ui-01'))
