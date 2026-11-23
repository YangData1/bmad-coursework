"""Reuse the original reviewed isolated worker/DB orchestration, without changing round-01."""
import importlib.util, json, hashlib
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
old=OUT.parent/'round-01/status_feedback_probe.py'
spec=importlib.util.spec_from_file_location('s13_original_recheck',old)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.OUT=OUT
module_body=OUT/'original-trigger.mjs'
# The original runner expects this filename. Only a new round-02 probe body is staged.
expected=OUT/'status-feedback-probe.mjs'
assert not expected.exists()
expected.write_bytes(module_body.read_bytes())
(OUT/'original-trigger-provenance.json').write_text(json.dumps({'runner_source':old.relative_to(ROOT).as_posix(),'runner_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'body':'original-trigger.mjs','body_sha256':hashlib.sha256(module_body.read_bytes()).hexdigest(),'boundary':'首轮源码只读复用、原同页focus触发及独立/第三连接fixture；非真实审核'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
module.probe()
