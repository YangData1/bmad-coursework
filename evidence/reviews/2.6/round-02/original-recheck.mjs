import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base, output, workspace] = process.argv.slice(2)
const credentials = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const browser = await open(base, output)
try {
  await browser.login('Review_主管', credentials.password)
  await browser.navigate('/management/servers')
  await until(() => browser.evaluate("!!document.querySelector('[data-correct-server=\"1\"]')"))
  async function select(id) {
    await browser.evaluate(`document.querySelector('[data-correct-server="${id}"]').focus()`)
    await browser.key('Enter', 'Enter', 13)
    await until(() => browser.evaluate(`document.body.innerText.includes('当前原服务器 ID：${id}') && !!document.getElementById('correction-name') && !document.getElementById('correction-name').closest('fieldset').disabled`))
  }
  await select(1)
  await browser.evaluate(`window.reviewRaw=window.fetch;window.fetch=async(...args)=>{
    const r=await window.reviewRaw(...args);
    if(String(args[0])==='/api/management/servers/1'&&args[1]?.method==='PATCH'){
      window.reviewOldSent=true;await new Promise(resolve=>window.reviewReleaseOld=resolve);
    }return r}`)
  await browser.fill('correction-name', '评审旧S保存')
  await browser.clickText('保存原服务器修正')
  await until(() => browser.evaluate('window.reviewOldSent && !!window.reviewReleaseOld'))
  await select(2)
  await browser.fill('correction-name', 'T正在编辑的普通草稿')
  const before = await browser.evaluate("({active:document.activeElement.id,draft:document.getElementById('correction-name').value,disabled:document.getElementById('correction-name').closest('fieldset').disabled,target:document.body.innerText.match(/当前原服务器 ID：\\d+/)?.[0]})")
  expect(before.active === 'correction-name' && !before.disabled, 'T must still be editable and focused')
  await browser.evaluate('window.reviewReleaseOld()')
  await pause(300)
  const after = await browser.evaluate("({active:document.activeElement.id,draft:document.getElementById('correction-name').value,disabled:document.getElementById('correction-name').closest('fieldset').disabled,target:document.body.innerText.match(/当前原服务器 ID：\\d+/)?.[0]})")
  expect(after.draft === before.draft && after.target === before.target && !after.disabled, 'Model must keep T values and editability')
  expect(after.active === before.active && after.active === 'correction-name', 'Old S completion must leave T input focused')
  await browser.call('Input.insertText', {text:'键盘继续'})
  expect(await browser.evaluate("document.getElementById('correction-name').value.endsWith('键盘继续')"), 'Keyboard must still type into T')
  await browser.screenshot('focus-stolen-from-editable-T')
  await writeFile(path.join(output, 'result.json'), JSON.stringify({reproduced:false,passed:true,keyboard_continues:true,before,after,version:await browser.call('Browser.getVersion')}, null, 2)+'\n')
} finally { await browser.close() }
