"""Reuse original independent failure triggers, with fixed-outcome assertions in new files."""
from pathlib import Path
import difflib,json,hashlib
OUT=Path(__file__).resolve().parent
OLD=OUT.parent/'round-01'
changes=[]
def transform(src,name,replacements):
    old=(OLD/src).read_text(encoding='utf-8');new=old
    for before,after in replacements:
        assert before in new,before
        new=new.replace(before,after)
    (OUT/name).write_text(new,encoding='utf-8')
    changes.append(dict(original=src,output=name,original_sha256=hashlib.sha256((OLD/src).read_bytes()).hexdigest(),diff=''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile=src,tofile=name))))
transform('late-error-probe.mjs','original-probe-recheck.mjs',[
    ("assert.equal(observed.ready,'ready'); assert.equal(observed.uncertain,true)","assert.equal(observed.ready,'ready'); assert.equal(observed.uncertain,false)"),
    ("assert.equal(observed.context,null); assert.equal(observed.retry_check,false); assert.equal(observed.retry_ask,false)","assert.equal(observed.context,null); assert.equal(observed.retry_check,false); assert.equal(observed.retry_ask,true); assert.equal(observed.can_end,true); assert.equal(observed.posts,1)"),
    ('./late-error-probe.json','./original-probe-recheck.json'),
    ('reproduced:true','reproduced:false,repair_verified:true'),
])
transform('late-error-edge.mjs','original-edge-recheck.mjs',[
    ("document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或处理原登记')","!document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或处理原登记')"),
    ("expect(page.end_disabled && page.original_id_check_buttons===0,'晚错误造成无原ID入口且结束被禁用')","expect(!page.end_disabled && !page.has_unknown && page.original_id_check_buttons===0 && page.posts===1,'废弃错误不阻塞新N或回填未知')"),
    ("expect(persists,'普通读取不能恢复')","expect(!persists,'普通读取保持恢复状态')"),
    ("'late-error-blocks-new-registration'","'late-error-no-longer-blocks-new-registration'"),
    ('reproduced:true','reproduced:false,repair_verified:true'),
])
(OUT/'original-probe-adaptations.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
