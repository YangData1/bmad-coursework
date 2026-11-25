// 评审专用；仅新生成的虚构副本/MockSMTP及新Edge配置，不读取个人材料。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const source = await readFile('scripts/verify_auth_edge.mjs', 'utf8')
const helper = 'const originalPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;const newPassword=globalThis.process.env.PASSWORD_RESET_TEST_NEW_PASSWORD;\n' + source.split(/let a,b\r?\n/)[0]
  .replaceAll('edge-auth-', 'edge-review19-public-').replace("text:'FictionalAuth_甲'", 'text:originalPassword')
const probe = `
const workspace = globalThis.process.argv[4]
let old, resetter
try {
  old = await open(); resetter = await open()
  const version = await old.call('Browser.getVersion')
  await old.login('Review_甲')
  await resetter.call('Page.navigate', {url: base+'/password-reset'})
  await until(()=>resetter.evaluate("!!document.getElementById('reset-email')"))
  await resetter.fill('reset-email', 'review-fictional-1@example.org')
  await resetter.key('Tab','Tab',9); await resetter.key('Enter','Enter',13)
  await until(()=>resetter.evaluate("!!document.getElementById('reset-code')&&!document.querySelector('fieldset').disabled"))
  const inbox=JSON.parse(await readFile(path.join(workspace,'private-password-reset-inbox.json'),'utf8'))
  await resetter.fill('reset-code', inbox.findLast(x=>x.recipient==='review-fictional-1@example.org').code)
  await resetter.key('Tab','Tab',9); await resetter.key('Enter','Enter',13)
  await until(()=>resetter.evaluate("!!document.getElementById('reset-password')&&!document.querySelector('fieldset').disabled"))
  await resetter.fill('reset-password',newPassword)
  await resetter.key('Tab','Tab',9); await resetter.key('Enter','Enter',13)
  await resetter.readyLogin()
  await old.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>old.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  await old.evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='关闭提醒').click()")
  await until(()=>old.evaluate("!document.querySelector('dialog')?.open"))
  await old.evaluate("document.querySelector('a[href=\\\"/password-reset\\\"]').click()")
  await pause(800)
  const clicked=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email'),modal:!!document.querySelector('dialog')?.open,text:document.querySelector('main').innerText})")
  await old.screenshot('old-cookie-recovery-click')
  await old.fill('reset-email','review-fictional-1@example.org')
  await old.evaluate("window.dispatchEvent(new Event('focus'))")
  await pause(800)
  const focused=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email'),modal:!!document.querySelector('dialog')?.open,text:document.querySelector('main').innerText})")
  await old.screenshot('old-cookie-recovery-focus')
  await old.call('Page.navigate',{url:base+'/password-reset'})
  await pause(800)
  const direct=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email'),modal:!!document.querySelector('dialog')?.open,text:document.querySelector('main').innerText})")
  await old.screenshot('old-cookie-recovery-direct')
  const api=await old.evaluate("fetch('/api/auth/context').then(async r=>({status:r.status,code:(await r.json()).code}))")
  // 同一浏览器只清理当前Cookie后恢复找回，定位为旧Cookie/页面路由互动。
  await old.evaluate("(async()=>{const t=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;await fetch('/api/auth/logout',{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':t},body:'{}'})})()")
  await old.call('Page.navigate',{url:base+'/password-reset'})
  await until(()=>old.evaluate("!!document.getElementById('reset-email')"))
  const cleared=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email')})")
  const result={version,expected:'失效旧Cookie不应阻止公共P03，关闭提醒后可重新办理邮箱找回',clicked,focused,direct,api,after_explicit_logout:cleared,real_mail_attempts:0,human_acceptance:null}
  await writeFile(path.join(output,'results.json'),JSON.stringify(result,null,2)+'\\n')
  console.log(JSON.stringify({clicked:{path:clicked.path,reset_form:clicked.reset_form,modal:clicked.modal},focused:{path:focused.path,reset_form:focused.reset_form,modal:focused.modal},direct:{path:direct.path,reset_form:direct.reset_form,modal:direct.modal},api,after_explicit_logout:cleared},null,2))
  expect(clicked.reset_form&&focused.reset_form&&direct.reset_form,'公共P03在切回或重新打开时被失效旧Cookie重置提醒阻断')
} finally {if(old)await old.close();if(resetter)await resetter.close()}
`
const generated = path.resolve('.analysis', `review19-public-recovery-${Date.now()}.mjs`)
await writeFile(generated, helper+'\n'+probe, 'utf8')
await import(pathToFileURL(generated).href)
