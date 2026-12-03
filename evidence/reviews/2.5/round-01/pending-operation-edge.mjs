import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base, output, workspace] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.UPDATE_TEST_PASSWORD) throw new Error('Only fictional isolated workspace')
const targets = JSON.parse(await readFile(path.join(workspace, 'update-targets.json'), 'utf8'))
const browsers = [], checks = []
async function ready(b) { await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')")) }
try {
  const owner = await open(base, path.join(output, 'owner')), second = await open(base, path.join(output, 'second')); browsers.push(owner, second)
  const version = await owner.call('Browser.getVersion')
  await owner.login('Review_甲', process.env.UPDATE_TEST_PASSWORD); await second.login('Review_甲', process.env.UPDATE_TEST_PASSWORD)
  const records = []
  for (const t of targets.slice(0, 2)) records.push((await second.api(`/api/servers/${t.id}/registrations`, { estimate_kind: 'unknown', expected_end_at: null })).body.data.registration)
  for (const phase of ['PATCH', 'GET']) for (const targetCase of ['existing', 'empty']) {
    const rid = records[0].id, target = targets[targetCase === 'existing' ? 1 : 2].id
    await owner.navigate(`/servers/${targets[0].id}`); await ready(owner)
    await owner.evaluate(`window.originalFetchReview=window.fetch;window.heldReview=false;window.sentReview=0;window.releasedReview=false;
      window.fetch=async(...args)=>{const r=await window.originalFetchReview(...args);
      const patch=String(args[0])==='/api/registrations/${rid}'&&args[1]?.method==='PATCH';
      const get=String(args[0])==='/api/registrations/${rid}'&&(!args[1]?.method||args[1].method==='GET');
      if(patch){window.sentReview++;${phase === 'GET' ? "throw new TypeError('Fictional lost response')" : ''}}
      if(${phase === 'PATCH' ? 'patch' : 'get'}){window.heldReview=true;await new Promise(resolve=>window.releaseReview=resolve);window.releasedReview=true}return r}`)
    await owner.clickText('保存本人计划更新')
    if (phase === 'GET') {
      await until(() => owner.evaluate("document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或保存本人计划')"))
      await owner.clickText('按原登记编号核对更新结果')
    }
    await until(() => owner.evaluate('window.heldReview'))
    const before = (await second.api(`/api/servers/${target}`)).body.data.registration
    await owner.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push('/servers/${target}')`)
    await until(() => owner.evaluate(`location.pathname==='/servers/${target}'`)); await ready(owner); await pause(1000)
    const observed = await owner.evaluate(`({target:location.pathname,old_request_still_pending:window.heldReview&&!window.releasedReview,
      busy_notice:document.body.innerText.includes('正在核对或保存本人计划'),
      update_form_present:!!document.getElementById('save-update'),
      end_disabled:document.getElementById('ask-end')?.disabled,
      create_disabled:[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='保存本人使用登记')?.disabled,
      retry_disabled:[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='核对已保存结果')?.disabled,
      original_result_button_present:[...document.querySelectorAll('button')].some(b=>b.textContent==='按原登记编号核对更新结果'),patch_count:window.sentReview})`)
    expect(observed.old_request_still_pending && observed.busy_notice && observed.retry_disabled, 'Old pending request blocks new target')
    expect(targetCase === 'existing' ? observed.end_disabled && !observed.update_form_present : observed.create_disabled, 'Current target operation blocked')
    await owner.screenshot(`pending-${phase}-${targetCase}`)
    await owner.evaluate('window.fetch=window.originalFetchReview;window.releaseReview()')
    await until(() => owner.evaluate("!document.body.innerText.includes('正在核对或保存本人计划')"))
    await until(() => owner.evaluate(targetCase === 'existing' ? "!!document.getElementById('save-update') && !document.getElementById('save-update').disabled && !document.getElementById('ask-end').disabled" : "[...document.querySelectorAll('button')].some(b=>b.textContent.trim()==='保存本人使用登记'&&!b.disabled)"))
    const after = (await second.api(`/api/servers/${target}`)).body.data.registration
    expect(JSON.stringify(before) === JSON.stringify(after), 'Current target row unchanged')
    checks.push({ phase, targetCase, observed, current_row_before: before, current_row_after: after, recovered_after_old_response: true, defect_reproduced: true })
  }
  await writeFile(path.join(output, 'result.json'), JSON.stringify({ defect_reproduced: true, version, checks, human_acceptance: null, real_mail_attempts: 0, autodl_operations: 0 }, null, 2) + '\n')
} finally { for (const b of browsers.reverse()) await b.close() }
