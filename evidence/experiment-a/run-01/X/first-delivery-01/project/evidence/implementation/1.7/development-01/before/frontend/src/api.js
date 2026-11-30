// CSRF仅保留在内存。修改请求失败时向上报告，不自动重放。
let csrfToken = null
let identityGeneration = 0

export class ApiError extends Error {
  constructor(message, code, requestId = null, fieldErrors = {}, data = null) {
    super(message)
    this.code = code
    this.requestId = requestId
    this.fieldErrors = fieldErrors
    this.data = data
  }
}

export function clearCsrf() { csrfToken = null }
export function advanceIdentity() { identityGeneration++; clearCsrf() }

export async function request(path, { method = 'GET', body } = {}) {
  const generation = identityGeneration
  const ensureCurrent = () => {
    if (generation !== identityGeneration) throw new ApiError('已忽略旧身份请求的响应。', 'STALE_RESPONSE')
  }
  if (!path.startsWith('/api/')) throw new Error('接口必须使用同源 /api/ 路径')
  method = method.toUpperCase()
  const headers = { Accept: 'application/json' }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    if (!csrfToken) {
      const token = (await request('/api/auth/csrf')).csrf_token
      ensureCurrent()
      csrfToken = token
    }
    headers['X-CSRFToken'] = csrfToken
  }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  let response
  try {
    response = await fetch(path, {
      method, headers, credentials: 'same-origin', cache: 'no-store',
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    })
  } catch {
    throw new ApiError('连接中断，请核对结果后重试。', 'NETWORK_UNKNOWN')
  }
  let payload
  try { payload = await response.json() } catch {
    throw new ApiError('服务返回了无法识别的响应，请稍后重试。', 'INVALID_RESPONSE')
  }
  ensureCurrent()
  if (!response.ok || payload.ok !== true) {
    if (payload.code === 'CSRF_INVALID') clearCsrf()
    throw new ApiError(payload.message || '请求未能完成。', payload.code || 'REQUEST_FAILED', payload.request_id, payload.field_errors || {}, payload.data)
  }
  return payload.data
}
