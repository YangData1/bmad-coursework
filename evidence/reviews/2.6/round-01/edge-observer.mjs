// 2.6稳定Edge真实同页修正/成员原ID继续操作/未知/悬挂响应/身份及重启。
import { readFile, writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base,output,workspace,python,restart]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-'))||!process.env.CORRECTION_TEST_PASSWORD)throw new Error('只允许2.6虚构副本')
const password=process.env.CORRECTION_TEST_PASSWORD
const targets=JSON.parse(await readFile(path.join(workspace,'correction-targets.json'),'utf8'))
const [S,T,U,V]=targets.servers
const browsers=[],checks=[],late=[]
const save=(name,value)=>writeFile(path.join(output,name+'.json'),JSON.stringify(value,null,2)+'\n')
async function browser(label){const b=await open(base,path.join(output,label));browsers.push(b);return b}
function worker(args){const r=spawnSync(python,['scripts/verify_server_correction_runtime.py','--workspace',workspace,...args],{cwd:process.cwd(),env:process.env,encoding:'utf8',windowsHide:true});expect(r.status===0,'隔离worker失败：'+r.stdout+r.stderr)}
async function snapshot(name){worker(['--snapshot-output',path.join(output,name+'.json')]);return JSON.parse(await readFile(path.join(output,name+'.json'),'utf8'))}
async function management(b){await b.navigate('/management/servers');await until(()=>b.evaluate("!!document.querySelector('[data-correct-server]') && !document.documentElement.classList.contains('identity-unverified')"))}
async function select(b,id){await until(()=>b.evaluate(`!!document.querySelector('[data-correct-server="${id}"]')`));await b.evaluate(`document.querySelector('[data-correct-server="${id}"]').focus()`);await b.key('Enter','Enter',13);await until(()=>b.evaluate(`!!document.getElementById('correction-name') && document.body.innerText.includes('当前原服务器 ID：${id}') && !document.getElementById('correction-name').disabled && !document.getElementById('correction-name').closest('fieldset').disabled`))}
async function draft(b,name,description='虚构修正说明'){await b.fill('correction-name',name);await b.key('Tab','Tab',9);expect(await b.evaluate("document.activeElement.id==='correction-description'"),'Tab到识别说明');await b.fill('correction-description',description)}
async function submit(b,text='已保存原服务器资料'){await b.clickText('保存原服务器修正');await until(()=>b.evaluate(`document.getElementById('correction-feedback')?.innerText.includes(${JSON.stringify(text)})`))}
async function read(b,id){const r=await b.api(`/api/management/servers/${id}`);expect(r.status===200&&r.cache==='no-store','管理原ID只读/no-store');return r.body.data.server}
async function patch(b,id,body){return b.evaluate(`(async()=>{const c=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch('/api/management/servers/${id}',{method:'PATCH',headers:{'Content-Type':'application/json','X-CSRFToken':c},body:JSON.stringify(${JSON.stringify(body)}),cache:'no-store'});return{status:r.status,body:await r.json()}})()`)}
async function detail(b,id){await b.navigate(`/servers/${id}`);await until(()=>b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))}
async function pending(b,id,method,failure,newId){
  await b.evaluate(`window.rawCorrection=window.fetch;window.oldStarted=false;window.newStarted=false;window.oldFinished=false;window.fetch=async(...args)=>{
    const url=String(args[0]),verb=args[1]?.method||'GET';
    const isOld=url==='/api/management/servers/${id}'&&verb===${JSON.stringify(method)};
    const isNew=url==='/api/management/servers/${newId}'&&verb==='PATCH';
    const r=await window.rawCorrection(...args);
    if(isOld){window.oldStarted=true;await new Promise(resolve=>window.releaseOld=resolve);window.oldFinished=true;${failure?"throw new TypeError('虚构旧响应中断')":'return r'}}
    if(isNew){window.newStarted=true;await new Promise(resolve=>window.releaseNew=resolve);return r}return r}`)
}
try{
  const head=await browser('head'),version=await head.call('Browser.getVersion')
  const privateLogin=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
  await head.login('Review_主管',privateLogin.head_password||password)
  if(restart){
    const original=JSON.parse(await readFile(path.join(output,'final-state.json'),'utf8'))
    for(const row of original.servers){const got=await read(head,row.id);expect(got.name===row.name&&got.version===row.version&&got.enabled===!!row.enabled,'重启管理原ID/名称/version/状态持久')}
    const now=await snapshot('restart-state');expect(JSON.stringify(now)===JSON.stringify(original),'重启前后完整业务状态相等')
    await management(head);await select(head,S.id);await head.screenshot('restart-original')
    await save('restart',{passed:true,version,third_connection_exact:true})
  }else{
    const second=await browser('second'),owner=await browser('owner'),viewer=await browser('viewer'),member=await browser('member')
    await second.login('Review_主管',password);await owner.login('Review_甲',password);await viewer.login('Review_长资料',password);await member.login('Review_普通管理员',password)
    await second.evaluate(`window.correctionFocusTrace=[];window.correctionFocusRaw=window.fetch;
      for(const event of ['focus','pageshow','visibilitychange'])window.addEventListener(event,()=>window.correctionFocusTrace.push({event,hidden:document.hidden,at:performance.now()}));
      window.fetch=async(...args)=>{const watched=String(args[0])==='/api/auth/context';if(watched)window.correctionFocusTrace.push({event:'context-start',at:performance.now()});
        try{const r=await window.correctionFocusRaw(...args);if(watched)window.correctionFocusTrace.push({event:'context-response',status:r.status,at:performance.now()});return r}
        catch(e){if(watched)window.correctionFocusTrace.push({event:'context-error',message:e.message,at:performance.now()});throw e}}`)
    await head.navigate('/management');await until(()=>head.evaluate("!!document.querySelector('a[href=\"/management/servers\"]')"));await head.evaluate("document.querySelector('a[href=\"/management/servers\"]').focus()");await head.key('Enter','Enter',13)
    await until(()=>head.evaluate("!!document.querySelector('[data-correct-server]')"));await select(head,S.id)
    expect(await head.evaluate("document.activeElement.id==='correction-name'"),'选择原对象后焦点进入同页编辑')
    await management(second);await select(second,S.id)
    const before=await snapshot('before-correction')
    await head.fill('correction-name',' \u3000\u0085');await head.clickText('保存原服务器修正')
    await until(()=>head.evaluate("!!document.getElementById('correction-name-error') && document.activeElement.id==='correction-name'"))
    expect((await read(head,S.id)).version===1,'空白拒绝无版本写入')
    const long=('修正后原平台 <script>window.badCorrection=true</script> A  B '+'完整长名称 '.repeat(22)).trimEnd()
    const description='虚构识别说明 <img src=x onerror=window.badCorrection=true>\n'+'完整说明 '.repeat(40)
    await draft(head,' \u0085'+long+'\u3000',description);await submit(head)
    const corrected=await read(head,S.id)
    await save('first-saved-server',corrected)
    expect(corrected.id===S.id&&corrected.name===long&&corrected.description===description&&corrected.version===2,'首尾规范/原ID/版本及说明')
    expect(await head.evaluate("!window.badCorrection && document.getElementById('correction-heading').parentElement.innerText.includes('<script>window.badCorrection=true</script>')"),'名称/说明Vue转义')
    for(const width of [1280,1440,900,640]){
      await head.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false})
      expect(await head.evaluate('document.documentElement.scrollWidth<=innerWidth && devicePixelRatio===1'),'整页无横向溢出且100%')
      await head.evaluate("document.getElementById('correction-name').focus()")
      expect(await head.evaluate("getComputedStyle(document.activeElement).outlineWidth==='2px'"),'修正字段焦点可见')
      await head.key('Tab','Tab',9);expect(await head.evaluate("document.activeElement.id==='correction-description'"),'键盘说明顺序')
      await head.key('Tab','Tab',9);expect(await head.evaluate("document.activeElement.type==='submit'"),'键盘保存顺序')
      await head.screenshot('correction-'+width)
    }
    await head.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    await second.fill('correction-name','旧管理页普通草稿')
    await second.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>second.evaluate("document.getElementById('correction-name')?.value==='旧管理页普通草稿' && !document.documentElement.classList.contains('identity-unverified') && !!document.querySelector('[data-correct-server]')"))
    await draft(second,'旧管理页不应覆盖','旧草稿');await submit(second,'本次修改未保存')
    expect((await read(head,S.id)).version===2,'旧页版本冲突不改保存值')
    await second.clickText('重新读取原服务器 / 核对已保存结果');await until(()=>second.evaluate(`document.getElementById('correction-name')?.value===${JSON.stringify(long)}`))
    await draft(second,T.name,'重名不保存');await submit(second,'该完整名称已登记')
    expect(JSON.stringify(await read(head,S.id))===JSON.stringify(corrected),'重名失败保存整行不变')
    await draft(second,long,'');await submit(second)
    const cleared=await read(head,S.id);expect(cleared.version===3&&cleared.description==='','同项原名仅清空说明成功')
    const after=await snapshot('after-correction')
    expect(JSON.stringify(after.registrations)===JSON.stringify(before.registrations),'修正后原多人/更新/self/撤销遗留逐字段不变')
    expect(JSON.stringify(after.servers.slice(1))===JSON.stringify(before.servers.slice(1)),'其他服务器保持')
    checks.push('P09→P11同页选择/字段焦点/名称规范/空名/长文转义/原名说明/重名/旧页冲突/原登记整行保持')
    await viewer.navigate('/servers');await until(()=>viewer.evaluate(`document.querySelector('.server-list')?.innerText.includes(${JSON.stringify(long)})`))
    expect(!await viewer.evaluate("document.body.innerText.includes('保存原服务器修正')"),'普通成员无管理写表单')
    await detail(viewer,S.id)
    const shared=(await viewer.api(`/api/servers/${S.id}`)).body.data
    expect(shared.server.name===long&&shared.plans.length===3&&shared.plans.some(r=>r.member_disabled),'原ID共享看到新名称及撤销遗留')
    expect(shared.plans.some(r=>r.change_note==='2.6修正前真实更新计划')&&!shared.plans.some(r=>r.id===targets.old.id),'真实更新/self保留')
    for(const width of [1280,1440,900,640]){await viewer.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false});expect(await viewer.evaluate('document.documentElement.scrollWidth<=innerWidth'),'成员详情局部滚动');await viewer.screenshot('member-'+width)}
    expect(await viewer.evaluate('localStorage.length===0 && sessionStorage.length===0 && !window.badCorrection'),'不持久存储/不执行特殊字符')
    for(const r of [await member.api('/api/management/servers'),await member.api(`/api/management/servers/${S.id}`),await patch(member,S.id,{name:'伪造',expected_version:3,role:'head'})])expect(r.status===403&&!r.body.data,'普通成员管理GET/PATCH拒绝零资料')
    const csrf=await head.evaluate(`(async()=>{const r=await fetch('/api/management/servers/${S.id}',{method:'PATCH',headers:{'Content-Type':'application/json'},body:'{}'});return(await r.json()).code})()`)
    expect(csrf==='CSRF_INVALID','修正缺CSRF拒绝')
    // 修正后继续在原服务器本人区更新→结束→新建，其他人的计划保持。
    await detail(owner,S.id);await owner.evaluate("document.getElementById('update-unknown').focus()");await owner.key(' ','Space',32);await owner.fill('update-note','修正后原ID继续计划')
    await owner.clickText('保存本人计划更新');await until(()=>owner.evaluate("document.getElementById('update-feedback')?.innerText.includes('已保存')"))
    await owner.clickText('结束本人登记');await until(()=>owner.evaluate("!!document.querySelector('dialog[open]')"));await owner.clickText('确认结束本人登记')
    await until(()=>owner.evaluate("document.getElementById('end-feedback')?.innerText.includes('原记录保留') && !!document.querySelector('input[value=unknown]')"))
    await owner.evaluate("document.querySelector('input[value=unknown]').focus()");await owner.key(' ','Space',32);await owner.clickText('保存本人使用登记')
    await until(()=>owner.evaluate("!!document.getElementById('save-update') && !document.getElementById('save-update').disabled"))
    const newer=(await owner.api(`/api/servers/${S.id}`)).body.data.registration
    expect(newer.id!==targets.own.id&&newer.server_id===S.id,'修正后本人新建仍原server_id')
    checks.push('成员P06找到新名/原ID P07当前共享、撤销提示/self不复活；原ID本人更新/结束/新建；成员越权/CSRF拒绝')
    // 已提交丢失响应，随后另一管理员又修改；核对当前值不能反推历史请求。
    await management(head);await select(head,U.id)
    await head.evaluate(`window.rawUnknown=window.fetch;window.unknownPatches=0;window.fetch=async(...args)=>{const r=await window.rawUnknown(...args);if(String(args[0])==='/api/management/servers/${U.id}'&&args[1]?.method==='PATCH'){window.unknownPatches++;throw new TypeError('虚构提交响应丢失')}return r}`)
    await draft(head,'未知请求已提交');await submit(head,'暂未确认提交结果')
    expect(await head.evaluate("document.getElementById('correction-name').closest('fieldset').disabled"),'未知时先核对禁止直接重试')
    await head.evaluate('window.fetch=window.rawUnknown')
    const currentU=await read(second,U.id);expect(currentU.version===2,'响应丢失但实际已提交')
    expect((await patch(second,U.id,{name:'后来的当前资料',description:'后来管理员修正',expected_version:2})).status===200,'后续真实修正')
    await head.clickText('重新读取原服务器 / 核对已保存结果')
    await until(()=>head.evaluate("document.getElementById('correction-feedback')?.innerText.includes('不能确定此前未知请求') && document.getElementById('correction-name')?.value==='后来的当前资料'"))
    expect(await head.evaluate('window.unknownPatches===1'),'核对GET不自动重放PATCH')
    await head.screenshot('unknown-current-only')
    // 读取失败必须可重试，不能显示空对象或允许保存。
    await head.evaluate(`window.rawRead=window.fetch;window.fetch=(...args)=>String(args[0])==='/api/management/servers/${V.id}'?Promise.reject(new TypeError('虚构读取失败')):window.rawRead(...args)`)
    await head.evaluate(`document.querySelector('[data-correct-server="${V.id}"]').focus()`);await head.key('Enter','Enter',13)
    await until(()=>head.evaluate("document.getElementById('correction-feedback')?.innerText.includes('未能读取原服务器')"))
    expect(!await head.evaluate("!!document.getElementById('correction-name')"),'读取失败无可保存编辑对象')
    await head.evaluate('window.fetch=window.rawRead');await head.clickText('重新读取原服务器 / 核对已保存结果')
    await until(()=>head.evaluate(`document.getElementById('correction-name')?.value===${JSON.stringify(V.name)}`))
    checks.push('提交丢响应→后来又修正→原ID核对仅当前值/不重放；读取失败/重试不假报空')
    for(const method of ['PATCH','GET'])for(const failure of [false,true]){
      await management(head)
      if(method==='PATCH')await select(head,U.id)
      await pending(head,U.id,method,failure,T.id)
      if(method==='PATCH'){await draft(head,`旧悬挂${method}-${failure}`);await head.clickText('保存原服务器修正')}
      else{await head.evaluate(`document.querySelector('[data-correct-server="${U.id}"]').focus()`);await head.key('Enter','Enter',13)}
      await until(()=>head.evaluate('window.oldStarted && !!window.releaseOld'))
      await select(head,T.id);await draft(head,`新T-${method}-${failure}`);await head.clickText('保存原服务器修正')
      await until(()=>head.evaluate('window.newStarted && !!window.releaseNew'))
      await head.evaluate(`document.querySelector('[data-correct-server="${T.id}"]').focus();window.reviewFocusBefore=document.activeElement.outerHTML;window.reviewFocusEvents=[];document.addEventListener('focusin',e=>window.reviewFocusEvents.push({id:e.target.id,html:e.target.outerHTML.slice(0,240)}),{capture:true})`)
      await head.evaluate('window.releaseOld()');await until(()=>head.evaluate('window.oldFinished'))
      if(method==='PATCH')await until(()=>head.evaluate("document.activeElement.id==='correction-feedback'"),'评审焦点观察未出现')
      await save(`review-focus-${method}-${failure}`,await head.evaluate('({before:window.reviewFocusBefore,after:document.activeElement.outerHTML,events:window.reviewFocusEvents})'))
      expect(await head.evaluate(`document.getElementById('correction-name')?.value==='新T-${method}-${failure}' && document.getElementById('correction-name').closest('fieldset').disabled && document.body.innerText.includes('当前原服务器 ID：${T.id}')`),'旧响应/finally不污染T或解除新请求busy')
      await head.screenshot(`late-${method}-${failure}`)
      await head.evaluate('window.releaseNew()');await until(()=>head.evaluate("document.getElementById('correction-feedback')?.innerText.includes('已保存原服务器资料')"))
      await head.evaluate('window.fetch=window.rawCorrection')
      late.push({method,failure,old_still_pending_when_new_target_editable:true,new_patch_busy_protected:true})
    }
    checks.push('旧PATCH/GET×晚成功/失败四场景：旧请求持续悬挂时新T真实可保存，旧finally不解锁新PATCH')
    await management(second);await select(second,S.id)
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
    // 当前管理权限旧页：合法角色前置仅隔离fixture，不计史诗3真实任免交付。
    worker(['--role','promote']);await member.login('Review_普通管理员',password);await management(member);await select(member,S.id)
    worker(['--role','demote']);await member.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>member.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    expect(!await member.evaluate("!!document.getElementById('correction-name') || !!document.querySelector('[data-correct-server]')"),'失权清管理内容')
    expect((await patch(member,S.id,{name:'失权旧页',expected_version:3})).status===403,'失权旧Cookie修正拒绝')
    // 当前head真实密码重置，新管理请求401，旧页面清除并按原身份分支提示。
    worker(['--reset-head']);expect((await head.api(`/api/management/servers/${S.id}`)).status===401,'真实重置head旧管理会话401')
    await head.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>head.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    expect(!await head.evaluate("!!document.getElementById('correction-name')"),'重置清管理旧页')
    checks.push('合法隔离角色变化旧页清管理/新请求403；真实1.9重置head旧会话401并清内容，真实角色操作后续补验')
    const final=await snapshot('final-state')
    await save('result',{passed:true,version,checks,late,original_server_id:S.id,original_registration:targets.old.id,new_registration:newer.id,
      viewport:'1280x720@1,1440x720@1,900x720@1,640x720@1',third_connection_checked:true,real_mail_attempts:0,autodl_operations:0,human_acceptance:null})
  }
}catch(error){await save('failure',{error:error.message,checks,late,human_acceptance:null});for(let i=0;i<browsers.length;i++)try{await save('failure-diagnostics-'+i,await browsers[i].evaluate("({path:location.pathname,hidden:document.hidden,ready:document.readyState,trace:window.correctionFocusTrace||[],visibleText:document.body.innerText})"));await browsers[i].screenshot('failure')}catch{};throw error}
finally{for(const b of browsers.reverse())await b.close()}
