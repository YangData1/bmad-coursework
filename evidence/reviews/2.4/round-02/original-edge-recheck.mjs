import path from 'node:path'
import { readFile,writeFile } from 'node:fs/promises'
import { open,until,expect } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
const targets=JSON.parse(await readFile(path.join(workspace,'end-targets.json'),'utf8'))
const browsers=[]
try {
  const owner=await open(base,path.join(output,'owner')); browsers.push(owner)
  const second=await open(base,path.join(output,'second')); browsers.push(second)
  const version=await owner.call('Browser.getVersion')
  await owner.login('Review_甲',process.env.END_TEST_PASSWORD)
  await second.login('Review_甲',process.env.END_TEST_PASSWORD)
  const original=await owner.api(`/api/servers/${targets[0].id}/registrations`,{estimate_kind:'unknown',expected_end_at:null})
  expect(original.status===201,'真实创建R')
  const rid=original.body.data.registration.id
  await owner.navigate(`/servers/${targets[0].id}`)
  await until(()=>owner.evaluate("!!document.getElementById('ask-end') && !document.getElementById('ask-end').disabled"))
  await owner.evaluate(`window.reviewPosts=0;window.reviewFetch=window.fetch;window.reviewHeld=false;
    window.fetch=async(...args)=>{const r=await window.reviewFetch(...args);
      if(String(args[0])==='/api/registrations/${rid}/end' && args[1]?.method==='POST'){
        window.reviewPosts++;window.reviewHeld=true;await new Promise((_a,b)=>window.reviewReject=()=>b(new TypeError('虚构晚到网络失败')))
      }return r}`)
  await owner.clickText('结束本人登记')
  await until(()=>owner.evaluate("!!document.querySelector('dialog[open]')"))
  await owner.clickText('确认结束本人登记')
  await until(()=>owner.evaluate('window.reviewHeld'))
  const created=await second.api(`/api/servers/${targets[0].id}/registrations`,{estimate_kind:'unknown',expected_end_at:null})
  expect(created.status===201,'真实结束R提交后另一本人会话新建N')
  const nid=created.body.data.registration.id
  await owner.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push('/servers/${targets[1].id}')`)
  await until(()=>owner.evaluate(`location.pathname==='/servers/${targets[1].id}' && !!document.querySelector('.shared-plans')`))
  await owner.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push('/servers/${targets[0].id}')`)
  await until(()=>owner.evaluate(`location.pathname==='/servers/${targets[0].id}' && !!document.getElementById('ask-end')`))
  await owner.evaluate('window.fetch=window.reviewFetch;window.reviewReject()')
  await until(()=>owner.evaluate("!document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或处理原登记')"))
  const page=await owner.evaluate(`({route:location.pathname,posts:window.reviewPosts,
    has_unknown:document.body.innerText.includes('暂未确认提交结果'),
    end_disabled:document.getElementById('ask-end').disabled,
    original_id_check_buttons:[...document.querySelectorAll('button')].filter(n=>n.innerText.includes('按原登记编号核对结束结果')).length,
    my_registration:document.getElementById('registration-feedback').parentElement.innerText})`)
  expect(!page.end_disabled && !page.has_unknown && page.original_id_check_buttons===0 && page.posts===1,'废弃错误不阻塞新N或回填未知')
  await owner.clickText('核对已保存结果')
  await until(()=>owner.evaluate("!!document.querySelector('.shared-plans')"))
  const persists=await owner.evaluate("document.getElementById('ask-end').disabled && document.body.innerText.includes('暂未确认提交结果')")
  expect(!persists,'普通读取保持恢复状态')
  const originalAfter=await second.api(`/api/registrations/${rid}`)
  const newAfter=await second.api(`/api/registrations/${nid}`)
  expect(originalAfter.body.data.registration.end_kind==='self' && newAfter.body.data.registration.ended_at===null,'后端R已结束/N仍未结束')
  await owner.screenshot('late-error-no-longer-blocks-new-registration')
  await writeFile(path.join(output,'result.json'),JSON.stringify({reproduced:false,repair_verified:true,version,rid,nid,page,persists_after_normal_reload:persists,
    original:originalAfter.body.data.registration,new_registration:newAfter.body.data.registration,
    real_mail_attempts:0,autodl_operations:0,human_acceptance:null},null,2)+'\n')
} finally {for(const b of browsers.reverse()) await b.close()}
