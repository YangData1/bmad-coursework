// 原生history后退/前进与真实撤销后的旧共享回包；新虚构副本，零业务fixture。
import { readFile,writeFile,mkdir } from 'node:fs/promises'
import path from 'node:path'
import { open,until,expect,pause } from './usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')))throw new Error('只允许虚构副本')
const privateLogin=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const targets=JSON.parse(await readFile(path.join(workspace,'transfer-targets.json'),'utf8'))
const [H,B]=targets.accounts,sid=targets.servers[0].id,api='/api/management/administrators',browsers=[],checks=[]
await mkdir(output,{recursive:true})
const save=(n,v)=>writeFile(path.join(output,n+'.json'),JSON.stringify(v,null,2)+'\n')
async function browser(n,account){const b=await open(base,path.join(output,n));browsers.push(b);await b.login(account.login_name,privateLogin.password);return b}
async function body(b,id,role){const r=(await b.api(`${api}/${id}`)).body.data,t=r.target;return {expected_head_version:r.head.version,expected_revocation_seq:t.revocation_seq,expected_demotion_seq:t.demotion_seq,expected_membership_status:'active',expected_management_role:role}}
async function record(name,passed){checks.push({name,passed});await save('progress',{checks});expect(passed,name)}
try{
  const head=await browser('original-H',H),second=await browser('second-H',H),next=await browser('original-B',B)
  const version=await head.call('Browser.getVersion')
  expect((await second.api(`${api}/${B.account_id}/appoint`,await body(second,B.account_id,'member'))).status===200,'真实任命B')
  await head.evaluate("document.querySelector('a.navigation[href=\"/management\"]').click()")
  await until(()=>head.evaluate("!!document.querySelector('a.management-card[href=\"/management/administrators\"]')"))
  await head.evaluate("document.querySelector('a.management-card[href=\"/management/administrators\"]').click()")
  await until(()=>head.evaluate("!!document.querySelector('table')"))
  await head.navigate('/account')
  expect((await second.api('/api/management/head/transfer',{account_id:B.account_id,...await body(second,B.account_id,'admin')})).status===200,'真实交接B')
  await head.evaluate('history.back()')
  await until(()=>head.evaluate("location.pathname==='/management' && document.querySelector('main').innerText.includes('普通管理员') && !document.querySelector('table')"))
  await record('实际history后退旧P12重新核实后到P09/无候选/无强制重登',!await head.evaluate("!!document.querySelector('dialog[open]') || !!document.querySelector('a[href=\"/management/administrators\"]')"))
  await head.evaluate('history.forward()');await until(()=>head.evaluate("location.pathname==='/account' && !!document.querySelector('[data-account=email]')"))
  await record('实际history前进保留原账号admin权限',(await head.api('/api/auth/context')).body.data.account.role==='admin')
  // 在同一文档内进入真实共享详情，保留已获授权的原响应，随后真实降级/撤销。
  await head.evaluate(`window.rawBack33=window.fetch;window.sharedBack33={};window.fetch=async(...a)=>{const r=await window.rawBack33(...a);if(String(a[0])==='/api/servers/${sid}'&&!window.sharedBack33.release)return new Promise(resolve=>{window.sharedBack33.release=()=>resolve(r)});return r}`)
  await head.evaluate("document.querySelector('a.navigation[href=\"/servers\"]').click()")
  await until(()=>head.evaluate(`!!document.querySelector('a[href="/servers/${sid}"]')`))
  await head.evaluate(`document.querySelector('a[href="/servers/${sid}"]').click()`);await until(()=>head.evaluate('!!window.sharedBack33.release'))
  expect((await next.api(`/api/servers/${sid}`)).body.data.plans.length===2,'实际共享正向数据存在')
  expect((await next.api(`${api}/${H.account_id}/demote`,await body(next,H.account_id,'admin'))).status===200,'真实降级H')
  expect((await next.api(`/api/management/members/${H.account_id}/revoke`,{})).status===200,'另行真实撤销H')
  await head.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>head.evaluate("location.pathname==='/login' && document.querySelector('dialog[open]')?.innerText.includes('成员资格已撤销')"))
  await head.evaluate("[...document.querySelectorAll('dialog button')].find(e=>e.textContent==='关闭提醒').focus()")
  await head.key('Shift','ShiftLeft',16);await head.evaluate('window.sharedBack33.release()');await pause(180)
  await record('真实交接后再撤销/旧共享晚响应零回填且保留后续焦点',await head.evaluate("!document.querySelector('table') && !document.querySelector('a.navigation[href=\"/servers\"]') && document.activeElement.textContent==='关闭提醒' && document.querySelector('dialog[open]').innerText.includes('成员资格已撤销')"))
  for(const b of [head,next]){
    const storage=await b.evaluate('({local:localStorage.length,session:sessionStorage.length,query:location.search})')
    expect(storage.local===0&&storage.session===0&&storage.query==='','新隔离会话无敏感持久存储/URL参数')
  }
  const denied=await head.api(`/api/servers/${sid}`),positive=await next.api(`/api/servers/${sid}`)
  await record('撤销新请求拒绝/no-store/合法head对照/持久存储空',denied.status===403&&!denied.body.data&&positive.status===200&&denied.cache==='no-store'&&positive.cache==='no-store')
  await head.screenshot('revoked-old-shared');await save('results',{passed:true,version,checks,actual_history_back_forward:true,real_appointment_transfer_demotion_revocation:true,real_mail_attempts:0,human_acceptance:null})
}catch(error){for(let i=0;i<browsers.length;i++)try{await browsers[i].screenshot('failure');await save('failure-'+i,await browsers[i].evaluate('({url:location.pathname,text:document.body.innerText})'))}catch{}throw error}
finally{for(const b of browsers.reverse())await b.close()}
