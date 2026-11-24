<script setup>
import { nextTick, onBeforeUnmount, onMounted } from 'vue'
import { auth } from '../auth.js'
import { createEmailChange } from '../email-change.js'
import FormField from './FormField.vue'
import StatusNotice from './StatusNotice.vue'
const model = createEmailChange(auth)
const { state } = model
let timer
async function act(action) {
  await action()
  await nextTick()
  const error = document.querySelector('.email-change [aria-invalid="true"]')
  if (error) error.focus()
  else if (state.flow && !state.busy && !state.uncertain) document.getElementById('email-change-code')?.focus()
}
onMounted(() => { timer = setInterval(model.tick, 250) })
onBeforeUnmount(() => { clearInterval(timer); model.dispose() })
</script>

<template>
  <section class="email-change sensitive" :aria-busy="state.busy" aria-labelledby="email-change-title">
    <h2 id="email-change-title">更换本人邮箱</h2>
    <template v-if="state.current">
      <p>当前生效邮箱：<strong data-current-email>{{ state.current.email }}</strong></p>
      <ol class="steps" aria-label="更换邮箱步骤">
        <li :aria-current="!state.flow ? 'step' : undefined">1 填写新邮箱</li>
        <li :aria-current="state.flow ? 'step' : undefined">2 验证并更换</li>
      </ol>
      <StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice>
      <StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice>
      <StatusNotice v-if="state.uncertain">当前结果尚未核实，先核对当前邮箱再决定是否重办。</StatusNotice>
      <template v-if="!state.flow">
        <form novalidate @submit.prevent="act(model.begin)">
          <fieldset :disabled="state.busy || state.uncertain">
            <FormField id="email-change-target" v-model="state.email" label="新邮箱" autocomplete="email" :error="state.fields.email" hint="使用本人可收信地址，不限QQ邮箱。验证成功前当前邮箱继续生效。" />
            <button type="submit" :disabled="model.remaining() > 0">{{ state.busy ? '处理中……' : '获取换邮箱验证码' }}</button>
          </fieldset>
        </form>
      </template>
      <template v-else>
        <p>待验证新邮箱：<strong data-pending-email>{{ state.flow.email }}</strong></p>
        <p v-if="state.fields.email" class="field-error">{{ state.fields.email }}</p>
        <p class="muted">只用本次换邮箱验证码。10分钟有效，连续错误5次失效；刷新或离开会丢失本次流程能力。</p>
        <form novalidate @submit.prevent="act(model.complete)">
          <fieldset :disabled="state.busy || state.uncertain">
            <FormField id="email-change-code" v-model="state.code" label="新邮箱收到的六位验证码" autocomplete="one-time-code" :error="state.fields.code" hint="保留开头的0。发送邮件不代表邮箱已经更换。" />
            <button type="submit" :disabled="state.flow.send_state === 'failed'">{{ state.busy ? '处理中……' : '验证并更换邮箱' }}</button>
          </fieldset>
        </form>
        <button type="button" class="secondary" :disabled="state.busy || state.uncertain || model.remaining() > 0" @click="act(model.begin)">重新获取换邮箱验证码</button>
        <button type="button" class="secondary" :disabled="state.busy || state.uncertain" @click="model.edit">修改新邮箱或取消本次步骤</button>
      </template>
      <p v-if="model.remaining() > 0" class="muted">还需等待约{{ model.remaining() }}秒才能重新获取；以服务器校验为准。</p>
      <button type="button" class="secondary" :disabled="state.busy" @click="act(model.checkResult)">核对当前邮箱与更换结果</button>
      <p class="muted">更换只更新本人联系及邮箱登录地址。原登录名、密码、资格和角色保持；已撤销资格不会因此恢复。</p>
    </template>
    <StatusNotice v-else>正在核实当前账号，请在身份核实后继续。</StatusNotice>
  </section>
</template>
