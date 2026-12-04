// 仅预检A待验环境，读/取消不改业务；不记录为A人工结果。
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect } from './usage_registration_edge_helpers.mjs'
const output = path.resolve(process.argv[2])
const location = JSON.parse(await readFile('.analysis/server-enabling-manual-location.json', 'utf8'))
const workspace = path.resolve(location.workspace)
if (!workspace.startsWith(path.resolve('.analysis/review-isolated-'))) throw new Error('只允许本故事虚构副本')
const privateLogin = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
await mkdir(output, { recursive: true })
const browser = await open('http://127.0.0.1:8028', path.join(output, 'head'))
try {
  await browser.login('Review_主管', privateLogin.password)
  await browser.navigate('/management/servers')
  await until(() => browser.evaluate("document.querySelectorAll('[data-enable-server]').length===4 && !document.documentElement.classList.contains('identity-unverified')"))
  const r = await browser.api('/api/management/servers')
  expect(r.status === 200 && r.body.data.servers.length === 4 && r.body.data.servers[0].enabled && r.body.data.servers[0].version === 1, '本人环境S真实初始前置')
  const target = r.body.data.servers[2]
  expect(!target.enabled && target.version === 2, 'U已停用可预检取消')
  await browser.evaluate(`document.querySelector('[data-enable-server="${target.id}"]').focus()`); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate("!!document.getElementById('ask-enable') && !document.getElementById('ask-enable').disabled"))
  await browser.clickText('重新启用已核对的原服务器')
  await until(() => browser.evaluate("document.activeElement.id==='cancel-enable'"))
  await browser.key('Escape', 'Escape', 27)
  await until(() => browser.evaluate("!document.querySelector('dialog[open]')"))
  const after = await browser.api(`/api/management/servers/${target.id}`)
  expect(after.body.data.server.version === 2 && !after.body.data.server.enabled, '取消不改前置')
  await browser.screenshot('preflight-current-build')
  await writeFile(path.join(output, 'edge.json'), JSON.stringify({ passed: true, version: await browser.call('Browser.getVersion'),
    base: 'http://127.0.0.1:8028', source_workspace: workspace, servers: r.body.data.servers,
    cancelled_without_write: true, human_checks: [], human_acceptance: null }, null, 2) + '\n')
} finally { await browser.close() }
