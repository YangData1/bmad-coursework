// 独立评审补充：保留撤销探针，将重申、拒绝、补正改为真实表单和键盘路径。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const [base, output, workspace, python] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.REVIEW_TEST_PASSWORD || !python ||
    !path.resolve(workspace).startsWith(path.join(process.cwd(), '.analysis', 'review-isolated-'))) throw new Error('仅允许本次虚构隔离副本')
const helper = 'const revocationPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n' +
  (await readFile('scripts/verify_auth_edge.mjs', 'utf8')).split(/let a,b\r?\n/)[0]
    .replaceAll('edge-auth-', 'edge-review16-ui-').replace("text:'FictionalAuth_甲'", 'text:revocationPassword')
let probe = await readFile('scripts/revocation-edge-probe.mjs', 'utf8')
function replaceOnce(before, after) {
  if (probe.split(before).length !== 2) throw new Error('独立探针基线不匹配')
  probe = probe.replace(before, after)
}
replaceOnce("const reapply=await post(b,'/api/me/membership-application',{platform_account:'ReviewPlatform_A',research_group:'真实重申草稿',expected_version:2});expect(reapply.status===200,'原账号重申失败')", `
await until(()=>b.evaluate("!!document.getElementById('research_group')&&!document.querySelector('fieldset').disabled"))
  await b.fill('platform_account','ReviewPlatform_A');await b.fill('research_group','真实重申草稿')
  await click(b,'提交原账号重新申请')
  await until(()=>b.evaluate("document.querySelector('.status-tag')?.textContent==='待审核'"))
  expect(await b.evaluate("document.body.innerText.includes('成员资格已撤销')&&!document.getElementById('research_group')"),'真实表单重申未保持无资格pending')
  await b.screenshot('ui-reapply-pending')`)
replaceOnce("expect((await post(a,'/api/management/members/applications/2/review',{decision:'rejected',reason:'虚构重申需补正',expected_version:3})).status===200,'真实拒绝失败')", `
await click(a,'核对最新列表及所选申请')
  await until(()=>a.evaluate("!![...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')==='核对申请：Review_甲')"))
  await a.evaluate("[...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')==='核对申请：Review_甲').focus()")
  await a.key('Enter','Enter',13);await until(()=>a.evaluate("!!document.getElementById('decision')"))
  await a.evaluate("document.getElementById('decision').focus()");await a.key('End','End',35)
  await until(()=>a.evaluate("!!document.getElementById('reason')"))
  await a.fill('reason','虚构重申需补正');await click(a,'保存审核结果')
  await until(()=>a.evaluate("document.getElementById('review-feedback').innerText.includes('审核已保存：未通过')"))
  await a.screenshot('ui-real-rejection')`)
replaceOnce("expect((await post(b,'/api/me/membership-application',{platform_account:'ReviewPlatform_A',research_group:'真实补正后课题组',expected_version:4})).status===200,'真实补正失败')", `
await until(()=>b.evaluate("!!document.getElementById('research_group')&&!document.querySelector('fieldset').disabled"))
  await b.fill('research_group','真实补正后课题组');await click(b,'提交原账号重新申请')
  await until(()=>b.evaluate("document.querySelector('.status-tag')?.textContent==='待审核'"))
  expect(await b.evaluate("document.querySelector('[data-application=group]').textContent==='真实补正后课题组'&&!document.querySelector('[data-application=reason]')"),'补正表单未保存或沿用旧原因')
  await denied(b,'ui_corrected_pending');await b.screenshot('ui-corrected-pending')`)
replaceOnce("const positive=await b.evaluate", "await b.screenshot('ui-reapproved-shared');checks.push('独立补充：P04键盘重申→P10表单真实拒绝→P04键盘补正→P10表单再获批→P08恢复共享');const positive=await b.evaluate")
const generated = path.resolve('.analysis', `review16-ui-probe-${Date.now()}.mjs`)
await writeFile(generated, helper + '\n' + probe, 'utf8')
await import(pathToFileURL(generated).href)
