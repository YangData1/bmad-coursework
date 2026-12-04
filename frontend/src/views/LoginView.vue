<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { auth, validateLogin } from '../auth.js'
import { registrationNotice } from '../registration.js'
import { passwordResetNotice } from '../password-reset.js'
import { createActionFocus } from '../action-focus.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'
const router = useRouter()
const identifier = ref(''), password = ref(''), fields = ref({})
const { state } = auth
const dialog = ref(null)
let noticeFocusCurrent = () => false
const focus = createActionFocus({ document, window, afterRender: nextTick,
  allowed: () => !state.identityNotice, captureContext: () => noticeFocusCurrent })
function trapDialogFocus(event) {
  if (event.key !== 'Tab') return
  const controls = [...dialog.value.querySelectorAll('button:not(:disabled)')]
  const first = controls[0], last = controls.at(-1)
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
}
watch(() => state.identityNotice, async notice => {
  await nextTick()
  if (notice !== state.identityNotice) return
  if (notice && !dialog.value?.open) dialog.value?.showModal()
  if (!notice && dialog.value?.open) dialog.value?.close()
}, { immediate: true })
async function continueOwn() {
  const destination = state.identityNotice === 'membership_revoked' ? '/membership' : state.identityNotice === 'management_demoted' ? '/servers' : '/account'
  if (await auth.acknowledge()) await router.replace(destination)
}
const closeNotice = () => focus.run(async () => {
  noticeFocusCurrent = auth.captureNoticeAction()
  if (await auth.acknowledge()) dialog.value?.close()
}, () => document.getElementById('identifier'))
async function submit() {
  if (state.busy) return
  fields.value = validateLogin(identifier.value, password.value)
  if (Object.keys(fields.value).length) password.value = ''
  else {
    const value = password.value
    password.value = ''
    if (await auth.login({ identifier: identifier.value, password: value })) {
      await router.replace('/account')
      return
    }
    fields.value = state.fields
  }
  await nextTick()
  document.getElementById(Object.keys(fields.value)[0] || 'password')?.focus()
}
async function retry() { if (await auth.check()) await router.replace('/account') }
onBeforeUnmount(() => { focus.dispose(); password.value = ''; registrationNotice.value = ''; passwordResetNotice.value = '' })
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>登录</h1></header>
  <section class="panel registration-panel">
    <dialog ref="dialog" aria-labelledby="identity-notice-title" @cancel.prevent="closeNotice" @keydown="trapDialogFocus">
      <h2 id="identity-notice-title">当前身份已变化</h2>
      <p v-if="state.identityNotice === 'management_demoted'">管理员身份已降为普通成员，管理权限已收回。普通成员资格、本人资料和登记保留，可以免重输密码继续本人功能。</p>
      <p v-else-if="state.identityNotice === 'membership_revoked'">成员资格已撤销，当前没有共享及登记权限。原账号和本人资料保留，可以查看本人成员资格。</p>
      <p v-else>密码已重置，原登录已失效，请使用新密码重新登录。</p>
      <StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice>
      <button v-if="state.status === 'authenticated'" @click="continueOwn">{{ state.identityNotice === 'membership_revoked' ? '查看成员资格' : '以普通成员身份继续' }}</button>
      <button v-else-if="state.status === 'error' || state.status === 'checking'" :disabled="state.status === 'checking'" @click="auth.check">核对当前身份并重试</button>
      <button v-else @click="closeNotice">{{ state.identityNotice === 'membership_revoked' ? '登录原账号' : '使用当前密码登录' }}</button>
      <button class="secondary" @click="closeNotice">关闭提醒</button>
    </dialog>
    <StatusNotice v-if="registrationNotice">{{ registrationNotice }}</StatusNotice>
    <StatusNotice v-if="passwordResetNotice">{{ passwordResetNotice }}</StatusNotice>
    <StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice>
    <StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice>
    <template v-if="state.status === 'error' || state.uncertain">
      <p>尚未核实当前登录状态，请先核对，再决定是否重新提交。</p>
      <button :disabled="state.busy" @click="retry">核对当前登录状态</button>
    </template>
    <form v-else novalidate @submit.prevent="submit">
      <h2>使用本人系统账号登录</h2>
      <p class="muted">邮箱或唯一系统登录名使用同一密码。AutoDL账号不是系统登录入口。</p>
      <fieldset :disabled="state.busy || state.status === 'checking'">
        <FormField id="identifier" v-model="identifier" label="邮箱或系统登录名" autocomplete="username" :error="fields.identifier" />
        <FormField id="password" v-model="password" type="password" label="密码" autocomplete="current-password" :error="fields.password" />
        <button type="submit">{{ state.busy ? '正在核实登录…' : '登录本人账号' }}</button>
      </fieldset>
    </form>
    <p>注册、邮箱验证和登录均不授予成员资格。</p>
    <RouterLink to="/register" class="text-link">注册本人系统账号</RouterLink>
    <RouterLink to="/password-reset" class="text-link">通过当前邮箱找回密码</RouterLink>
  </section>
</template>
