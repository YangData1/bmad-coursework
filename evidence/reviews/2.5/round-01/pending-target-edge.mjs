import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')))throw new Error('Isolated workspace required')
const targets=JSON.parse(await readFile(path.join(workspace,'update-targets.json'),'utf8'))
const checks=[];let browser
try{
  browser=await open(base,path.join(output,'owner'))
  await browser.login('Review_甲',process.env.UPDATE_TEST_PASSWORD)
  const version=await browser.call('Browser.getVersion')
  const sid=targets[0].id,tid=targets[1].id
  const ready=()=>until(()=>browser.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))
  for(const phase of ['PATCH','GET'])for(const destination of ['existing','empty']){
    const r=(await browser.api(`/api/servers/${sid}/registrations`,{estimate_kind:'unknown',expected_end_at:null})).body.data.registration
    let t=null
    if(destination==='existing')t=(await browser.api(`/api/servers/${tid}/registrations`,{estimate_kind:'unknown',expected_end_at:null})).body.data.registration
    await browser.navigate(`/servers/${sid}`);await ready()
    await browser.evaluate(`window.rawPending25=window.fetch;window.heldPending25=false;window.releasedPending25=false;
      window.fetch=async(...args)=>{
        const response=await window.rawPending25(...args);
        const patch=String(args[0])==='/api/registrations/${r.id}'&&args[1]?.method==='PATCH';
        const get=String(args[0])==='/api/registrations/${r.id}'&&(!args[1]?.method||args[1].method==='GET');
        if(patch&&${phase==='GET'})throw new TypeError('Explicit fictional lost update response');
        if(${phase==='PATCH'?'patch':'get'}){window.heldPending25=true;await new Promise(resolve=>window.releasePending25=resolve);window.releasedPending25=true}
        return response
      }`)
    await browser.clickText('保存本人计划更新')
    if(phase==='GET'){
      await until(()=>browser.evaluate("document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或保存本人计划')"))
      await browser.clickText('按原登记编号核对更新结果')
    }
    await until(()=>browser.evaluate('window.heldPending25'))
    await browser.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push('/servers/${tid}')`)
    await ready();await until(()=>browser.evaluate(`location.pathname==='/servers/${tid}'`))
    const snapshot=await browser.evaluate(`({phase:${JSON.stringify(phase)},destination:${JSON.stringify(destination)},
      url:location.pathname,sharedReady:!!document.querySelector('.shared-plans'),
      oldRequestHeld:window.heldPending25&&!window.releasedPending25,
      busyText:document.getElementById('update-feedback').innerText,
      newEndDisabled:document.getElementById('ask-end')?.disabled ?? null,
      newUpdatePresent:!!document.getElementById('save-update'),
      createDisabled:document.querySelector('form fieldset')?.disabled ?? null,
      checkButtonDisabled:[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='核对已保存结果')?.disabled})`)
    await pause(1200)
    expect(await browser.evaluate('!window.releasedPending25'),'Response is still held at observation')
    expect(snapshot.sharedReady&&snapshot.oldRequestHeld,'Independent target loaded before releasing old response')
    const reproduced=destination==='existing'?snapshot.newEndDisabled&&!snapshot.newUpdatePresent:snapshot.createDisabled
    expect(reproduced,'Probe expected to reproduce target blocking')
    await browser.screenshot(`${phase}-${destination}-blocked`)
    await browser.evaluate('window.fetch=window.rawPending25;window.releasePending25()')
    await until(()=>browser.evaluate("!document.getElementById('update-feedback').innerText.includes('正在核对或保存本人计划')"))
    if(destination==='existing')await until(()=>browser.evaluate("!!document.getElementById('save-update')&&!document.getElementById('save-update').disabled&&!document.getElementById('ask-end').disabled"))
    else await until(()=>browser.evaluate("!document.querySelector('form fieldset').disabled"))
    expect((await browser.api(`/api/registrations/${r.id}/end`,{})).status===200,'Cleanup original fictional registration via actual API')
    if(t)expect((await browser.api(`/api/registrations/${t.id}/end`,{})).status===200,'Cleanup destination fictional registration via actual API')
    checks.push({...snapshot,reproduced:true,recoveredAfterRelease:true})
  }
  await writeFile(path.join(output,'result.json'),JSON.stringify({probeCompleted:true,productMeetsTargetIndependence:false,version,checks,real_mail_attempts:0,autodl_operations:0,human_acceptance:null},null,2)+'\n')
}catch(error){await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,checks},null,2)+'\n');throw error}
finally{if(browser)await browser.close()}
