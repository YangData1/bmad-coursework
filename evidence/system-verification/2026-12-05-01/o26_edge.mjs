// O26-01：脱敏生命周期/context采集；无故障注入观察与受控故障分别记录。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../scripts/usage_registration_edge_helpers.mjs'
const [base, output, workspace] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-o26-'))) throw new Error('仅允许本轮新虚构副本')
const targets = JSON.parse(await readFile(path.join(workspace, 'correction-targets.json'), 'utf8'))
const password = process.env.O26_TEST_PASSWORD
if (!password) throw new Error('缺少本轮内部随机口令')
const sid = targets.servers[0].id
const observations = [], controlled = [], browsers = []
const save = (name, value) => writeFile(path.join(output, name + '.json'), JSON.stringify(value, null, 2) + '\n')
const instrumentation = `(() => {
  const raw = window.fetch.bind(window); window.o26Trace=[];window.o26Sequence=0;
  const record=(event,more={})=>window.o26Trace.push({event,at:performance.now(),path:location.pathname,
    hidden:document.hidden,identityHidden:document.documentElement.classList.contains('identity-unverified'),...more});
  for(const event of ['focus','blur','pageshow','pagehide'])window.addEventListener(event,e=>record(event,{trusted:e.isTrusted}));
  document.addEventListener('visibilitychange',e=>record('visibilitychange',{trusted:e.isTrusted}));
  window.fetch=async(...args)=>{
    const url=String(args[0]),method=(args[1]?.method||'GET').toUpperCase();
    const context=url==='/api/auth/context',patch=url==='/api/management/servers/${sid}'&&method==='PATCH';
    if(!context&&!patch)return raw(...args);
    const sequence=++window.o26Sequence;record(context?'context-start':'patch-start',{sequence,method});
    try{
      let response;const fault=context?window.o26Fault:null;if(fault)window.o26Fault=null;
      if(fault==='network'){record('injected-network',{sequence});throw new TypeError('FICTIONAL_O26_NETWORK');}
      if(fault==='http')response=new Response(JSON.stringify({ok:false,code:'DATABASE_BUSY',request_id:'fictional-o26-http'}),
        {status:503,headers:{'Content-Type':'application/json','X-Request-ID':'fictional-o26-http','Cache-Control':'no-store'}});
      else if(fault==='parse')response=new Response('fictional invalid JSON',{status:200,headers:{'Content-Type':'application/json','X-Request-ID':'fictional-o26-parse','Cache-Control':'no-store'}});
      else response=await raw(...args);
      record(context?'context-response':'patch-response',{sequence,status:response.status,request_id:response.headers.get('X-Request-ID'),
        content_type:response.headers.get('Content-Type'),cache:response.headers.get('Cache-Control'),injected:fault||null});
      const json=response.json.bind(response);response.json=async()=>{try{const payload=await json();
        record(context?'context-parsed':'patch-parsed',{sequence,ok:payload?.ok===true,code:payload?.code||null,
          request_id:payload?.request_id||null});return payload;
        }catch(error){record('parse-error',{sequence,error_type:error.name,injected:fault||null});throw error;}};
      if(patch&&window.o26HoldPatch){window.o26HoldPatch=false;window.o26PatchWaiting=true;
        await new Promise(resolve=>window.o26ReleasePatch=resolve);record('patch-released',{sequence});}
      return response;
    }catch(error){record('fetch-error',{sequence,error_type:error.name,injected:context&&!!window.o26InjectedCase});throw error;}
  };
})();`
async function select(b) {
  await until(() => b.evaluate(`!!document.querySelector('[data-correct-server="${sid}"]')`))
  await b.evaluate(`document.querySelector('[data-correct-server="${sid}"]').focus()`)
  await b.key('Enter')
  await until(() => b.evaluate("!!document.getElementById('correction-name') && !document.getElementById('correction-name').closest('fieldset').disabled"))
}
async function focusAndWait(b) {
  const count = await b.evaluate("window.o26Trace.filter(x=>x.event==='context-parsed').length")
  await b.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(() => b.evaluate(`window.o26Trace.filter(x=>x.event==='context-parsed').length>${count} && !document.documentElement.classList.contains('identity-unverified')`))
}
try {
  const b = await open(base, output); browsers.push(b)
  await b.call('Page.addScriptToEvaluateOnNewDocument', { source: instrumentation })
  await b.login('Review_主管', password)
  await b.navigate('/management/servers'); await select(b)
  const version = await b.call('Browser.getVersion')
  const targetId = (await b.call('Target.getTargetInfo')).targetInfo.targetId
  await b.fill('correction-name', 'O26原生切回未保存草稿')
  const other = (await b.call('Target.createTarget', { url: 'about:blank', background: true })).targetId
  try {
    const traceStart = await b.evaluate('window.o26Trace.length')
    await b.call('Target.activateTarget', { targetId: other }); await pause(200)
    await b.call('Target.activateTarget', { targetId }); await pause(300)
    await until(() => b.evaluate("!!document.getElementById('correction-name') && !document.documentElement.classList.contains('identity-unverified')"))
    const events = await b.evaluate(`window.o26Trace.slice(${traceStart})`)
    const retained = await b.evaluate("document.getElementById('correction-name')?.value==='O26原生切回未保存草稿'")
    observations.push({ kind: 'native-target-activation', actual_events: events, draft_retained: retained,
      visibility_transition_observed: events.some(e => e.event === 'visibilitychange'), human_operation: false })
    expect(retained, '原生目标切回草稿未保持')
  } finally { await b.call('Target.closeTarget', { targetId: other }) }
  await until(() => b.evaluate("!!document.getElementById('correction-name') && !document.documentElement.classList.contains('identity-unverified')"))
  for (let round = 1; round <= 10; round++) {
    const draft = 'O26无故障注入草稿' + round
    await b.fill('correction-name', draft); await focusAndWait(b)
    const retained = await b.evaluate(`document.getElementById('correction-name')?.value===${JSON.stringify(draft)}`)
    observations.push({ kind: 'scripted-focus-without-fault-injection', round, draft_retained: retained, human_operation: false })
    expect(retained, '无故障注入focus草稿未保持')
  }
  await b.fill('correction-name', targets.servers[0].name)
  await b.fill('correction-description', 'O26明确虚构一次保存')
  await b.evaluate('window.o26HoldPatch=true')
  await b.clickText('保存原服务器修正')
  await until(() => b.evaluate('window.o26PatchWaiting===true'))
  await focusAndWait(b)
  await b.evaluate('window.o26ReleasePatch()')
  await until(() => b.evaluate("window.o26Trace.some(x=>x.event==='patch-parsed')"))
  const stored = await b.api('/api/management/servers/' + sid)
  expect(stored.status === 200 && stored.body.data.server.description === 'O26明确虚构一次保存', '在途保存按原ID核对')
  observations.push({ kind: 'patch-response-held-across-focus', server_id: sid, saved_version: stored.body.data.server.version, explicit_read: true })
  for (const fault of ['network', 'http', 'parse']) {
    if (!await b.evaluate("!!document.getElementById('correction-name')")) await select(b)
    await b.fill('correction-name', 'O26受控故障前草稿')
    await b.evaluate(`window.o26InjectedCase=${JSON.stringify(fault)};window.o26Fault=${JSON.stringify(fault)};window.dispatchEvent(new Event('focus'))`)
    await until(() => b.evaluate("document.body.innerText.includes('未能核实当前身份，请重试')"))
    const closed = await b.evaluate("!document.getElementById('correction-name') && !document.querySelector('[data-correct-server]') && !document.querySelector('dialog[open]')")
    expect(closed, '核实失败清管理内容且无错误角色提醒')
    await b.screenshot('injected-' + fault)
    await b.clickText('核对当前登录状态')
    await until(() => b.evaluate("!!document.querySelector('[data-correct-server]') && !document.documentElement.classList.contains('identity-unverified')"))
    const noAutoTarget = await b.evaluate("!document.getElementById('correction-name')")
    await select(b)
    const real = await b.api('/api/management/servers/' + sid)
    expect(real.body.data.server.version === stored.body.data.server.version, '恢复不自动重放保存')
    controlled.push({ injected: fault, failed_closed: closed, no_false_notice: true, explicit_retry: true,
      no_automatic_target: noAutoTarget, original_id_selected: sid, saved_version_unchanged: true })
    await b.evaluate('window.o26InjectedCase=null')
  }
  const trace = await b.evaluate('window.o26Trace')
  expect(trace.filter(e => e.event === 'patch-start').length === 1, '只有一次明确保存，无自动重放PATCH')
  await save('trace', { note: 'sequence是采集序号，不是应用内部identityGeneration；无Cookie/token/密码/完整响应体。', events: trace })
  await save('results', { passed: true, version, observations, controlled, patch_requests: 1,
    natural_root_cause_reproduced: false, status: 'open/root-cause-unknown', independent_review: false, human_acceptance: null })
} catch (error) {
  await save('failure', { error: error.message, observations, controlled, status: 'open/root-cause-unknown' })
  for (const b of browsers) try { await save('failure-trace', await b.evaluate('window.o26Trace||[]')); await b.screenshot('failure') } catch {}
  throw error
} finally { for (const b of browsers.reverse()) await b.close() }
