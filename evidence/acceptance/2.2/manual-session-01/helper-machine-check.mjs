// 辅助闸门机器自检，独立虚构库；不记为A人工操作。
import { readFile, writeFile } from 'node:fs/promises'
import { execFileSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect } from '../../../../scripts/usage_registration_edge_helpers.mjs'

const [base, workspace, output, python] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-manual-gate-check-'))) throw Error('不是独立辅助检查虚构库')
const gates = await readFile(new URL('./manual-gates.js', import.meta.url), 'utf8')
const targets = JSON.parse(await readFile(path.join(workspace, 'usage-targets.json'), 'utf8'))
const browser = await open(base, output)
const observations = []
try {
  await browser.login('Review_甲', process.env.USAGE_TEST_PASSWORD)
  await browser.navigate(`/servers/${targets[0].id}`)
  await until(() => browser.evaluate('!!document.querySelector("input[value=unknown]")'))
  await browser.evaluate('document.querySelector("input[value=unknown]").click()')
  await browser.clickText('保存本人使用登记')
  await until(() => browser.evaluate('!!document.querySelector(".saved-registration")'))
  const first = (await browser.api(`/api/servers/${targets[0].id}`)).body.data.registration
  await browser.evaluate(gates)
  await browser.evaluate('window.usageManualGate.armOverlap()')
  await browser.clickText('核对已保存结果')
  await until(() => browser.evaluate('window.usageManualGate.status().phase === "newer-context-ready"'))
  observations.push(await browser.evaluate('window.usageManualGate.status()'))
  expect(await browser.evaluate('!document.querySelector(".saved-registration")'), '核实期间未清除旧登记')
  await browser.screenshot('overlap-held')
  // 直接操作辅助释放按钮；真实人工路径也使用同一按钮。
  await browser.evaluate('document.querySelector("#usage-manual-gate button").click()')
  await until(() => browser.evaluate('window.usageManualGate.status().phase === "retry-visible"'))
  await browser.screenshot('retry-visible')
  await browser.clickText('重试核对已保存结果')
  await until(() => browser.evaluate('!!document.querySelector(".saved-registration")'))
  expect((await browser.api(`/api/servers/${targets[0].id}`)).body.data.registration.id === first.id, '原ID未保持')
  expect(await browser.evaluate('window.usageManualGate.status().registrationPosts === 0'), '登记POST应为0')
  observations.push(await browser.evaluate('window.usageManualGate.status()'))
  await browser.evaluate('window.usageManualGate.armNotice()')
  execFileSync(python, [path.resolve('scripts/verify_usage_registration_runtime.py'), '--reset-member', '--workspace', workspace], { windowsHide: true, stdio: 'pipe' })
  await browser.evaluate('window.dispatchEvent(new Event("focus"))')
  await until(() => browser.evaluate('!!document.querySelector("dialog[open]")'))
  await browser.clickText('使用当前密码登录')
  await until(() => browser.evaluate('window.usageManualGate.status().phase === "notice-held"'))
  expect(await browser.evaluate('!!document.querySelector("fieldset")?.disabled && window.usageManualGate.status().loginPosts === 0'), '确认中不应新登录')
  observations.push(await browser.evaluate('window.usageManualGate.status()'))
  await browser.screenshot('notice-held')
  // Ctrl+Alt+R在原生modal打开时也应可释放。
  await browser.key('r', 'KeyR', 82, 3)
  await until(() => browser.evaluate('window.usageManualGate.status().phase === "notice-ready"'))
  observations.push(await browser.evaluate('window.usageManualGate.status()'))
  await browser.screenshot('notice-ready')
  await browser.fill('identifier', 'Review_甲'); await browser.key('Tab', 'Tab', 9)
  expect(await browser.evaluate('document.activeElement.id === "password"'), 'Tab未到密码')
  await browser.call('Input.insertText', { text: '虚构重置Usage_22' }); await browser.key('Tab', 'Tab', 9)
  expect(await browser.evaluate('document.activeElement.type === "submit"'), 'Tab未到提交')
  await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate('location.pathname === "/account"'))
  await browser.evaluate(`document.querySelector('a[href="/servers"]').click()`)
  await until(() => browser.evaluate(`!!document.querySelector('a[href="/servers/${targets[0].id}"]')`))
  await browser.evaluate(`document.querySelector('a[href="/servers/${targets[0].id}"]').click()`)
  await until(() => browser.evaluate('!!document.querySelector(".saved-registration")'))
  expect((await browser.api(`/api/servers/${targets[0].id}`)).body.data.registration.id === first.id, '新密码未读回原ID')
  observations.push(await browser.evaluate('window.usageManualGate.status()'))
  await writeFile(path.join(output, 'result.json'), JSON.stringify({ passed: true, evidenceType: 'helper machine check only; not user manual acceptance', observations }, null, 2))
  console.log('独立辅助闸门机器检查通过：真实核实重叠、手动释放/重试原ID、无登记POST、真实Mock重置及modal快捷键释放、原键盘Tab和新密码回原ID。')
} catch (error) {
  await browser.screenshot('failure')
  await writeFile(path.join(output, 'failure.json'), JSON.stringify({ error: error.message, observations }, null, 2))
  throw error
} finally { await browser.close() }
