// R26-01：直接检查真实页面document.activeElement，不以模型状态替代焦点。
import { readFile,writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open,until,expect,pause } from './usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
const credentials=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const b=await open(base,output),checks=[]
const save=(name,value)=>writeFile(path.join(output,name+'.json'),JSON.stringify(value,null,2)+'\n')
async function focusState(){return b.evaluate("({active:document.activeElement.id,tag:document.activeElement.tagName,text:document.activeElement.textContent?.trim(),draft:document.getElementById('correction-name')?.value,disabled:document.getElementById('correction-name')?.closest('fieldset').disabled,target:document.body.innerText.match(/当前原服务器 ID：\\d+/)?.[0],focusLog:window.focusProbeLog||[]})")}
async function select(id){await until(()=>b.evaluate(`!!document.querySelector('[data-correct-server="${id}"]')`));await b.evaluate(`document.querySelector('[data-correct-server="${id}"]').focus()`);await b.key('Enter','Enter',13);await until(()=>b.evaluate(`document.body.innerText.includes('当前原服务器 ID：${id}') && !!document.getElementById('correction-name') && !document.getElementById('correction-name').closest('fieldset').disabled`))}
async function page(){await b.navigate('/management/servers');await until(()=>b.evaluate("!!document.querySelector('[data-correct-server]')"))}
async function gate(id,method='PATCH'){
  await b.evaluate(`window.focusRaw=window.fetch;window.focusGateStarted=false;window.focusGateDone=false;window.fetch=async(...args)=>{const r=await window.focusRaw(...args);if(String(args[0])==='/api/management/servers/${id}'&&(args[1]?.method||'GET')===${JSON.stringify(method)}){window.focusGateStarted=true;await new Promise(resolve=>window.focusGateRelease=resolve);window.focusGateDone=true;if(window.focusGateFail)throw new TypeError('虚构旧操作失败')}return r}`)
}
async function release(){await b.evaluate('window.focusGateRelease()');await until(()=>b.evaluate('window.focusGateDone'));await pause(180);await b.evaluate('window.fetch=window.focusRaw')}
async function waitReady(){await until(()=>b.evaluate("!!document.getElementById('correction-name') && !document.getElementById('correction-name').closest('fieldset').disabled"))}
try{
  await b.login('Review_主管',credentials.password)
  // S旧成功/失败→T仍编辑或T新请求正忙，两种状态均验证DOM焦点/随后键盘。
  for(const method of ['PATCH','GET'])for(const failure of [false,true])for(const busy of [false,true]){
    await page();await select(1)
    await gate(1,method);await b.evaluate(`window.focusGateFail=${failure}`)
    if(method==='PATCH'){await b.fill('correction-name',`旧S-${method}-${failure}-${busy}`);await b.clickText('保存原服务器修正')}
    else{await b.clickText('重新读取原服务器 / 核对已保存结果')}
    await until(()=>b.evaluate('window.focusGateStarted && !!window.focusGateRelease'))
    await select(2);await b.fill('correction-name',`T后续草稿-${method}-${failure}-${busy}`)
    if(busy){
      await b.evaluate(`window.newRaw=window.fetch;window.newStarted=false;window.newDone=false;window.fetch=async(...args)=>{const r=await window.newRaw(...args);if(String(args[0])==='/api/management/servers/2'&&args[1]?.method==='PATCH'){window.newStarted=true;await new Promise(resolve=>window.releaseNew=resolve);window.newDone=true}return r}`)
      await b.clickText('保存原服务器修正');await until(()=>b.evaluate('window.newStarted && !!window.releaseNew'))
      await b.evaluate("document.querySelector('[data-correct-server=\"2\"]').focus()")
    }
    await b.evaluate("window.focusProbeLog=[];window.recordFocus=e=>window.focusProbeLog.push({id:e.target.id,tag:e.target.tagName,text:e.target.textContent?.trim()});document.addEventListener('focusin',window.recordFocus,true)")
    const before=await focusState()
    expect(before.disabled===busy,'新T忙碌与预期对应')
    if(!busy)expect(before.active==='correction-name','T仍可编辑且焦点在名称')
    await release()
    const after=await focusState()
    await save(`late-${method}-${failure}-${busy}`,{before,after})
    expect(after.active===before.active&&after.tag===before.tag&&after.text===before.text,'旧操作不得改变当前DOM焦点')
    expect(after.focusLog.length===0,'旧操作不应产生任何focusin事件')
    expect(after.draft===before.draft&&after.target===before.target&&after.disabled===before.disabled,'T草稿/目标/busy保护保持')
    if(!busy){await b.call('Input.insertText',{text:'键盘继续'});expect(await b.evaluate("document.getElementById('correction-name').value.endsWith('键盘继续')"),'旧响应之后仍能直接键盘输入')}
    else{
      await b.evaluate('window.releaseNew()');await until(()=>b.evaluate("window.newDone && !document.getElementById('correction-name').closest('fieldset').disabled"))
      // 用户已选了新的焦点，新T自己的完成也不能把它抢走。
      expect((await focusState()).text===before.text,'新T完成保留用户随后选择的焦点')
    }
    await b.evaluate("document.removeEventListener('focusin',window.recordFocus,true)")
    checks.push({method,failure,busy,passed:true})
  }
  // 同一目标旧操作在用户继续编辑别处或移走又回来后，也不能再夺焦点。
  for(const moveBack of [false,true]){
    await page();await select(3);await gate(3);await b.fill('correction-name',`同目标-${moveBack}`);await b.clickText('保存原服务器修正')
    await until(()=>b.evaluate('window.focusGateStarted'))
    await b.fill('name','随后新增区普通草稿')
    if(moveBack)await b.evaluate("document.querySelector('[data-correct-server=\"3\"]').focus()")
    const before=await focusState();await release();const after=await focusState()
    expect(after.active===before.active&&after.text===before.text,'同目标用户后续焦点也不被完成收尾抢走')
    checks.push({same_target_user_moved:true,moveBack,passed:true})
  }
  // 切走再返回同一ID也属于新上下文，不能仅按当前ID相等放行旧收尾。
  for(const failure of [false,true]){
    await page();await select(1);await gate(1);await b.evaluate(`window.focusGateFail=${failure}`)
    await b.fill('correction-name',`原S返回前保存-${failure}`);await b.clickText('保存原服务器修正')
    await until(()=>b.evaluate('window.focusGateStarted'));await select(2)
    // 返回S的读取不能被旧PATCH闸门拦截，且仍须核对当前保存值。
    await select(1);await b.fill('correction-name','返回S后的新草稿')
    const before=await focusState();await release();const after=await focusState()
    expect(before.active==='correction-name'&&after.active===before.active&&after.draft===before.draft&&!after.disabled,'返回同ID的新操作保持自身焦点/草稿')
    checks.push({revisited_original_id:true,failure,passed:true})
  }
  // 当前目标正常选择/保存/字段错误/重名及恢复仍有可见、可达的正确焦点。
  await page();await select(4)
  await until(()=>b.evaluate("document.activeElement.id==='correction-name'"))
  await b.fill('correction-name',' \u3000');await b.clickText('保存原服务器修正')
  await until(()=>b.evaluate("document.activeElement.id==='correction-name' && !!document.getElementById('correction-name-error')"))
  expect(await b.evaluate("document.activeElement.getAttribute('aria-describedby').includes('correction-name-error') && getComputedStyle(document.activeElement).outlineWidth==='2px'"),'字段错误焦点/关联/可见外框保持')
  await b.fill('correction-name','虚构焦点恢复正常保存');await b.key('Tab','Tab',9)
  expect(await b.evaluate("document.activeElement.id==='correction-description'"),'正常Tab顺序到说明')
  await b.key('Tab','Tab',9);await b.key('Enter','Enter',13)
  await until(()=>b.evaluate("document.activeElement.id==='correction-feedback' && document.getElementById('correction-feedback').innerText.includes('已保存原服务器资料')"))
  const targetName=(await b.api('/api/management/servers/2')).body.data.server.name
  await b.fill('correction-name',targetName);await b.clickText('保存原服务器修正')
  await until(()=>b.evaluate("document.activeElement.id==='correction-name' && !!document.getElementById('correction-name-error')"))
  await b.fill('correction-name','虚构错误恢复后名称');await b.clickText('保存原服务器修正')
  await until(()=>b.evaluate("document.activeElement.id==='correction-feedback' && document.getElementById('correction-feedback').innerText.includes('已保存原服务器资料')"))
  await b.screenshot('normal-error-recovery-focus')
  checks.push({normal_selection_save_field_duplicate_recovery:true,passed:true})
  // 放弃未保存S草稿，选择T后焦点停在T；P11没有新增取消确认弹窗。
  await select(1);await b.fill('correction-name','放弃此普通草稿');await select(2)
  await until(()=>b.evaluate("document.activeElement.id==='correction-name' && !document.getElementById('correction-name').value.includes('放弃此普通草稿')"))
  checks.push({cancel_draft_by_selecting_another_target:true,passed:true})
  await save('result',{passed:true,checks,version:await b.call('Browser.getVersion'),actual_dom_focus:true,human_acceptance:null})
}catch(error){await save('failure',{error:error.message,checks,focus:await focusState()});await b.screenshot('failure');throw error}
finally{await b.close()}
