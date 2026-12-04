// 只对本批新虚构服务做恢复/冷启动烟测，不重复20条故事人工验收。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect } from '../../../scripts/usage_registration_edge_helpers.mjs'
const [base,output,source,lifecyclePath]=process.argv.slice(2)
const allowed=path.resolve('D:/UserData/Documents/ChatGPT/_codex-isolated-validation/system-20261205-02')
if(!path.resolve(source).startsWith(allowed+path.sep))throw new Error('仅允许本批虚构源目录')
const privateData=JSON.parse(await readFile(path.join(source,'instance/private-system.json'),'utf8'))
const expected=JSON.parse(await readFile(lifecyclePath,'utf8'))
const browsers=[]
try{
  const head=await open(base,path.join(output,'head'));browsers.push(head)
  const old=await open(base,path.join(output,'original'));browsers.push(old)
  await head.login('System_B',privateData.password);await old.login('System_Head',privateData.password)
  const h=await head.api('/api/auth/context'),o=await old.api('/api/auth/context')
  expect(h.status===200&&h.body.data.account.account_id===expected.head_account_id&&h.body.data.account.role==='head','最新归属仍为B且原ID保持')
  expect(h.body.data.permissions.head&&h.body.data.permissions.management,'新主管理员正常权限')
  expect(o.status===200&&o.body.data.account.account_id===expected.original_head_id&&o.body.data.account.role==='member','原H重审后仅普通成员')
  expect(o.body.data.permissions.shared&&!o.body.data.permissions.management,'原H成员可读且不恢复管理权')
  expect((await head.api('/api/management/administrators')).status===200,'新head专属读取')
  expect((await old.api('/api/management/administrators')).status===403,'原H新请求拒绝')
  const shared=await head.api('/api/servers/'+expected.server_id)
  expect(shared.status===200&&shared.cache==='no-store'&&shared.body.data.plans.length===2,'恢复后只列该台两条未结束，结束记录不复活')
  await head.navigate('/servers/'+expected.server_id)
  await until(()=>head.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))
  expect(await head.evaluate("!!document.querySelector('a[href=\"/management\"]')"),'新head Vue导航正常')
  await old.navigate('/servers/'+expected.server_id)
  await until(()=>old.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))
  expect(!await old.evaluate("!!document.querySelector('a[href=\"/management\"]')"),'旧主管理员Vue不显示管理入口')
  const deep=await head.call('Runtime.evaluate',{expression:"location.pathname",returnByValue:true})
  expect(deep.result.value==='/servers/'+expected.server_id,'深链接真实加载')
  await head.screenshot('latest-head-server')
  await writeFile(path.join(output,'result.json'),JSON.stringify({passed:true,browser:await head.call('Browser.getVersion'),
    latest_head_account_id:expected.head_account_id,latest_head_version:expected.head_version,
    original_head_role:'member',shared_open_count:2,head_api_status:200,original_head_api_status:403,
    deep_link:true,real_browser_operations:true,independent_review:false,human_acceptance:null},null,2)+'\n')
}catch(error){await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message},null,2)+'\n');throw error}
finally{for(const b of browsers.reverse())await b.close()}
