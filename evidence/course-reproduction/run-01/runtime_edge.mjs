// 本轮入口冒烟：真实稳定Edge；只登录及读取虚构数据，不重复故事验收。
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect } from '../../../scripts/usage_registration_edge_helpers.mjs'
const [base, runtime, output] = process.argv.slice(2)
await mkdir(output, { recursive: false })
const credentials = JSON.parse(await readFile(path.join(runtime, 'instance/fictional-credentials.json'), 'utf8'))
expect(credentials.fictional_only, '必须是虚构账号')
const summary = JSON.parse(await readFile(path.join(runtime, 'preparation-summary.json'), 'utf8'))
const results = []; const browsers = []
try {
  for (const account of credentials.accounts) {
    const b = await open(base, path.join(output, account.login_name)); browsers.push(b)
    await b.login(account.login_name, credentials.password)
    const context = await b.api('/api/auth/context')
    expect(context.status === 200 && context.body.data.account.role === account.role, '角色与准备结果不符')
    let check
    if (account.login_name === 'Demo_Pending') {
      await b.navigate('/membership')
      await until(() => b.evaluate("document.querySelector('main').innerText.includes('待审核')"))
      check = await b.api('/api/servers')
      expect(check.status === 403, '待审账号不应读取共享内容')
    } else {
      await b.navigate('/servers/' + summary.servers[0].id)
      await until(() => b.evaluate("document.querySelector('main').innerText.includes('虚构演示服务器甲') && document.querySelectorAll('[data-registration-id]').length===2"))
      check = await b.api('/api/servers/' + summary.servers[0].id)
      expect(check.status === 200 && check.body.data.plans.length === 2, '共享读取失败或计划数量不符')
    }
    await b.screenshot('current')
    results.push({ login_name: account.login_name, role: context.body.data.account.role,
      membership_status: context.body.data.account.membership_status, passed: true,
      shared_status: check.status, browser: (await b.call('Browser.getVersion')).product })
  }
  await writeFile(path.join(output, 'results.json'), JSON.stringify({ passed: true, checks: results,
    scope: '真实Edge登录/角色/两条共享计划及待审拒绝；未重新验收故事', real_mail_attempts: 0,
    independent_review: null, human_acceptance: null }, null, 2))
  process.stdout.write('真实Edge四账号/共享计划/待审边界通过\n')
} finally {
  for (const b of browsers) await b.close()
}
