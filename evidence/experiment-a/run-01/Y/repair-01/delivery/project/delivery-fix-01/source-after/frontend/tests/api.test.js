import { afterEach, test } from 'node:test'
import assert from 'node:assert/strict'
import { clearCsrf, request } from '../src/api.js'

const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch; clearCsrf() })
const response = (payload, status = 200) => new Response(JSON.stringify(payload), {
  status, headers: { 'Content-Type': 'application/json' },
})

test('修改请求取得真实格式的CSRF并只保存在内存，请求保持同源', async () => {
  const calls = []
  globalThis.fetch = async (path, options) => {
    calls.push([path, options])
    return response({ ok: true, data: path.endsWith('/csrf') ? { csrf_token: 'fixture-token' } : { saved: true } })
  }
  assert.deepEqual(await request('/api/test', { method: 'POST', body: { fictional: true } }), { saved: true })
  assert.equal(calls.length, 2)
  assert.equal(calls[1][1].headers['X-CSRFToken'], 'fixture-token')
  assert.equal(calls[1][1].credentials, 'same-origin')
  assert.equal(calls[1][1].cache, 'no-store')
})

test('结果不明不自动重放修改请求', async () => {
  let writes = 0
  globalThis.fetch = async (path) => {
    if (path.endsWith('/csrf')) return response({ ok: true, data: { csrf_token: 'fixture-token' } })
    writes++
    throw new Error('connection lost')
  }
  await assert.rejects(request('/api/test', { method: 'POST' }), { code: 'NETWORK_UNKNOWN' })
  assert.equal(writes, 1)
})

test('服务错误保留code和request_id，HTML响应不冒充空数据', async () => {
  globalThis.fetch = async () => response({ ok: false, code: 'DATABASE_BUSY', message: '数据库忙', request_id: 'probe' }, 503)
  await assert.rejects(request('/api/test'), { code: 'DATABASE_BUSY', requestId: 'probe' })
  globalThis.fetch = async () => new Response('<html>error</html>', { status: 502 })
  await assert.rejects(request('/api/test'), { code: 'INVALID_RESPONSE' })
})

test('拒绝跨源地址', async () => {
  await assert.rejects(request('https://example.invalid/api/test'), /同源/)
})
