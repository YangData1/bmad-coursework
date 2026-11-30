<script setup>
import { nextTick, onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { createPasswordReset, passwordResetNotice } from '../password-reset.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const router = useRouter(), model = createPasswordReset(), { state } = model
let timer
async function act(action) {
  await action()
  if (state.phase === 'success') {
    passwordResetNotice.value = state.notice
    await router.replace('/login')
    return
  }
  await nextTick()
  const field = Object.keys(state.fields)[0] || ({ email: 'email', code: 'code', password: 'password' })[state.phase]
  document.getElementById('reset-' + field)?.focus()
}
function checkLogin() {
  passwordResetNotice.value = '密码重置结果尚未确认，请用本人当前可用凭据登录核对；本页不会自动重试改密。'
  void router.push('/login')
}
onMounted(() => { timer = setInterval(model.tick, 250); document.getElementById('reset-email')?.focus() })
onBeforeUnmount(() => { clearInterval(timer); model.dispose() })
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>找回密码</h1></header>
  <section class="panel registration-panel password-reset" :aria-busy="state.busy">
    <ol class="steps" aria-label="找回密码步骤">
      <li :aria-current="state.phase === 'email' || state.phase === 'code' ? 'step' : undefined">1 验证当前邮箱</li>
      <li :aria-current="state.phase === 'password' ? 'step' : undefined">2 设置新密码</li>
    </ol>
    <StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice>
    <StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice>
    <template v-if="state.phase === 'email'">
      <form novalidate @submit.prevent="act(model.begin)">
        <fieldset :disabled="state.busy">
          <FormField id="reset-email" v-model="state.email" label="当前已验证邮箱" autocomplete="email" :error="state.fields.email" hint="填写该账号现在使用的邮箱，无需旧密码或成员资格。" />
          <button type="submit" :disabled="model.cooldown() > 0">{{ state.busy ? '正在发送……' : '获取找回验证码' }}</button>
        </fieldset>
      </form>
    </template>
    <template v-else-if="state.phase === 'code'">
      <p>本次验证邮箱：<strong data-reset-email>{{ state.flow.email }}</strong></p>
      <form novalidate @submit.prevent="act(model.verify)">
        <fieldset :disabled="state.busy">
          <FormField id="reset-code" v-model="state.code" label="邮箱收到的六位验证码" autocomplete="one-time-code" :error="state.fields.code" hint="六位ASCII数字，保留开头的0；连续错误5次失效。" />
          <button type="submit" :disabled="state.flow.send_state === 'failed' || model.remaining() <= 0">{{ state.busy ? '正在验证……' : '验证邮箱，继续设置密码' }}</button>
        </fieldset>
      </form>
      <button class="secondary" :disabled="state.busy || model.cooldown() > 0" @click="act(model.begin)">重新获取找回验证码</button>
    </template>
    <template v-else-if="state.phase === 'password'">
      <p>已验证邮箱：<strong data-reset-email>{{ state.grant.email }}</strong></p>
      <form novalidate @submit.prevent="act(model.complete)">
        <fieldset :disabled="state.busy">
          <FormField id="reset-password" v-model="state.password" type="password" label="新密码" autocomplete="new-password" :error="state.fields.password" hint="8—128个字符，不能全为空白或全为数字；区分大小写，不强制组合，不能等于当前密码。空格不会被去除。" />
          <button type="submit" :disabled="model.remaining() <= 0">{{ state.busy ? '正在设置……' : '设置新密码' }}</button>
        </fieldset>
      </form>
    </template>
    <p v-if="state.phase === 'code' || state.phase === 'password'" class="muted" data-reset-expiry>本次剩余约{{ model.remaining() }}秒，以服务器校验为准；验证后不延长原10分钟截止。{{ model.remaining() <= 0 ? '本次已到期，请重新办理。' : '' }}</p>
    <p v-if="model.cooldown() > 0" class="muted">还需等待约{{ model.cooldown() }}秒才能重新获取。</p>
    <button v-if="state.phase !== 'email'" class="secondary" :disabled="state.busy" @click="act(model.restart)">重新办理邮箱验证</button>
    <button v-if="state.uncertainty === 'complete'" class="secondary" @click="checkLogin">前往登录核对结果</button>
    <p class="muted">刷新或离开会丢失本页流程能力，已消费的验证码不能重复使用。重置成功后本人重新登录；原账号、资格和角色保持，被撤销资格不会恢复。</p>
    <RouterLink to="/login" class="text-link">返回登录</RouterLink>
  </section>
</template>
