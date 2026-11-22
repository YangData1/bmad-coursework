import assert from 'node:assert/strict'
import test from 'node:test'
import { sendMessage, validateDetails } from '../src/registration.js'
import { request } from '../src/api.js'

test('密码按Unicode码点，保留空格，数字Nd与边界校验', () => {
  const details = { login_name: 'User_甲', email: 'fictional@example.org', password: '😀'.repeat(128) }
  assert.deepEqual(validateDetails(details), {})
  for (const password of ['😀'.repeat(129), '12345678', '１２３４５６７８', '١٢٣٤٥٦٧٨', ' '.repeat(8)]) {
    assert.ok(validateDetails({ ...details, password }).password)
  }
  assert.deepEqual(validateDetails({ ...details, password: '  abcd  ' }), {})
})

test('登录名和邮箱就近校验，邮件反馈区分三种结果', () => {
  const errors = validateDetails({ login_name: 'x@y', email: 'a\n@example.org', password: 'abcdefgh' })
  assert.ok(errors.login_name && errors.email)
  assert.match(sendMessage('accepted'), /提交发送/)
  assert.match(sendMessage('unknown'), /发送结果未确认/)
  assert.match(sendMessage('failed'), /旧码不恢复/)
})

test('接口保留字段错误和重发时刻供注册页面纠错', async () => {
  const original = globalThis.fetch
  globalThis.fetch = async () => new Response(JSON.stringify({ ok: false, code: 'RESEND_TOO_EARLY', message: '等待', field_errors: { email: '邮箱错误' }, data: { resend_at: 'date' }, request_id: 'request' }), { status: 409 })
  try {
    await assert.rejects(request('/api/test'), error => error.code === 'RESEND_TOO_EARLY' && error.fieldErrors.email === '邮箱错误' && error.data.resend_at === 'date')
  } finally { globalThis.fetch = original }
})
