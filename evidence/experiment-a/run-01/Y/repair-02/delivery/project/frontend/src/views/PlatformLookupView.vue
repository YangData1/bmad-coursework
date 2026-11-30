<script setup>
import { nextTick, onBeforeUnmount } from 'vue'
import { auth } from '../auth.js'
import { createLookup } from '../platform-lookup.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'
const model = createLookup(auth)
const { state } = model
onBeforeUnmount(model.dispose)
async function search() {
  await model.search(); await nextTick()
  document.getElementById(Object.keys(state.fields).length ? 'platform_account' : 'lookup-feedback')?.focus()
}
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>账号查找</h1></header>
  <section v-if="auth.state.status === 'error'" class="panel"><StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="model.retryIdentity">核对当前登录状态</button></section>
  <StatusNotice v-else-if="auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
  <StatusNotice v-else-if="!auth.state.permissions?.shared" error>当前无共享查找权限。请前往“成员资格”查看本人状态。</StatusNotice>
  <section v-else class="panel sensitive">
    <h2>按 AutoDL 平台账号找联系人</h2>
    <p>输入在 AutoDL 看到的完整占用账号，查找其已核对课题组和已验证邮箱。不需要先选择服务器。</p>
    <form novalidate @submit.prevent="search">
      <FormField id="platform_account" v-model="state.input" label="完整平台账号" autocomplete="off" :error="state.fields.platform_account" @update:model-value="model.edit" />
      <p class="field-hint">精确匹配，保留账号内部字符和大小写。</p>
      <button type="submit" :disabled="state.busy">{{ state.busy ? '正在查询…' : '查询联系信息' }}</button>
    </form>
    <div id="lookup-feedback" tabindex="-1" aria-live="polite">
      <StatusNotice v-if="state.status === 'loading'">正在读取账号“{{ state.query }}”的对应信息…</StatusNotice>
      <template v-else-if="state.status === 'error'"><StatusNotice error>{{ state.error }}</StatusNotice><button class="secondary" :disabled="state.busy" @click="search">重试查询</button></template>
      <StatusNotice v-else-if="state.status === 'empty'">账号“{{ state.query }}”：无对应信息。不能据此判断服务器是否空闲。</StatusNotice>
      <template v-else-if="state.status === 'found' && state.contact">
        <h2 class="lookup-result-title">账号“{{ state.contact.platform_account }}”的联系信息</h2>
        <StatusNotice v-if="state.contact.member_disabled">成员已停用，实际使用情况未确认。保留以下邮箱供有效成员自行联系。</StatusNotice>
        <dl class="identity" data-lookup-result>
          <dt>已核对平台账号</dt><dd>{{ state.contact.platform_account }}</dd>
          <dt>已核对课题组</dt><dd>{{ state.contact.research_group }}</dd>
          <dt>当前已验证邮箱</dt><dd>{{ state.contact.email }}</dd>
        </dl>
      </template>
    </div>
    <p class="muted">请自行通过邮箱在系统外联系。查询不发送邮件；联系信息不代表实际资源使用或任务状态。</p>
  </section>
</template>
