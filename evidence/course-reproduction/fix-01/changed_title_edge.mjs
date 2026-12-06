// RCD-01：在本轮故障注入源码重建后的虚构目录验证实际可见新标题。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, expect, until } from '../../../scripts/usage_registration_edge_helpers.mjs'
const [base, runtime, output] = process.argv.slice(2)
const value = JSON.parse(await readFile(path.join(runtime, 'instance/fictional-credentials.json'), 'utf8'))
expect(value.fictional_only === true, '只可使用虚构目录')
const b = await open(base, output)
try {
  await b.navigate('/login')
  await until(() => b.evaluate("document.querySelector('h1')?.textContent==='修复回归新版登录页'"))
  await b.screenshot('rebuilt-login-title')
  await b.login('Demo_Member', value.password)
  const shared = await b.api('/api/servers/1')
  expect(shared.status === 200 && shared.body.data.plans.length === 2, '重建后共享计划不符')
  await writeFile(path.join(output, 'results.json'), JSON.stringify({ issue: 'RCD-01', passed: true,
    visible_rebuilt_heading: '修复回归新版登录页', fictional_member_login: true, shared_plans: 2,
    browser: (await b.call('Browser.getVersion')).product, independent_review: null }, null, 2))
} finally { await b.close() }
