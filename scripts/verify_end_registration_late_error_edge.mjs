// R24-01：真实路由复用/历史往返/卸载，POST和原IDGET晚失败，不读取个人数据。
import path from 'node:path'
import { readFile, writeFile } from 'node:fs/promises'
import { open, until, expect } from './usage_registration_edge_helpers.mjs'
const [base, output, workspace] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.END_TEST_PASSWORD) throw new Error('只允许虚构隔离副本')
const targets = JSON.parse(await readFile(path.join(workspace, 'end-targets.json'), 'utf8'))
const sid = targets[0].id, tid = targets[1].id
const browsers = [], checks = []
const save = value => writeFile(path.join(output, 'result.json'), JSON.stringify(value, null, 2)+'\n')
let version
async function ready(b) {
  await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))
}
async function push(b, route) {
  await b.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push(${JSON.stringify(route)})`)
  await until(() => b.evaluate(`location.pathname===${JSON.stringify(route)}`))
  if (route.startsWith('/servers/')) await ready(b)
}
async function ask(b) {
  await until(() => b.evaluate("!!document.getElementById('ask-end') && !document.getElementById('ask-end').disabled"))
  await b.clickText('结束本人登记')
  await until(() => b.evaluate("!!document.querySelector('dialog[open]') && !!document.getElementById('confirm-end')"))
}
async function pageState(b) {
  return b.evaluate(`({route:location.pathname,has_unknown:document.body.innerText.includes('暂未确认提交结果'),
    end_disabled:document.getElementById('ask-end')?.disabled ?? null,
    create_disabled:document.querySelector('button[type=submit]')?.disabled ?? null,
    check_buttons:[...document.querySelectorAll('button')].filter(b=>b.textContent==='按原登记编号核对结束结果').length,
    posts:window.repairPosts,reads:window.repairReads})`)
}
try {
  const owner=await open(base,path.join(output,'owner')), second=await open(base,path.join(output,'second'))
  browsers.push(owner,second); version=await owner.call('Browser.getVersion')
  await owner.login('Review_甲',process.env.END_TEST_PASSWORD); await second.login('Review_甲',process.env.END_TEST_PASSWORD)
  for (const phase of ['POST','GET']) {
    for (const navigation of ['params','history','unmount','stay','current']) {
      for (const withNew of [true,false]) {
        // 当前上下文的两项正向对照只需有新N；无新条的未知另由既有模型/两模式流程覆盖。
        if (navigation==='current' && !withNew) continue
        const created=await second.api(`/api/servers/${sid}/registrations`,{estimate_kind:'unknown',expected_end_at:null})
        expect(created.status===201,'真实创建原R')
        const rid=created.body.data.registration.id
        await owner.navigate(`/servers/${sid}`);await ready(owner)
        await owner.evaluate(`window.repairOriginalFetch=window.fetch;window.repairPosts=0;window.repairReads=0;window.repairHeld=false;
          window.repairFinished=false;window.repairStarted=false;
          window.fetch=async(...args)=>{const response=await window.repairOriginalFetch(...args);
            const end=String(args[0])==='/api/registrations/${rid}/end'&&args[1]?.method==='POST';
            const check=String(args[0])==='/api/registrations/${rid}'&&!args[1]?.method?.includes('POST');
            if(end){window.repairPosts++;window.repairStarted=true;
              ${phase==='GET' ? "throw new TypeError('虚构首次响应丢失')" : ''}}
            if(${phase==='POST' ? 'end' : 'check'}){
              ${phase==='GET' ? 'window.repairReads++;' : ''}
              window.repairHeld=true;
              try{await new Promise((_resolve,reject)=>window.rejectRepair=()=>reject(new TypeError('虚构晚到失败')))}
              finally{window.repairFinished=true}
            }return response}`)
        await ask(owner);await owner.clickText('确认结束本人登记')
        if (phase==='GET') {
          await until(() => owner.evaluate("document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或处理原登记')"))
          expect((await pageState(owner)).check_buttons===1,'当前未知必须有原ID入口')
          await owner.clickText('按原登记编号核对结束结果')
        }
        await until(() => owner.evaluate('window.repairHeld'))
        const original=(await second.api(`/api/registrations/${rid}`)).body.data.registration
        expect(original.end_kind==='self','原R已真实提交self')
        let next=null
        if (withNew) {
          const result=await second.api(`/api/servers/${sid}/registrations`,{estimate_kind:'unknown',expected_end_at:null})
          expect(result.status===201,'独立本人会话真实新建N');next=result.body.data.registration
        }
        if (navigation!=='current') {
          await push(owner,navigation==='unmount'?'/servers':`/servers/${tid}`)
          if (navigation==='history') {
            await owner.evaluate("document.getElementById('app').__vue_app__.config.globalProperties.$router.back()")
            await until(()=>owner.evaluate(`location.pathname==='/servers/${sid}'`));await ready(owner)
          } else if (navigation!=='stay') await push(owner,`/servers/${sid}`)
        }
        await owner.evaluate('window.fetch=window.repairOriginalFetch;window.rejectRepair()')
        await until(()=>owner.evaluate("window.repairFinished && !document.body.innerText.includes('正在核对或处理原登记')"))
        if(navigation==='current') {
          await ready(owner)
          await until(async()=>{const p=await pageState(owner);return p.has_unknown && p.check_buttons===1},'当前晚失败应可核对原ID')
          const unknown=await pageState(owner)
          expect(unknown.has_unknown && unknown.check_buttons===1,'当前晚失败保留原ID核对')
          await owner.clickText('按原登记编号核对结束结果')
          await until(()=>owner.evaluate("document.body.innerText.includes('原记录保留') && !!document.querySelector('.shared-plans')"))
          expect(await owner.evaluate(`document.getElementById('end-feedback').innerText.includes('原登记 ${rid} ')`),'核对原R而非N')
        } else {
          const stale=await pageState(owner)
          expect(!stale.has_unknown && stale.check_buttons===0,'废弃异常不得回填孤立未知/原上下文')
          if(navigation==='stay') await push(owner,`/servers/${sid}`)
        }
        await ready(owner)
        // 普通刷新也不能带回旧错误；记录的是该次原R POST，后续新N只由本人明确确认。
        await owner.clickText('核对已保存结果');await ready(owner)
        const page=await pageState(owner)
        expect(!page.has_unknown && page.posts===1,'无自动重放/孤立未知')
        const rAfter=(await second.api(`/api/registrations/${rid}`)).body.data.registration
        expect(JSON.stringify(rAfter)===JSON.stringify(original),'原终态逐字段不变')
        if(next) {
          const nAfter=(await second.api(`/api/registrations/${next.id}`)).body.data.registration
          expect(JSON.stringify(nAfter)===JSON.stringify(next),'旧R晚失败不改新N')
          expect(page.end_disabled===false,'新N结束操作不永久阻塞')
        } else {
          expect(page.create_disabled===false,'无N时创建操作不永久阻塞')
          // 走真实已交付页面创建新N，而非绕开页面禁用来冒充恢复。
          await owner.evaluate("document.querySelector('input[value=unknown]').click()")
          await owner.clickText('保存本人使用登记')
          await until(()=>owner.evaluate("!!document.getElementById('ask-end') && !document.getElementById('ask-end').disabled"))
          next=(await second.api(`/api/servers/${sid}`)).body.data.registration
        }
        expect(next.id!==rid,'新条必须不同ID')
        await ask(owner)
        expect(await owner.evaluate(`document.querySelector('dialog[open]').innerText.includes('原登记编号：${next.id}')`),'新确认必须指向N')
        await owner.clickText('取消')
        expect((await second.api(`/api/registrations/${next.id}`)).body.data.registration.ended_at===null,'取消不结束N')
        await ask(owner);await owner.clickText('确认结束本人登记')
        await until(()=>owner.evaluate(`document.getElementById('end-feedback')?.innerText.includes('原登记 ${next.id} 已本人结束')`))
        const final=(await second.api(`/api/registrations/${next.id}`)).body.data.registration
        expect(final.end_kind==='self','恢复后N能正常结束')
        expect((await pageState(owner)).posts===1,'原R未自动重放')
        checks.push({phase,navigation,withNew,rid,nid:next.id,page,original,new_before:next,new_after:final,passed:true})
        await owner.screenshot(`${phase}-${navigation}-${withNew?'new':'empty'}`)
      }
    }
  }
  await save({passed:true,version,checks,real_mail_attempts:0,autodl_operations:0,human_acceptance:null,review_issue_closed:false})
} catch(error) {
  await save({passed:false,version,error:error.message,checks,human_acceptance:null,review_issue_closed:false})
  for(const b of browsers)try{await b.screenshot('failure')}catch{}
  throw error
} finally {for(const b of browsers.reverse())await b.close()}
