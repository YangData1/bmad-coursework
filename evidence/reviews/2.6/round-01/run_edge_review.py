"""Run unmodified runtime with an evidence-local Edge observer; no product edits."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_server_correction_runtime as runtime

source = (ROOT / 'scripts/verify_server_correction_edge.mjs').read_text(encoding='utf-8')
source = source.replace("from './usage_registration_edge_helpers.mjs'", "from '../../../../scripts/usage_registration_edge_helpers.mjs'")
old = "      await head.evaluate('window.releaseOld()');await until(()=>head.evaluate('window.oldFinished'))"
new = """      await head.evaluate(`document.querySelector('[data-correct-server="${T.id}"]').focus();window.reviewFocusBefore=document.activeElement.outerHTML;window.reviewFocusEvents=[];document.addEventListener('focusin',e=>window.reviewFocusEvents.push({id:e.target.id,html:e.target.outerHTML.slice(0,240)}),{capture:true})`)
      await head.evaluate('window.releaseOld()');await until(()=>head.evaluate('window.oldFinished'))
      if(method==='PATCH')await until(()=>head.evaluate("document.activeElement.id==='correction-feedback'"),'评审焦点观察未出现')
      await save(`review-focus-${method}-${failure}`,await head.evaluate('({before:window.reviewFocusBefore,after:document.activeElement.outerHTML,events:window.reviewFocusEvents})'))"""
assert old in source
source = source.replace(old, new)
# Probe explicit failure and recovery after completing the existing scenario matrix.
marker = "    // 当前管理权限旧页：合法角色前置仅隔离fixture，不计史诗3真实任免交付。"
probe = """    await management(second);await select(second,S.id)
    await second.fill('correction-name','评审核实失败前草稿')
    await second.evaluate(`window.reviewIdentityRaw=window.fetch;window.fetch=(...args)=>String(args[0])==='/api/auth/context'?Promise.reject(new TypeError('评审注入身份核实网络失败')):window.reviewIdentityRaw(...args);window.dispatchEvent(new Event('focus'))`)
    await until(()=>second.evaluate("document.body.innerText.includes('未能核实当前身份，请重试') && !document.getElementById('correction-name') && !document.querySelector('[data-correct-server]')"))
    expect(await second.evaluate("location.pathname==='/management/servers' && !document.querySelector('dialog[open]')"),'核实网络失败不误报撤销/降级/重置')
    await second.screenshot('review-identity-error')
    await second.evaluate('window.fetch=window.reviewIdentityRaw');await second.clickText('核对当前登录状态')
    await until(()=>second.evaluate("!!document.querySelector('[data-correct-server]') && !document.body.innerText.includes('未能核实当前身份')"))
    expect(!await second.evaluate("!!document.getElementById('correction-name')"),'失败后目标及草稿清除，不自行恢复旧目标')
    await select(second,S.id);expect((await read(second,S.id)).id===S.id,'显式按原ID恢复读取')
    await save('review-identity-recovery',{passed:true,failed_closed:true,retry_restored:true,no_false_role_notice:true,explicit_original_id:true})
"""
assert marker in source
source = source.replace(marker, probe + marker)
edge = OUT / 'edge-observer.mjs'
assert not edge.exists()
edge.write_text(source, encoding='utf-8')
original_run = runtime.run
def observed_run(command, *args, **kwargs):
    command = list(command)
    if len(command) > 1 and command[1] == 'scripts/verify_server_correction_edge.mjs':
        command[1] = str(edge)
    return original_run(command, *args, **kwargs)
runtime.run = observed_run
runtime.verify(OUT / 'runtime-01')
