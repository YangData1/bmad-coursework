import { afterEach, test } from 'node:test'
import assert from 'node:assert/strict'
import { createAuth, validateLogin } from '../src/auth.js'
import { advanceIdentity, clearCsrf, request, ApiError } from '../src/api.js'

const identity = { account: { account_id: 1, login_name: '虚构甲', email: 'fictional@example.org' }, permissions: { own_account: true } }
const reject = code => Promise.reject(new ApiError('受控测试失败', code))
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch; clearCsrf() })

test('管理身份提醒保留当前成员登录；确认只提交ack，失败可重试且不恢复管理权', async () => {
  let broken = true, acknowledged = false
  const calls=[]
  const auth=createAuth(async(path,options)=>{
    calls.push([path,options])
    if(options){if(broken)throw new ApiError('受控错误','NETWORK_UNKNOWN');acknowledged=true;return {}}
    return {...identity,permissions:{own_account:true,shared:true,management:false},...(acknowledged?{}:{identity_notice:'management_demoted',identity_notice_snapshot:'signed-1'})}
  },()=>{})
  assert.equal(await auth.check(),true)
  assert.equal(auth.state.identityNotice,'management_demoted')
  assert.equal(auth.state.permissions.management,false)
  assert.equal(await auth.acknowledge(),false)
  assert.equal(auth.state.identityNotice,'management_demoted')
  broken=false
  assert.equal(await auth.acknowledge(),true)
  assert.equal(auth.state.identityNotice,'')
  assert.equal(auth.state.status,'authenticated')
  assert.equal(auth.state.permissions.management,false)
  assert.deepEqual(calls.filter(([,o])=>o).map(([p,o])=>[p,o.body]),[['/api/auth/notices/ack',{notice_snapshot:'signed-1'}],['/api/auth/notices/ack',{notice_snapshot:'signed-1'}]])
})

test('登录沿注册IDNA和码点规则，不修改密码原值', () => {
  for (const separator of ['.', '。', '．', '｡']) assert.deepEqual(validateLogin(`Test@例子${separator}中国`, '😀'.repeat(128)), {})
  assert.deepEqual(validateLogin('  USER_甲  ', '  密码Abcdef  '), {})
  assert.ok(validateLogin('', '').identifier)
  assert.ok(validateLogin('a b', '12345678').password)
  assert.ok(validateLogin('Test@bad', 'a'.repeat(129)).identifier)
})

test('成功仅经context核对恢复本人，提交期间防重复', async () => {
  const gate = deferred(), calls = []
  const auth = createAuth(async (url, options) => {
    calls.push([url, options])
    if (options) { await gate.promise; return {} }
    return identity
  }, () => {})
  const password = '  密码Abcdef  '
  const pending = auth.login({ identifier: '虚构甲', password })
  assert.equal(auth.state.account, null)
  assert.equal(await auth.login({}), false)
  gate.resolve()
  assert.equal(await pending, true)
  assert.equal(calls.length, 2)
  assert.equal(calls[0][1].body.password, password)
  assert.equal(auth.state.account.account_id, 1)
})

test('错误凭据保留字段错误，无自动再提交', async () => {
  let count = 0
  const auth = createAuth(() => { count++; return reject('INVALID_CREDENTIALS') }, () => {})
  assert.equal(await auth.login({}), false)
  assert.equal(count, 1)
  assert.equal(auth.state.status, 'anonymous')
  assert.equal(auth.state.account, null)
})

test('公共页重复核实未登录不旋转身份代次，保留在途注册流程；成功核对清理原错误', async () => {
  let invalidations = 0, failed = true
  const auth = createAuth(() => reject(failed ? 'DATABASE_UNAVAILABLE' : 'LOGIN_REQUIRED'), () => invalidations++)
  await auth.check()
  assert.equal(auth.state.status, 'error')
  failed = false
  await auth.check()
  assert.equal(auth.state.status, 'anonymous')
  assert.equal(auth.state.error, '')
  assert.equal(invalidations, 0)
})

for (const kind of ['login', 'logout']) {
  for (const current of ['authenticated', 'anonymous', 'failure']) {
    test(`${kind}响应丢失后核对${current}，密码请求只执行一次`, async () => {
      const calls = []
      const auth = createAuth((url, options) => {
        calls.push(url)
        if (options) return reject('NETWORK_UNKNOWN')
        return current === 'authenticated' ? Promise.resolve(identity) : reject(current === 'anonymous' ? 'LOGIN_REQUIRED' : 'DATABASE_UNAVAILABLE')
      }, () => {})
      await auth[kind]({ identifier: '虚构甲', password: 'only-memory' })
      assert.deepEqual(calls, [`/api/auth/${kind}`, '/api/auth/context'])
      assert.equal(auth.state.status, current === 'failure' ? 'error' : current)
      assert.equal(auth.state.uncertain, current === 'failure')
      if (current === 'failure') assert.equal(auth.state.account, null)
    })
  }
}

test('退出立即清内容，旧context晚到不得回填；合法退出仅当前浏览器', async () => {
  const old = deferred()
  const auth = createAuth(url => url.endsWith('/context') ? old.promise : Promise.resolve({}), () => {})
  const reading = auth.check()
  assert.equal(await auth.logout(), true)
  old.resolve(identity)
  await reading
  assert.equal(auth.state.account, null)
  assert.equal(auth.state.status, 'anonymous')
})

test('重新核实先清内容，失败显示重试；挂起期间旧响应作废', async () => {
  let broken = false
  const auth = createAuth(() => broken ? reject('DATABASE_UNAVAILABLE') : Promise.resolve(identity), () => {})
  await auth.check()
  broken = true
  const reading = auth.check()
  assert.equal(auth.state.account, null)
  await reading
  assert.equal(auth.state.status, 'error')
  assert.ok(!auth.state.error.includes('撤销'))
  const gate = deferred()
  const second = createAuth(() => gate.promise, () => {})
  const pending = second.check()
  second.suspend()
  gate.resolve(identity)
  await pending
  assert.equal(second.state.account, null)
})

test('接口代次拒绝旧本人响应，旧CSRF请求也不能发出密码POST', async () => {
  const gate = deferred()
  globalThis.fetch = () => gate.promise
  const pending = request('/api/me/account')
  advanceIdentity()
  gate.resolve(new Response(JSON.stringify({ ok: true, data: identity })))
  await assert.rejects(pending, { code: 'STALE_RESPONSE' })
  const csrf = deferred(); let calls = 0
  globalThis.fetch = () => { calls++; return csrf.promise }
  const posting = request('/api/auth/login', { method: 'POST', body: { password: 'test-only' } })
  advanceIdentity()
  csrf.resolve(new Response(JSON.stringify({ ok: true, data: { csrf_token: 'old-token' } })))
  await assert.rejects(posting, { code: 'STALE_RESPONSE' })
  assert.equal(calls, 1)
})

for (const kind of ['login', 'logout']) {
  for (const postUnknown of kind === 'login' ? [false, true] : [true]) {
    for (const outcome of ['authenticated', 'anonymous', 'failure']) {
      test(`提交收口：${kind}/${postUnknown ? '响应不明' : 'POST成功'}的context挂起后重新核实${outcome}`, async () => {
        const old = deferred(), started = deferred(), fresh = deferred(), calls = []
        const auth = createAuth((url, options) => {
          calls.push(url)
          if (options) return postUnknown ? reject('NETWORK_UNKNOWN') : Promise.resolve({})
          if (calls.filter(p => p.endsWith('/context')).length === 1) { started.resolve(); return old.promise }
          return fresh.promise
        }, () => {})
        const submitting = kind === 'login' ? auth.login({ identifier: '虚构甲', password: 'only-memory' }) : auth.logout()
        await started.promise
        assert.equal(auth.state.busy, true)
        auth.suspend()
        old.resolve({ account: { ...identity.account, login_name: '过时身份' }, permissions: identity.permissions })
        await new Promise(resolve => setImmediate(resolve))
        assert.equal(auth.state.account, null, '旧context不得填回本人内容')
        assert.equal(calls.filter(p => p.endsWith('/context')).length, 2, '提交收口必须发起新context，无需刷新')
        if (outcome === 'authenticated') fresh.resolve(identity)
        else fresh.resolve(Promise.reject(new ApiError('受控核实失败', outcome === 'anonymous' ? 'LOGIN_REQUIRED' : 'DATABASE_UNAVAILABLE')))
        const success = await submitting
        assert.equal(auth.state.busy, false)
        assert.equal(auth.state.status, outcome === 'failure' ? 'error' : outcome)
        assert.equal(success, kind === 'login' ? outcome === 'authenticated' : outcome === 'anonymous')
        assert.equal(calls.filter(p => p === `/api/auth/${kind}`).length, 1, '密码或退出POST不重放')
        if (kind === 'login' && outcome === 'anonymous') assert.ok(auth.state.notice.includes('当前未登录'))
        if (outcome === 'failure') {
          assert.equal(auth.state.account, null)
          assert.ok(auth.state.error.includes('核实') || auth.state.error.includes('核对'))
          // 手动核对是GET，不要求页面刷新或再次提交密码。
          await auth.check()
          assert.equal(auth.state.status, 'error')
        }
      })
    }
  }
}

test('busy期间的切回请求排队，收口核实再次被挂起则转入可重试错误，不无限checking', async () => {
  const reads = [deferred(), deferred()], begun = deferred(), calls = []
  const auth = createAuth((url, options) => {
    calls.push(url)
    if (options) return Promise.resolve({})
    const index = calls.filter(p => p.endsWith('/context')).length - 1
    begun.resolve()
    return reads[index].promise
  }, () => {})
  const submitting = auth.login({ identifier: '虚构甲', password: 'only-memory' })
  await begun.promise
  auth.suspend()
  const returning = auth.check() // App的pageshow/focus：busy时只排队，不与提交竞争。
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(calls.length, 2)
  await returning
  reads[0].resolve(identity)
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(calls.length, 3)
  auth.suspend()
  reads[1].resolve(identity)
  assert.equal(await submitting, false)
  assert.equal(auth.state.busy, false)
  assert.equal(auth.state.status, 'error')
  assert.equal(auth.state.account, null)
  assert.ok(auth.state.error.includes('核对'))
  assert.equal(calls.filter(p => p.endsWith('/login')).length, 1)
})
test('撤销提醒打开后本人Cookie另已失效，ack失败重验为匿名并保留原账号登录入口',async()=>{
  let expired=false
  const auth=createAuth(async(url)=>{
    if(expired)throw new ApiError('请登录原账号','LOGIN_REQUIRED')
    return {...identity,identity_notice:'membership_revoked',identity_notice_snapshot:'signed-revocation'}
  },()=>{})
  await auth.check();expired=true
  assert.equal(await auth.acknowledge(),false)
  assert.equal(auth.state.status,'anonymous')
  assert.equal(auth.state.account,null)
  assert.equal(auth.state.identityNotice,'membership_revoked')
  assert.equal(await auth.acknowledge(),true)
  assert.equal(auth.state.identityNotice,'')
})

test('关闭密码重置提醒清理当前旧Cookie，之后公共页切回不再旋转身份代次', async () => {
  let staleCookie = true, invalidations = 0
  const calls = []
  const auth = createAuth(async (url, options) => {
    calls.push(url)
    if (options) { assert.equal(url, '/api/auth/logout'); staleCookie = false; return {} }
    throw new ApiError('当前未登录', staleCookie ? 'SESSION_RESET' : 'LOGIN_REQUIRED')
  }, () => invalidations++)
  await auth.check()
  assert.equal(auth.state.identityNotice, 'session_reset')
  assert.equal(await auth.acknowledge(), true)
  assert.equal(staleCookie, false)
  const afterAcknowledgement = invalidations
  for (let i = 0; i < 3; i++) await auth.check()
  assert.equal(auth.state.identityNotice, '')
  assert.equal(auth.state.status, 'anonymous')
  assert.equal(auth.state.account, null)
  assert.equal(invalidations, afterAcknowledgement, '公共找回在途请求不能被同一旧事件反复作废')
  assert.equal(calls.filter(url => url.endsWith('/logout')).length, 1)
})

for (const outcome of ['cleared', 'still-reset', 'context-error']) {
  test(`清理旧Cookie响应丢失后只核对一次：${outcome}，不自动重放退出`, async () => {
    let attempts = 0, reads = 0
    const auth = createAuth(async (url, options) => {
      if (options) { attempts++; throw new ApiError('受控网络故障', 'NETWORK_UNKNOWN') }
      reads++
      if (reads === 1 || outcome === 'still-reset') throw new ApiError('旧登录失效', 'SESSION_RESET')
      throw new ApiError('受控核对结果', outcome === 'context-error' ? 'DATABASE_UNAVAILABLE' : 'LOGIN_REQUIRED')
    }, () => {})
    await auth.check()
    assert.equal(await auth.acknowledge(), outcome === 'cleared')
    assert.equal(attempts, 1)
    assert.equal(reads, 2)
    assert.equal(auth.state.identityNotice, outcome === 'cleared' ? '' : 'session_reset')
    assert.equal(auth.state.account, null)
    if (outcome !== 'cleared') assert.match(auth.state.error, /重试|核对/)
  })
}

test('清理旧登录被CSRF拒绝时保留提醒，手动纠正后才关闭', async () => {
  let blocked = true, staleCookie = true, writes = 0
  const auth = createAuth(async (url, options) => {
    if (options) {
      writes++
      if (blocked) throw new ApiError('CSRF失效', 'CSRF_INVALID')
      staleCookie = false; return {}
    }
    throw new ApiError('未登录', staleCookie ? 'SESSION_RESET' : 'LOGIN_REQUIRED')
  }, () => {})
  await auth.check()
  assert.equal(await auth.acknowledge(), false)
  assert.equal(auth.state.identityNotice, 'session_reset')
  assert.equal(writes, 1)
  blocked = false
  assert.equal(await auth.acknowledge(), true)
  assert.equal(writes, 2)
  await auth.check()
  assert.equal(auth.state.identityNotice, '')
})

test('重置提醒清理在途时防重复并排队切回核实，旧context不回填', async () => {
  const gate = deferred()
  let staleCookie = true, writes = 0
  const auth = createAuth(async (url, options) => {
    if (options) { writes++; await gate.promise; staleCookie = false; return {} }
    throw new ApiError('未登录', staleCookie ? 'SESSION_RESET' : 'LOGIN_REQUIRED')
  }, () => {})
  await auth.check()
  const closing = auth.acknowledge()
  assert.equal(await auth.acknowledge(), false)
  auth.suspend(); await auth.check()
  gate.resolve()
  assert.equal(await closing, true)
  assert.equal(writes, 1)
  assert.equal(auth.state.identityNotice, '')
  assert.equal(auth.state.status, 'anonymous')
})
