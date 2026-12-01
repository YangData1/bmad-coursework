import { open, until, expect, pause } from 'file:///D:/UserData/Documents/ChatGPT/%E8%BD%AF%E4%BB%B6%E5%B7%A5%E7%A8%8B%E9%A1%B9%E7%9B%AE/scripts/usage_registration_edge_helpers.mjs'
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
const [base, output, workspace] = process.argv.slice(2)
const targets = JSON.parse(await readFile(path.join(workspace, 'usage-targets.json'), 'utf8'))
const browser = await open(base, output)
try {
  await browser.login('Review_甲', process.env.USAGE_TEST_PASSWORD)
  await browser.navigate(`/servers/${targets[0].id}`)
  await until(() => browser.evaluate("!!document.getElementById('expected_end_at')"))
  // First context GET belongs to the P07 reload; hold its completed response.
  await browser.evaluate(`window.reviewOriginalFetch=window.fetch;window.reviewContextCount=0;
    window.fetch=async(...args)=>{const response=await window.reviewOriginalFetch(...args);
      if(args[0]==='/api/auth/context' && ++window.reviewContextCount===1){window.reviewHeld=true;await new Promise(resolve=>window.reviewRelease=resolve)}
      return response};
    [...document.querySelectorAll('button')].find(b=>b.textContent==='核对已保存结果').click()`)
  await until(() => browser.evaluate('window.reviewHeld===true'))
  await browser.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(() => browser.evaluate("window.reviewContextCount>=2 && document.body.innerText.includes('当前登录：')"))
  await browser.evaluate('window.reviewRelease()')
  await pause(1500)
  const outcome = await browser.evaluate(`({contextRequests:window.reviewContextCount,
    authenticated:document.body.innerText.includes('当前登录：'),
    loading:document.body.innerText.includes('正在读取服务器目标和本人登记'),
    hasForm:!!document.getElementById('expected_end_at'),
    hasRetry:[...document.querySelectorAll('button')].some(b=>/核对|重试/.test(b.textContent)),
    body:document.body.innerText})`)
  outcome.version = await browser.call('Browser.getVersion')
  expect(outcome.authenticated && outcome.loading && !outcome.hasForm && !outcome.hasRetry,
    'Expected P07 overlap defect did not reproduce')
  await browser.screenshot('identity-overlap-stuck')
  await browser.evaluate('window.fetch=window.reviewOriginalFetch')
  await browser.call('Page.reload')
  await until(() => browser.evaluate("!!document.getElementById('expected_end_at')"))
  outcome.reloadRecovers = true
  await writeFile(path.join(output, 'result.json'), JSON.stringify(outcome, null, 2) + '\n')
  console.log('Confirmed P07 context overlap leaves perpetual loading and no retry; full reload recovers.')
} finally { await browser.close() }
