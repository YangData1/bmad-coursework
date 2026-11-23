import { ref } from 'vue'

// 跨路由一次提示，只在内存保留；刷新后不恢复流程能力。
export const registrationNotice = ref('')

export function loginNameError(value) {
  return /^[\u4e00-\u9fffA-Za-z0-9_-]{2,32}$/.test(value.trim()) ? '' : '登录名须为2—32个汉字、英文字母、数字、下划线或短横线。'
}

export function passwordError(password) {
  const length = [...password].length
  if (length < 8 || length > 128 || /^\s+$/u.test(password) || /^\p{Decimal_Number}+$/u.test(password)) {
    return '密码须为8—128个字符，不能全为空白或全为数字。'
  }
  return ''
}

export function emailError(email) {
  // IDNA允许四种域分隔符；仅做预校验，原始地址交给后端统一解析。
  if (!email.trim() || /[\r\n]/u.test(email) || !/^[^\s@]+@[^\s@]+[.\u3002\uff0e\uff61][^\s@]+$/u.test(email.trim())) {
    return '请输入有效的完整邮箱地址。'
  }
  return ''
}

export function validateDetails({ login_name, email, password }) {
  return Object.fromEntries(Object.entries({ login_name: loginNameError(login_name),
    email: emailError(email), password: passwordError(password) }).filter(([, value]) => value))
}

export function sendMessage(state) {
  return {
    accepted: '验证码已提交发送，请查收。收信并输入正确验证码后才能完成注册。',
    failed: '邮件发送明确失败，本次码不可用；旧码不恢复，请在60秒限制结束后重新获取。',
    unknown: '发送结果未确认，请先查收。如收到本次码，仍可在有效期内完成验证。请勿立即重复发送。',
  }[state]
}
