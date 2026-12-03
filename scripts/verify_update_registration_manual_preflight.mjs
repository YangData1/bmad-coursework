// 本人验收前的机器预检；仅2.5新虚构副本，登录/只读，不填写本人验收。
import path from 'node:path'
import {readFile,writeFile} from 'node:fs/promises'
import {open,expect,until} from './usage_registration_edge_helpers.mjs'
const [output]=process.argv.slice(2)
const location=JSON.parse(await readFile('.analysis/update-registration-manual-location.json','utf8'))
const workspace=path.resolve(location.workspace)
if(!workspace.startsWith(path.resolve('.analysis/review-isolated-update-manual-')))throw new Error('仅允许本故事虚构副本')
const privateLogin=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const browsers=[],checks=[]
try{
 for(const [label,name,role] of [['owner','Review_甲','member'],['viewer','Review_长资料','member'],['head','Review_主管','head']]){
  const b=await open('http://127.0.0.1:8025',path.join(output,label));browsers.push(b)
  await b.login(name,privateLogin.password)
  const context=(await b.api('/api/auth/context')).body.data
  expect(context.account.role===role && context.permissions.shared,'虚构账号当前角色/资格')
  await b.navigate('/servers');await until(()=>b.evaluate("document.querySelector('h1').textContent==='服务器列表' && !!document.querySelector('a[href=\"/servers/1\"]')"))
  await b.navigate('/servers/1');await until(()=>b.evaluate("!!document.querySelector('.shared-plans')"))
  expect(await b.evaluate("!document.querySelector('.saved-registration') && !!document.getElementById('expected_end_at') && document.querySelector('.shared-plans').innerText.includes('暂无未结束登记')"),'新虚构副本初始可用')
  checks.push({label,role,passed:true,version:await b.call('Browser.getVersion')})
 }
 await writeFile(path.join(output,'result.json'),JSON.stringify({passed:true,checks,human_acceptance:null,human_checks:[],real_mail_attempts:0,autodl_operations:0},null,2)+'\n')
}finally{for(const b of browsers.reverse())await b.close()}
