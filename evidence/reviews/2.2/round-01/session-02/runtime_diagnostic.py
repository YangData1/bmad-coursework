"""Review-only copy adds one wait after async notice acknowledgment, no product/tool source edits."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).parent
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_usage_registration_runtime as runtime

original = (ROOT / 'scripts/verify_usage_registration_edge.mjs').read_text(encoding='utf-8')
needle = "await member.clickText('使用当前密码登录')"
assert original.count(needle) == 1
diagnostic = original.replace("'./usage_registration_edge_helpers.mjs'",
                               repr((ROOT / 'scripts/usage_registration_edge_helpers.mjs').as_uri()))
diagnostic = diagnostic.replace(needle, needle + '\n    await until(() => member.evaluate("!document.querySelector(\'dialog[open]\') && !document.querySelector(\'fieldset\')?.disabled"), \'诊断：等待提醒确认完成\')')
script = OUT / 'edge_wait_diagnostic.mjs'
script.write_text(diagnostic, encoding='utf-8')
actual_run = runtime.run
def diagnostic_run(command, *args, **kwargs):
    command = [str(script) if x == 'scripts/verify_usage_registration_edge.mjs' else x for x in command]
    return actual_run(command, *args, **kwargs)
runtime.run = diagnostic_run
runtime.verify(OUT / 'runtime-diagnostic')
