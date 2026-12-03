"""Use the isolated two-mode runtime with review-local DOM probes."""
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT/'scripts'))
import verify_server_correction_focus_runtime as runtime

kind = sys.argv[1]
if kind == 'original':
    source=(ROOT/'evidence/reviews/2.6/round-01/focus-editable.mjs').read_text(encoding='utf-8')
    source=source.replace('open, until, expect','open, until, expect, pause')
    old="await until(() => browser.evaluate(\"document.activeElement.id==='correction-feedback'\"), 'Expected stale handler focus movement did not occur')"
    assert old in source
    source=source.replace(old,"await pause(300)")
    marker="  expect(after.draft === before.draft && after.target === before.target && !after.disabled, 'Model must keep T values and editability')"
    assert marker in source
    source=source.replace(marker,marker+"\n  expect(after.active === before.active && after.active === 'correction-name', 'Old S completion must leave T input focused')\n  await browser.call('Input.insertText', {text:'键盘继续'})\n  expect(await browser.evaluate(\"document.getElementById('correction-name').value.endsWith('键盘继续')\"), 'Keyboard must still type into T')")
    source=source.replace('reproduced:true,before,after','reproduced:false,passed:true,keyboard_continues:true,before,after')
    edge=OUT/'original-recheck.mjs'
    assert not edge.exists()
    edge.write_text(source,encoding='utf-8')
elif kind=='extra':
    edge=OUT/'extra-focus.mjs'
else:raise ValueError(kind)

original_run=runtime.run
def review_run(command,*args,**kwargs):
    command=list(command)
    if len(command)>1 and command[1]=='scripts/verify_server_correction_focus_edge.mjs':
        command[1]=str(edge)
    return original_run(command,*args,**kwargs)
runtime.run=review_run
sys.argv=[sys.argv[0],'--output',str(OUT/(kind+'-runtime'))]
runtime.main()
