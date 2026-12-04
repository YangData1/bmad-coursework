import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as Vue from 'vue'
import { renderToString } from '@vue/server-renderer'
import { parse } from '@vue/compiler-sfc'
import { compile } from '@vue/compiler-dom'
import { serverUpdatedAt } from '../src/servers.js'

// 编译实际页面模板，验证用户可见状态和Vue转义，不复制页面实现。
function renderFile(path) {
  const { descriptor } = parse(readFileSync(new URL(path, import.meta.url), 'utf8'))
  return new Function('Vue', compile(descriptor.template.content, { mode: 'function', prefixIdentifiers: true }).code)(Vue)
}
const render = renderFile('../src/views/ServersView.vue')
const notice = renderFile('../src/components/StatusNotice.vue')
const field = renderFile('../src/components/FormField.vue')
const member = { status: 'authenticated', account: { account_id: 2 }, permissions: { shared: true, management: false } }
async function page({ identity = member, managing = false, values = {}, editing = {}, disablingState = {}, enablingState = {} } = {}) {
  const state = { servers: [], listStatus: 'empty', listError: '', saving: false, saveStatus: 'idle',
    saveMessage: '', name: '', description: '', fields: {}, ...values }
  const app = Vue.createSSRApp({ render, setup: () => ({ auth: { state: identity, check() {} }, managing,
    state, edit: { verifying: false, busy: false, targetId: null, fields: {}, ...editing }, correction: { select() {}, load() {} },
    disabled: { verifying: false, busy: false, targetId: null, confirmation: null, ...disablingState }, disabling: { load() {}, ask() {} },
    enabled: { verifying: false, busy: false, targetId: null, confirmation: null, ...enablingState }, enabling: { load() {}, ask() {} },
    selectEnabling() {}, cancelEnabling() {}, confirmEnabling() {}, trapEnable() {},
    selectDisabling() {}, cancelDisabling() {}, confirmDisabling() {}, trapDisable() {},
    model: { load() {} }, save() {}, saveCorrection() {}, selectCorrection() {}, serverUpdatedAt }) })
  app.component('StatusNotice', { props: ['error'], render: notice })
  app.component('FormField', { props: ['id', 'label', 'error', 'hint', 'modelValue', 'type', 'autocomplete'], render: field })
  app.component('RouterLink', { props: ['to'], setup: (props, { slots }) => () => Vue.h('a', { href: props.to }, slots.default?.()) })
  return renderToString(app)
}

test('实际模板区分加载、空清单、读取错误，不将错误显示成空', async () => {
  const loading = await page({ values: { listStatus: 'loading' } })
  assert.match(loading, /正在读取服务器清单/); assert.doesNotMatch(loading, /服务器清单为空/)
  assert.match(await page(), /服务器清单为空/)
  const error = await page({ values: { listStatus: 'error', listError: '未能读取服务器清单' } })
  assert.match(error, /未能读取服务器清单/); assert.match(error, /重试读取/); assert.doesNotMatch(error, /服务器清单为空/)
})

test('实际模板普通成员不显示新增表单，失权不显示清单，管理员可输入', async () => {
  assert.doesNotMatch(await page(), /保存服务器|<form/)
  const forbidden = await page({ identity: { ...member, permissions: { shared: false } },
    values: { listStatus: 'ready', servers: [{ id: 1, name: '不应泄露', description: '私有说明' }] } })
  assert.match(forbidden, /当前无权访问/); assert.doesNotMatch(forbidden, /不应泄露|私有说明|<form/)
  const admin = await page({ identity: { ...member, permissions: { shared: true, management: true } }, managing: true })
  assert.match(admin, /原平台完整名称（必填）/); assert.match(admin, /识别说明（可选）/); assert.match(admin, /保存服务器/)
})

test('实际模板完整显示名称内部空格，HTML仅作文本，保存结果与清单错误可同时显示', async () => {
  const html = await page({ values: { listStatus: 'ready', servers: [{ id: 1,
    name: '<script> A  B </script>', description: '<img src=x onerror=alert(1)>', enabled: true, version: 1, updated_at: '2026-11-29T08:13:20.000Z' }] } })
  assert.match(html, /&lt;script&gt; A  B &lt;\/script&gt;/)
  assert.match(html, /&lt;img/); assert.doesNotMatch(html, /<script>|<img src/)
  assert.match(html, /清单状态/); assert.match(html, /本系统清单状态，不代表实际开机、空闲或可用 GPU/)
  assert.match(html, /已启用/); assert.match(html, /版本：1/); assert.match(html, /北京时间/)
  const feedback = await page({ identity: { ...member, permissions: { shared: true, management: true } }, managing: true,
    values: { saveStatus: 'saved', saveMessage: '已保存服务器', listStatus: 'error', listError: '未能读取服务器清单' } })
  assert.match(feedback, /已保存服务器/); assert.match(feedback, /未能读取服务器清单/)
})

test('Y21-F02：显式核实中隐藏敏感DOM；待核对状态不冒充仍在读取', async () => {
  const hidden = await page({ values: { verifying: true, listStatus: 'ready', servers: [{ id: 9, name: '不得显示旧项' }] } })
  assert.match(hidden, /正在核实当前身份/); assert.doesNotMatch(hidden, /不得显示旧项|server-list|<form/)
  const idle = await page({ values: { listStatus: 'idle' } })
  assert.match(idle, /清单待核对/); assert.doesNotMatch(idle, /正在读取服务器清单|服务器清单为空/)
})

test('2.6实际P11模板同页目标/保存值/普通草稿/字段关联/未知核对及转义',async()=>{
  const identity={...member,permissions:{shared:true,management:true}}
  const editing={targetId:7,status:'ready',saved:{id:7,name:'<script>原S</script>',description:'原说明',enabled:true,version:2,updated_at:'2026-12-03T03:00:00.123Z'},
    name:'未保存草稿',description:'',needsRefresh:true,feedback:'unknown',message:'暂未确认提交结果，请先核对已保存结果，再决定是否重试。',fields:{'correction-name':'请核对完整名称'}}
  const html=await page({identity,managing:true,editing})
  assert.match(html,/当前原服务器 ID：7/);assert.match(html,/当前已保存：&lt;script&gt;原S&lt;\/script&gt;/)
  assert.match(html,/value="未保存草稿"/);assert.match(html,/correction-name-error/);assert.match(html,/aria-invalid="true"/)
  assert.match(html,/重新读取原服务器 \/ 核对已保存结果/);assert.match(html,/<fieldset disabled/);assert.doesNotMatch(html,/<script>/)
  const hidden=await page({identity:{...identity,status:'checking'},managing:true,editing})
  assert.doesNotMatch(hidden,/原S|未保存草稿|correction-name/)
})

test('2.8实际模板完整原目标/核实责任/旧记录不恢复；普通确认无勾选证明', async () => {
  const identity = { ...member, permissions: { shared: true, management: true } }
  const saved = { id: 7, name: '<script>原停用S</script>', description: '完整说明', enabled: false, version: 2, updated_at: '2026-12-03T00:00:00Z' }
  const html = await page({ identity, managing: true, enablingState: { targetId: 7, saved, confirmation: saved, needsCheck: false } })
  assert.match(html, /确认重新启用原服务器清单项/); assert.match(html, /&lt;script&gt;原停用S/)
  assert.match(html, /AutoDL 核实/); assert.match(html, /旧结束及管理关闭登记不恢复/)
  assert.match(html, /真实实验需本人另行处理/); assert.match(html, /cancel-enable/)
  assert.doesNotMatch(html, /type="checkbox"|type="file"|<script>/)
  const hidden = await page({ identity: { ...identity, permissions: { shared: true, management: false } }, managing: true,
    enablingState: { targetId: 7, saved, confirmation: saved } })
  assert.doesNotMatch(hidden, /原停用S|确认重新启用原服务器/)
})
