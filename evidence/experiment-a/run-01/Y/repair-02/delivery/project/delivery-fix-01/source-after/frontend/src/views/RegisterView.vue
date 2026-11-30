<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { request } from '../api.js'
import { registrationNotice, sendMessage, validateDetails } from '../registration.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const router = useRouter()
const form = reactive({ login_name: '', email: '', password: '' })
const flow = ref(null)
const step = ref(1)
const code = ref('')
const errors = ref({})
const notice = ref('')
const busy = ref(false)
const uncertain = ref(false)
const duplicateEmail = ref(false)
const tick = ref(0)
let deadline = 0
let timer
let alive = true
const remaining = computed(() => Math.max(0, Math.ceil((deadline - tick.value) / 1000)))
function setDeadline(data) {
  deadline = performance.now() + Math.max(0, Date.parse(data.resend_at) - Date.parse(data.server_now))
  tick.value = performance.now()
}
async function focusError() {
  await nextTick()
  document.querySelector('[aria-invalid="true"]')?.focus()
}
function binding() {
  const { flow_id, flow_token, generation, submission_version, email } = flow.value
  return { flow_id, flow_token, generation, submission_version, email }
}
function showFailure(error) {
  errors.value = error.fieldErrors || {}
  duplicateEmail.value = error.code === 'EMAIL_REGISTERED'
  notice.value = error.message
  if (error.code === 'RESEND_TOO_EARLY' && error.data) setDeadline(error.data)
  focusError()
}
async function send() {
  if (busy.value) return
  errors.value = validateDetails(form)
  if (Object.keys(errors.value).length) return focusError()
  busy.value = true
  let sent = false
  notice.value = ''
  duplicateEmail.value = false
  try {
    const next = await request('/api/auth/register/start', { method: 'POST', body: { ...form } })
    if (!alive) return
    flow.value = next
    step.value = 2
    uncertain.value = false
    code.value = ''
    setDeadline(next)
    notice.value = sendMessage(next.send_state)
    sent = true
  } catch (error) {
    if (!alive) return
    showFailure(error)
    if (['NETWORK_UNKNOWN', 'INVALID_RESPONSE', 'INTERNAL_ERROR'].includes(error.code)) {
      notice.value = '发送结果未确认，请先查收。若页面未取得本次流程，请等待原60秒限制后重新办理；不要立即重复发信。'
    }
  } finally {
    form.password = ''
    busy.value = false
    if (sent && alive) {
      await nextTick()
      document.getElementById('code')?.focus()
    }
  }
}
async function registered() {
  registrationNotice.value = '注册成功，邮箱已验证。请由本人登录；当前尚未获得成员资格。'
  flow.value = null
  form.password = ''
  code.value = ''
  await router.replace('/login')
}
async function complete() {
  if (busy.value || uncertain.value) return
  errors.value = {}
  if (!/^[0-9]{6}$/.test(code.value)) {
    errors.value = { code: '请输入六位数字验证码，保留开头的0。' }
    return focusError()
  }
  busy.value = true
  notice.value = ''
  try {
    await request('/api/auth/register/complete', { method: 'POST', body: { ...binding(), code: code.value } })
    if (alive) await registered()
  } catch (error) {
    if (!alive) return
    showFailure(error)
    if (['NETWORK_UNKNOWN', 'INVALID_RESPONSE', 'INTERNAL_ERROR', 'DATABASE_UNAVAILABLE'].includes(error.code)) {
      uncertain.value = true
      notice.value = '暂未确认提交结果，请先核对已保存结果，再决定是否重试。'
    }
  } finally {
    code.value = ''
    busy.value = false
  }
}
async function checkResult() {
  if (busy.value || !flow.value) return
  busy.value = true
  try {
    const result = await request('/api/auth/register/status', { method: 'POST', body: binding() })
    if (!alive) return
    if (result.registered) await registered()
    else {
      uncertain.value = false
      notice.value = '截至本次核对，注册尚未完成。若原请求可能仍在处理，请稍后再核对；核实后可手动重新填写验证码。'
    }
  } catch (error) { if (alive) showFailure(error) }
  finally { busy.value = false }
}
function edit() {
  flow.value = null
  step.value = 1
  code.value = ''
  form.password = ''
  errors.value = {}
  uncertain.value = false
  notice.value = '请重新填写密码。重新获取仍受同一邮箱60秒限制，新码生成后旧码失效。'
}
onMounted(() => { timer = setInterval(() => { tick.value = performance.now() }, 250) })
onBeforeUnmount(() => { alive = false; clearInterval(timer); flow.value = null; form.password = ''; code.value = '' })
</script>

<template>
  <header>
    <p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p>
    <h1>注册系统账号</h1>
    <p class="muted">验证本人邮箱后建立账号，成员资格须在后续申请并由管理员核对。</p>
  </header>
  <section class="panel registration-panel" :aria-busy="busy">
    <ol class="steps" aria-label="注册步骤">
      <li :aria-current="step === 1 ? 'step' : undefined">1 填写账号资料</li>
      <li :aria-current="step === 2 ? 'step' : undefined">2 验证本人邮箱</li>
    </ol>
    <StatusNotice v-if="notice" :error="Object.keys(errors).length > 0 || flow?.send_state === 'failed'">{{ notice }}</StatusNotice>
    <p v-if="duplicateEmail"><RouterLink to="/login">登录或找回原账号</RouterLink></p>
    <form v-if="step === 1" novalidate @submit.prevent="send">
      <fieldset :disabled="busy">
        <FormField id="login_name" v-model="form.login_name" label="系统登录名" autocomplete="username" :error="errors.login_name" hint="2—32个汉字、英文字母、数字、下划线或短横线；英文不区分大小写。不是AutoDL账号。" />
        <FormField id="email" v-model="form.email" label="本人邮箱" autocomplete="email" :error="errors.email" hint="使用可实际收信的邮箱，不限QQ邮箱。" />
        <FormField id="password" v-model="form.password" label="注册密码" type="password" autocomplete="new-password" :error="errors.password" hint="8—128个字符，不能全为空白或数字；区分大小写，保留空格。" />
        <button type="submit">{{ busy ? '正在准备并发送……' : '获取注册验证码' }}</button>
      </fieldset>
    </form>
    <template v-else>
      <dl class="identity">
        <dt>系统登录名</dt><dd>{{ form.login_name.trim() }}<p v-if="errors.login_name" class="field-error">{{ errors.login_name }}，请返回修改账号资料。</p></dd>
        <dt>验证邮箱</dt><dd>{{ flow.email }}<p v-if="errors.email" class="field-error">{{ errors.email }}</p></dd>
      </dl>
      <p class="muted">验证码从生成起10分钟有效，连续错误5次失效。刷新或离开会丢失本次流程，请按原规则重新办理。</p>
      <form novalidate @submit.prevent="complete">
        <fieldset :disabled="busy">
          <FormField id="code" v-model="code" label="六位邮箱验证码" autocomplete="one-time-code" :error="errors.code" hint="保留开头的0，仅使用最新一次收到的注册验证码。" />
          <button type="submit" :disabled="uncertain || flow.send_state === 'failed'">{{ busy ? '处理中……' : '验证并完成注册' }}</button>
        </fieldset>
      </form>
      <button type="button" class="secondary" :disabled="busy" @click="checkResult">核对注册结果</button>
      <div class="resend-area">
        <h2>重新获取验证码</h2>
        <p class="muted">{{ remaining > 0 ? `还需等待约${remaining}秒；最终以服务器校验为准。` : '可重新获取；新码生成后旧码立即失效，发送失败也不恢复。' }}</p>
        <form novalidate @submit.prevent="send">
          <fieldset :disabled="busy">
            <FormField id="password" v-model="form.password" label="重发时再次输入注册密码" type="password" autocomplete="new-password" :error="errors.password" hint="直接完成上方验证无需再填；重新获取时用于本次注册资料。" />
            <button type="submit" class="secondary" :disabled="remaining > 0 || uncertain">{{ busy ? '处理中……' : '重新获取验证码' }}</button>
          </fieldset>
        </form>
        <button type="button" class="secondary" :disabled="busy || uncertain" @click="edit">返回修改账号资料</button>
      </div>
    </template>
  </section>
  <p><RouterLink to="/login">返回登录入口</RouterLink></p>
</template>
