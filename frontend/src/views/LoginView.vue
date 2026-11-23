<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import { auth, validateLogin } from '../auth.js'
import { registrationNotice } from '../registration.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'
const router = useRouter()
const identifier = ref(''), password = ref(''), fields = ref({})
const { state } = auth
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
onBeforeUnmount(() => { password.value = ''; registrationNotice.value = '' })
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>登录</h1></header>
  <section class="panel registration-panel">
    <StatusNotice v-if="registrationNotice">{{ registrationNotice }}</StatusNotice>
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
    <p class="muted">找回密码尚未开放。</p>
  </section>
</template>
