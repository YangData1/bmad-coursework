<script setup>
import { computed, nextTick, onBeforeUnmount, watch } from 'vue'
import { useRouter } from 'vue-router'
import { auth } from '../auth.js'
import { createMembership } from '../membership.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const router = useRouter()
const model = createMembership(auth)
const { state } = model
const labels = { none: '尚未获得成员资格', active: '当前成员资格有效', revoked: '成员资格已撤销，当前无有效资格' }
const statuses = { pending: '待审核', approved: '通过', rejected: '未通过' }
const result = computed(() => state.result)
const editable = computed(() => result.value && result.value.account.membership_status !== 'active' &&
  result.value.application?.status !== 'pending' && (!result.value.application ||
  result.value.application.status === 'rejected' || result.value.account.membership_status === 'revoked'))
watch(() => [auth.state.status, auth.state.account?.account_id], () => {
  if (auth.state.status === 'authenticated' && auth.state.account) { if (!state.busy) void model.load() }
  else model.conceal()
}, { immediate: true, flush: 'sync' })
onBeforeUnmount(model.conceal)
const time = value => new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', dateStyle: 'medium', timeStyle: 'medium' }).format(new Date(value))
async function submit() {
  await model.submit()
  await nextTick()
  const field = Object.keys(state.fields)[0]
  if (field) document.getElementById(field)?.focus()
  else if (state.result?.application?.status === 'pending') document.getElementById('application-result')?.focus()
}
async function logout() { if (await auth.logout()) await router.replace('/login') }
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>成员资格</h1></header>
  <section class="panel membership-panel">
    <template v-if="auth.state.status === 'error'">
      <StatusNotice error>{{ auth.state.error }}</StatusNotice>
      <button :disabled="auth.state.busy" @click="model.retry">核对当前登录状态</button>
    </template>
    <StatusNotice v-else-if="auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
    <div v-else class="sensitive">
      <StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice>
      <StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice>
      <StatusNotice v-if="state.busy">正在处理本人申请，请勿重复提交…</StatusNotice>
      <StatusNotice v-else-if="state.status === 'loading'">正在读取本人当前申请…</StatusNotice>
      <button v-if="state.status === 'error' || state.uncertain" :disabled="state.busy" @click="model.retry">核对本人当前申请</button>
      <template v-if="result">
        <h2 id="application-result" tabindex="-1">{{ labels[result.account.membership_status] }}</h2>
        <dl class="identity">
          <dt>系统登录名</dt><dd>{{ result.account.login_name }}</dd>
          <dt>本人已验证邮箱</dt><dd>{{ result.account.email }}</dd>
          <template v-if="result.application">
            <dt>当前申请结果</dt><dd><span class="status-tag">{{ statuses[result.application.status] }}</span></dd>
            <dt>申请中的平台账号</dt><dd data-application="platform">{{ result.application.platform_account }}</dd>
            <dt>申请中的课题组</dt><dd data-application="group">{{ result.application.research_group }}</dd>
            <dt>提交时间（北京时间）</dt><dd>{{ time(result.application.submitted_at) }}</dd>
            <template v-if="result.application.reviewed_at"><dt>处理时间（北京时间）</dt><dd>{{ time(result.application.reviewed_at) }}</dd></template>
            <template v-if="result.application.status === 'rejected'"><dt>本轮未通过原因</dt><dd class="application-reason" data-application="reason">{{ result.application.reason }}</dd></template>
          </template>
        </dl>
        <StatusNotice v-if="result.account.membership_status === 'active'">当前资格有效。平台账号或课题组变更请通过现实已有渠道联系管理员核对，不能自行重申请变更已核对资料。</StatusNotice>
        <StatusNotice v-else-if="result.application?.status === 'pending'">本人申请待审核，请先查看当前内容。待审核不恢复或授予成员资格，不能覆盖重提。</StatusNotice>
        <StatusNotice v-else-if="result.account.membership_status === 'revoked'">原账号和已核对资料保留。可以用原账号重新申请，重新获批前仍无共享及登记权限；旧申请通过不代表当前资格有效。</StatusNotice>
        <StatusNotice v-else-if="result.application?.status === 'rejected'">请根据本人未通过原因补正，下方修改后重新提交，仍需管理员重新核对。</StatusNotice>
        <p v-else-if="!result.application" data-application="empty">尚未申请，请填写本人的平台账号和课题组。</p>
        <form v-if="editable" @submit.prevent="submit" novalidate>
          <h2>{{ result.account.membership_status === 'revoked' ? '原账号重新申请' : result.application ? '补正并重新提交' : '申请成员资格' }}</h2>
          <fieldset :disabled="state.busy || state.uncertain">
            <FormField id="platform_account" v-model="state.draft.platform_account" label="本人平台账号（AutoDL）" :error="state.fields.platform_account" hint="去首尾空白，内部字符与大小写保留；请按原平台实际标识填写。" autocomplete="off" @update:model-value="state.dirty = true" />
            <FormField id="research_group" v-model="state.draft.research_group" label="课题组" :error="state.fields.research_group" autocomplete="off" @update:model-value="state.dirty = true" />
            <p class="muted">使用上方本人已验证邮箱；申请内容是待核对资料。管理员须依据现实加入关系和已有账号对应关系人工核对。邮箱验证和提交平台账号不证明归属，不自动入组，也不改变 AutoDL 权限。</p>
            <button type="submit">{{ state.busy ? '处理中…' : result.account.membership_status === 'revoked' ? '提交原账号重新申请' : result.application ? '补正后重新提交' : '提交成员资格申请' }}</button>
          </fieldset>
        </form>
        <p class="muted">这里只显示本人的当前申请与结果；申请资料不会直接成为已核对关联。</p>
      </template>
      <div class="membership-actions"><RouterLink to="/account" class="text-link">我的账号</RouterLink><button class="secondary" :disabled="state.busy || auth.state.busy" @click="logout">退出登录</button></div>
    </div>
  </section>
</template>
