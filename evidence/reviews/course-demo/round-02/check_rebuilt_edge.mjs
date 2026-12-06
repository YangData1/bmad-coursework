// Independent visible-page check, with a fresh temporary Edge profile under the new source cwd.
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect } from '../../../../scripts/usage_registration_edge_helpers.mjs'

const [base, runtime, output] = process.argv.slice(2)
const credentials = JSON.parse(await readFile(path.join(runtime, 'instance/fictional-credentials.json'), 'utf8'))
expect(credentials.fictional_only === true, 'Only newly created fictional credentials are allowed')
const browser = await open(base, output)
try {
  await browser.navigate('/login')
  const expected = '独立复验新版登录页'
  await until(() => browser.evaluate(`document.querySelector('h1')?.textContent===${JSON.stringify(expected)}`))
  await browser.screenshot('rebuilt-title')
  await browser.login('Demo_Member', credentials.password)
  const context = await browser.api('/api/auth/context')
  const shared = await browser.api('/api/servers/1')
  expect(context.status === 200 && context.body.data.account.role === 'member', 'Member login failed')
  expect(shared.status === 200 && shared.body.data.plans.length === 2, 'Two shared plans expected')
  await writeFile(path.join(output, 'results.json'), JSON.stringify({
    issue: 'RCD-01', independent_recheck: true, visible_heading: expected,
    member_login: true, shared_plans: 2, browser: (await browser.call('Browser.getVersion')).product,
    human_acceptance: null, password_or_cookie_saved: false,
  }, null, 2) + '\n')
} finally {
  await browser.close()
}
